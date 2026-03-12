from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.helpers import get_owned_entry
from api.serializers import serialize_season
from models import ActivityLog, Media, Watchlist
from models.database import db
from models.season import Season
from models.watchlist_season import WatchlistSeason

season_bp = Blueprint("seasons", __name__, url_prefix="/api/v1")


# --- Lecture des saisons ---

@season_bp.route("/media/<int:media_id>/seasons", methods=["GET"])
@login_required
def get_seasons(media_id):
    """Retourne la liste des saisons d'un média (séries et animes uniquement en pratique).

    Les saisons sont stockées localement après importation depuis TMDB.
    Un film n'aura pas de saisons, mais la route est accessible pour tout type de média.
    """
    media = Media.get_or_none((Media.id == media_id) & (Media.is_deleted == False))
    if media is None:
        return jsonify({"error": "Média introuvable"}), 404
    seasons = list(media.get_seasons())
    return jsonify({"seasons": [serialize_season(s) for s in seasons]})


# --- Progression par saison sur la watchlist ---

@season_bp.route("/watchlist/<int:entry_id>/seasons", methods=["GET"])
@login_required
def get_watchlist_seasons(entry_id):
    """Retourne la progression de l'utilisateur pour chaque saison d'une entrée watchlist.

    Fusionne les saisons du média avec les données de progression (WatchlistSeason)
    via un batch load en une seule requête, puis construit la réponse en mémoire.
    Les saisons sans progression enregistrée reviennent avec progress=0 par défaut.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    seasons = list(entry.media.get_seasons())
    # Batch load : une seule requête pour toutes les WatchlistSeason de cette entrée
    # plutôt qu'une requête par saison pour récupérer la progression
    ws_rows = (
        WatchlistSeason.select()
        .where(
            (WatchlistSeason.watchlist_entry == entry)
            & (WatchlistSeason.is_deleted == False)
        )
    )
    ws_map = {ws.season_id: ws.progress for ws in ws_rows}
    result = [
        {
            "season": serialize_season(season),
            "progress": ws_map.get(season.id, 0),
        }
        for season in seasons
    ]
    return jsonify({"season_progress": result})


@season_bp.route("/watchlist/<int:entry_id>/seasons/<int:season_id>/progress", methods=["PATCH"])
@login_required
def update_season_progress(entry_id, season_id):
    """Met à jour la progression de l'utilisateur pour une saison donnée.

    Utilise db.atomic() pour éviter les race conditions si deux requêtes
    simultanées tentent de créer la même entrée WatchlistSeason : on fait
    un get_or_create manuel (get puis create si absent) sous transaction.

    Si une entrée soft-deletée existe (l'utilisateur avait retiré le média de sa
    liste puis l'a rajouté), on la restaure plutôt que d'en créer une nouvelle,
    pour éviter les doublons en base.

    Retourne aussi le total de progression agrégé sur toutes les saisons,
    et un flag auto_complete_suggested quand tous les épisodes sont vus.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    # On vérifie que la saison appartient bien au média de cette entrée watchlist
    season = Season.get_or_none(
        (Season.id == season_id)
        & (Season.media == entry.media)
        & (Season.is_deleted == False)
    )
    if season is None:
        return jsonify({"error": "Saison introuvable"}), 404

    data = request.get_json(silent=True) or {}
    progress = data.get("progress", 0)
    if not isinstance(progress, int) or progress < 0 or progress > season.episode_count:
        return jsonify({"error": f"Progression invalide (0-{season.episode_count})"}), 400

    with db.atomic():
        ws = WatchlistSeason.get_or_none(
            (WatchlistSeason.watchlist_entry == entry)
            & (WatchlistSeason.season == season)
        )
        if ws is None:
            ws = WatchlistSeason.create(watchlist_entry=entry, season=season, progress=progress)
        else:
            # Restauration si soft-deleté + mise à jour de la progression
            ws.is_deleted = False
            ws.progress = progress
            ws.save()

    # Recalcul de la progression globale à partir de toutes les saisons
    new_total = entry.compute_progress_from_seasons()

    ActivityLog.log(
        g.current_user, "progress",
        media=entry.media,
        details=f"S{season.season_number}: {progress}/{season.episode_count} ep.",
    )

    return jsonify({
        "progress": progress,
        "total_progress": new_total,
        # Le frontend peut proposer de passer le statut à "completed" automatiquement
        "auto_complete_suggested": bool(entry.media.episodes) and new_total == entry.media.episodes and entry.status != "completed",
    })
