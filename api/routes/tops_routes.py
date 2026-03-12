from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.helpers import get_owned_entry
from api.serializers import batch_load_genres, serialize_watchlist_entry
from models import Media, Watchlist

tops_bp = Blueprint("tops", __name__, url_prefix="/api/v1/tops")


# --- Top Global ---

@tops_bp.route("/global", methods=["GET"])
@login_required
def get_global_top():
    """Retourne le top global de l'utilisateur, tous types de médias confondus (15 max)."""
    entries = list(g.current_user.get_top_global())
    media_ids = [e.media_id for e in entries]
    genres_map = batch_load_genres(media_ids)
    return jsonify({"entries": [serialize_watchlist_entry(e, _genres_map=genres_map) for e in entries]})


@tops_bp.route("/global/<int:entry_id>", methods=["PUT"])
@login_required
def set_global_rank(entry_id):
    """Ajoute ou déplace une entrée dans le top global de l'utilisateur.

    La logique de réordonnancement (décalage des autres entrées) est déléguée
    à entry.set_global_rank() dans le modèle Watchlist.
    On vérifie ici la limite de 15 entrées avant d'appeler le modèle,
    pour retourner une erreur claire plutôt qu'une erreur générique.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    position = data.get("position")
    if not isinstance(position, int) or not (1 <= position <= 15):
        return jsonify({"error": "Position invalide (1-15)"}), 400

    current_top = list(g.current_user.get_top_global())
    # Vérification de capacité uniquement pour les nouvelles entrées (pas les déplacements)
    if entry.global_rank is None and len(current_top) >= 15:
        return jsonify({"error": "Top global plein (15 max)"}), 400

    try:
        entry.set_global_rank(position)
        return jsonify({"entry": serialize_watchlist_entry(entry)})
    except ValueError:
        return jsonify({"error": "Impossible de définir ce rang"}), 400


@tops_bp.route("/global/<int:entry_id>", methods=["DELETE"])
@login_required
def remove_global_rank(entry_id):
    """Retire une entrée du top global sans la supprimer de la watchlist."""
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    entry.remove_global_rank()
    return jsonify({"message": f"'{entry.media.title}' retiré du top global"})


@tops_bp.route("/unranked-global", methods=["GET"])
@login_required
def get_unranked_global():
    """Retourne les entrées watchlist non classées dans le top global.

    Utilisé par le frontend pour alimenter le sélecteur "ajouter au top"
    sans proposer des médias déjà présents dans le classement.
    """
    entries = list(
        Watchlist.select()
        .join(Media)
        .where(
            (Watchlist.user == g.current_user)
            & (Watchlist.is_deleted == False)
            & (Media.is_deleted == False)
            & (Watchlist.global_rank.is_null())
        )
        .order_by(Media.title)
    )
    media_ids = [e.media_id for e in entries]
    genres_map = batch_load_genres(media_ids)
    return jsonify({"entries": [serialize_watchlist_entry(e, _genres_map=genres_map) for e in entries]})


# --- Top par Type ---

@tops_bp.route("/type/<media_type>", methods=["GET"])
@login_required
def get_type_top(media_type):
    """Retourne le top de l'utilisateur pour un type donné (movie, series, anime), 10 max."""
    if media_type not in ("movie", "series", "anime"):
        return jsonify({"error": "Type invalide"}), 400
    entries = list(g.current_user.get_top_by_type(media_type))
    media_ids = [e.media_id for e in entries]
    genres_map = batch_load_genres(media_ids)
    return jsonify({"entries": [serialize_watchlist_entry(e, _genres_map=genres_map) for e in entries]})


@tops_bp.route("/type/<int:entry_id>", methods=["PUT"])
@login_required
def set_type_rank(entry_id):
    """Ajoute ou déplace une entrée dans le top par type de l'utilisateur (10 max par type).

    Le type du média est lu depuis l'entrée elle-même — il n'est pas passé en paramètre
    pour éviter de pouvoir classer un film dans le top anime, par exemple.
    """
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    position = data.get("position")
    if not isinstance(position, int) or not (1 <= position <= 10):
        return jsonify({"error": "Position invalide (1-10)"}), 400

    # Le type est déterminé par le média lui-même, pas par l'appelant
    media_type = entry.media.media_type
    current_top = list(g.current_user.get_top_by_type(media_type))
    if entry.type_rank is None and len(current_top) >= 10:
        return jsonify({"error": f"Top {media_type} plein (10 max)"}), 400

    try:
        entry.set_type_rank(position)
        return jsonify({"entry": serialize_watchlist_entry(entry)})
    except ValueError:
        return jsonify({"error": "Impossible de définir ce rang"}), 400


@tops_bp.route("/type/<int:entry_id>", methods=["DELETE"])
@login_required
def remove_type_rank(entry_id):
    """Retire une entrée du top par type sans la supprimer de la watchlist."""
    entry, error = get_owned_entry(entry_id)
    if error:
        return error

    entry.remove_type_rank()
    return jsonify({"message": f"'{entry.media.title}' retiré du top par type"})


@tops_bp.route("/unranked-type/<media_type>", methods=["GET"])
@login_required
def get_unranked_type(media_type):
    """Retourne les entrées watchlist non classées dans le top pour un type donné.

    Même logique que get_unranked_global mais filtré par type de média,
    pour n'afficher que les films dans le sélecteur du top films, etc.
    """
    if media_type not in ("movie", "series", "anime"):
        return jsonify({"error": "Type invalide"}), 400
    entries = list(
        Watchlist.select()
        .join(Media)
        .where(
            (Watchlist.user == g.current_user)
            & (Watchlist.is_deleted == False)
            & (Media.is_deleted == False)
            & (Watchlist.type_rank.is_null())
            & (Media.media_type == media_type)
        )
        .order_by(Media.title)
    )
    media_ids = [e.media_id for e in entries]
    genres_map = batch_load_genres(media_ids)
    return jsonify({"entries": [serialize_watchlist_entry(e, _genres_map=genres_map) for e in entries]})
