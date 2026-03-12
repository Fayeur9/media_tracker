import requests

from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.helpers import get_owned_entry
from models.database import db
from api.serializers import (
    batch_load_genres, batch_load_seasons, batch_load_watchlist_seasons,
    serialize_watchlist_entry,
)
from models import ActivityLog, Media, Watchlist

watchlist_bp = Blueprint("watchlist", __name__, url_prefix="/api/v1/watchlist")


@watchlist_bp.route("/media-ids", methods=["GET"])
@login_required
def get_media_ids():
    """Retourne la liste des media_id présents dans la watchlist de l'utilisateur.

    Endpoint léger (SELECT media_id uniquement) utilisé par le frontend pour savoir
    quels médias sont déjà dans la liste, sans charger leurs données complètes.
    Permet d'afficher l'état "ajouté/non ajouté" sur les résultats de recherche.
    """
    ids = [
        entry.media_id for entry in
        Watchlist.select(Watchlist.media_id).where(
            (Watchlist.user == g.current_user) & (Watchlist.is_deleted == False)
        )
    ]
    return jsonify({"media_ids": ids})


@watchlist_bp.route("/tmdb-ids", methods=["GET"])
@login_required
def get_tmdb_ids():
    """Retourne les tmdb_id des médias dans la watchlist de l'utilisateur.

    Variante de /media-ids exposant les identifiants TMDB plutôt qu'internes,
    utile pour croiser avec les résultats de recherche TMDB côté frontend
    (qui ne connaît que les tmdb_id à ce stade).
    """
    entries = (
        Watchlist.select(Media.tmdb_id)
        .join(Media)
        .where(
            (Watchlist.user == g.current_user)
            & (Watchlist.is_deleted == False)
            & (Media.is_deleted == False)
            & (Media.tmdb_id.is_null(False))
        )
    )
    tmdb_ids = [e.media.tmdb_id for e in entries]
    return jsonify({"tmdb_ids": tmdb_ids})


@watchlist_bp.route("", methods=["GET"])
@login_required
def get_watchlist():
    """Retourne la watchlist de l'utilisateur avec filtres, tri et pagination.

    Filtres disponibles : statut, type de média, recherche par titre.
    Tris disponibles : titre, note, progression, date d'ajout, année de sortie.

    Utilise trois batch loaders (genres, saisons du média, progression par saison)
    pour éviter les N+1 queries lors de la sérialisation des entrées.
    La taille de page est plafonnée à 100 pour limiter la charge serveur.
    """
    user = g.current_user
    query = (
        Watchlist.select()
        .join(Media)
        .where(
            (Watchlist.user == user)
            & (Watchlist.is_deleted == False)
            & (Media.is_deleted == False)
        )
    )

    status = request.args.get("status")
    if status:
        query = query.where(Watchlist.status == status)

    media_type = request.args.get("type")
    if media_type:
        query = query.where(Media.media_type == media_type)

    search = request.args.get("search", "").strip()
    if search:
        query = query.where(Media.title.contains(search))

    # Table de correspondance paramètre → clause ORDER BY Peewee
    SORT_OPTIONS = {
        "title": Media.title.asc(),
        "title_desc": Media.title.desc(),
        "rating": Watchlist.rating.desc(),
        "rating_asc": Watchlist.rating.asc(),
        "progress": Watchlist.progress.desc(),
        "recent": Watchlist.id.desc(),
        "year": Media.year.desc(),
    }
    sort = request.args.get("sort", "title")
    order = SORT_OPTIONS.get(sort, Media.title.asc())

    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = max(1, min(100, request.args.get("per_page", 20, type=int) or 20))

    total = query.count()
    entries = list(query.order_by(order).paginate(page, per_page))
    total_pages = max(1, (total + per_page - 1) // per_page)

    # Batch loading en trois passes pour éviter les N+1 :
    # genres liés aux médias, saisons des médias, progression par saison de l'utilisateur
    media_ids = [e.media_id for e in entries]
    entry_ids = [e.id for e in entries]
    genres_map = batch_load_genres(media_ids)
    seasons_map = batch_load_seasons(media_ids)
    ws_map = batch_load_watchlist_seasons(entry_ids)

    return jsonify({
        "entries": [serialize_watchlist_entry(
            e, include_seasons=True,
            _genres_map=genres_map, _seasons_map=seasons_map, _ws_map=ws_map,
        ) for e in entries],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })


@watchlist_bp.route("", methods=["POST"])
@login_required
def add_to_watchlist():
    """Ajoute un média à la watchlist de l'utilisateur connecté.

    Architecture TMDB-first : si tmdb_id + media_type sont fournis, le média est
    importé depuis TMDB à la volée via get_or_create_from_tmdb() (lookup ou création).
    Si media_id est fourni, on utilise directement le catalogue local.

    Gestion du soft-delete : si l'entrée existe mais est soft-deletée (l'utilisateur
    avait retiré ce média), on la restaure en réinitialisant tous ses champs plutôt
    que de créer un doublon en base. La transaction atomique protège cette opération.
    """
    user = g.current_user
    data = request.get_json(silent=True) or {}
    tmdb_id = data.get("tmdb_id")
    media_type = data.get("media_type")
    media_id = data.get("media_id")

    # Import local pour éviter la dépendance circulaire au niveau module
    if tmdb_id and media_type:
        from api.tmdb import get_or_create_from_tmdb
        try:
            media = get_or_create_from_tmdb(tmdb_id, media_type)
        except requests.RequestException:
            return jsonify({"error": "Impossible de récupérer ce média depuis TMDB"}), 502
    elif media_id:
        media = Media.get_or_none((Media.id == media_id) & (Media.is_deleted == False))
    else:
        return jsonify({"error": "tmdb_id + media_type ou media_id requis"}), 400

    if media is None:
        return jsonify({"error": "Média introuvable"}), 404

    # Recherche sans filtre is_deleted pour détecter aussi les entrées soft-deletées
    existing = Watchlist.get_or_none(
        (Watchlist.user == user) & (Watchlist.media == media)
    )

    if existing and not existing.is_deleted:
        return jsonify({"error": "Ce média est déjà dans votre liste"}), 409

    if existing and existing.is_deleted:
        # Restauration de l'entrée existante : réinitialisation complète des champs
        # pour repartir d'un état propre, comme pour une première addition
        with db.atomic():
            existing.is_deleted = False
            existing.status = "plan_to_watch"
            existing.rating = None
            existing.progress = 0
            existing.global_rank = None
            existing.type_rank = None
            existing.started_at = None
            existing.completed_at = None
            existing.save()
        entry = existing
    else:
        entry = Watchlist.create(user=user, media=media, status="plan_to_watch")

    ActivityLog.log(user, "add_to_list", media=media, details="Ajouté à la liste")
    return jsonify({"entry": serialize_watchlist_entry(entry)}), 201


@watchlist_bp.route("/<int:entry_id>/status", methods=["PATCH"])
@login_required
def update_status(entry_id):
    """Met à jour le statut de visionnage d'une entrée watchlist.

    Les transitions de statut (ex : plan_to_watch → watching → completed)
    sont gérées par entry.update_status() dans le modèle, qui met aussi à jour
    started_at et completed_at automatiquement selon le nouveau statut.
    L'activité est loguée avec les labels lisibles (ex : "À voir → En cours").
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()
    valid_statuses = [s[0] for s in Watchlist.STATUS_CHOICES]
    if new_status not in valid_statuses:
        return jsonify({"error": f"Statut invalide. Choix : {valid_statuses}"}), 400

    old_label = dict(Watchlist.STATUS_CHOICES).get(entry.status, entry.status)
    try:
        entry.update_status(new_status)
        new_label = dict(Watchlist.STATUS_CHOICES)[new_status]
        ActivityLog.log(
            g.current_user, "status_change",
            media=entry.media,
            details=f"{old_label} → {new_label}",
        )
        return jsonify({"entry": serialize_watchlist_entry(entry)})
    except ValueError:
        return jsonify({"error": "Statut invalide"}), 400


@watchlist_bp.route("/<int:entry_id>/rating", methods=["PATCH"])
@login_required
def update_rating(entry_id):
    """Met à jour la note personnelle d'une entrée watchlist.

    Les notes vont de 0.5 à 10.0 par pas de 0.5 (demi-étoiles).
    La validation via Decimal garantit la précision des valeurs flottantes
    et évite les erreurs d'arrondi avec des valeurs comme 7.5.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    if rating is None:
        return jsonify({"error": "La note est requise"}), 400
    try:
        from decimal import Decimal, InvalidOperation
        rating = Decimal(str(rating))
        if not (Decimal("0.5") <= rating <= Decimal("10.0")):
            raise ValueError
        # Vérifie que la note est bien un multiple de 0.5
        if rating % Decimal("0.5") != 0:
            raise ValueError
    except (ValueError, InvalidOperation):
        return jsonify({"error": "La note doit être entre 0.5 et 10 (pas de 0.5)"}), 400

    entry.rating = rating
    entry.save()
    ActivityLog.log(
        g.current_user, "rating",
        media=entry.media,
        details=f"★ {float(rating)}/10",
    )
    return jsonify({"entry": serialize_watchlist_entry(entry)})


@watchlist_bp.route("/<int:entry_id>/progress", methods=["PATCH"])
@login_required
def update_progress(entry_id):
    """Met à jour la progression globale (en épisodes) d'une entrée watchlist.

    Distinct de la progression par saison (season_routes.py) : ici on met à jour
    le compteur global directement, sans passer par les WatchlistSeason.
    Retourne auto_complete_suggested=True quand tous les épisodes sont vus,
    pour que le frontend propose de basculer le statut à "completed".
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    progress = data.get("progress")
    max_ep = entry.media.episodes  # peut être None si non renseigné sur TMDB

    if not isinstance(progress, int) or progress < 0:
        return jsonify({"error": "La progression doit être un entier positif"}), 400
    if max_ep and progress > max_ep:
        return jsonify({"error": f"La progression doit être entre 0 et {max_ep}"}), 400

    entry.progress = progress
    entry.save()
    ActivityLog.log(
        g.current_user, "progress",
        media=entry.media,
        details=f"{progress}/{max_ep or '?'} ep.",
    )

    auto_complete = bool(max_ep) and progress == max_ep and entry.status != "completed"
    return jsonify({
        "entry": serialize_watchlist_entry(entry),
        "auto_complete_suggested": auto_complete,
    })


@watchlist_bp.route("/<int:entry_id>", methods=["DELETE"])
@login_required
def remove_from_watchlist(entry_id):
    """Retire un média de la watchlist via soft-delete.

    La référence au média est capturée avant le soft-delete car entry.media
    n'est plus accessible après que l'entrée est marquée is_deleted.
    Les classements (global_rank, type_rank) sont automatiquement nettoyés
    par soft_delete() dans le modèle.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    # Capture avant soft_delete() car la relation ne sera plus accessible ensuite
    media_ref = entry.media
    entry.soft_delete()
    ActivityLog.log(
        g.current_user, "remove_from_list",
        media=media_ref,
        details="Retiré de la liste",
    )
    return jsonify({"message": "Média retiré de votre liste"})
