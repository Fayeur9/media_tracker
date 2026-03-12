from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.serializers import batch_load_genres, serialize_activity
from models import User

activity_bp = Blueprint("activity", __name__, url_prefix="/api/v1/activity")


def _serialize_activities(activities):
    """Batch load genres et users pour une liste d'activités et les sérialise."""
    media_ids = [a.media_id for a in activities if a.media_id]
    user_ids = list({a.user_id for a in activities})
    genres_map = batch_load_genres(media_ids)
    users_map = {u.id: u for u in User.select().where(User.id.in_(user_ids))}
    return [serialize_activity(a, _users_map=users_map, _genres_map=genres_map) for a in activities]


@activity_bp.route("/friends", methods=["GET"])
@login_required
def friends_activity():
    """Retourne le fil d'activité agrégé de tous les amis de l'utilisateur connecté.

    L'activité est triée par date décroissante (la plus récente en premier) et
    paginée pour éviter de charger l'intégralité du journal en mémoire.

    Paramètres de requête :
        page     (int) : numéro de page, défaut 1
        per_page (int) : éléments par page, défaut 20, maximum 100

    Retourne :
        200 : liste d'activités + métadonnées de pagination
    """
    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = max(1, min(100, request.args.get("per_page", 20, type=int) or 20))
    activities, total = g.current_user.get_friends_activity(page=page, per_page=per_page)
    total_pages = max(1, (total + per_page - 1) // per_page)

    return jsonify({
        "activities": _serialize_activities(activities),
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })


@activity_bp.route("/me", methods=["GET"])
@login_required
def my_activity():
    """Retourne le journal d'activité personnel de l'utilisateur connecté.

    Chaque entrée correspond à un événement de watchlist (ajout, changement de
    statut, note, etc.). Paginé pour les mêmes raisons que friends_activity.

    Paramètres de requête :
        page     (int) : numéro de page, défaut 1
        per_page (int) : éléments par page, défaut 20, maximum 100

    Retourne :
        200 : liste d'activités + métadonnées de pagination
    """
    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = max(1, min(100, request.args.get("per_page", 20, type=int) or 20))
    activities, total = g.current_user.get_activity(page=page, per_page=per_page)
    total_pages = max(1, (total + per_page - 1) // per_page)

    return jsonify({
        "activities": _serialize_activities(activities),
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })
