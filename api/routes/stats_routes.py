from flask import Blueprint, g, jsonify

from api.auth import login_required

stats_bp = Blueprint("stats", __name__, url_prefix="/api/v1/stats")


@stats_bp.route("", methods=["GET"])
@login_required
def get_stats():
    """Retourne les statistiques agrégées de l'utilisateur connecté.

    Le calcul est délégué à user.get_stats() qui utilise du batch loading
    pour éviter les N+1 queries (genres, notes, progression, temps de visionnage).
    Les stats incluent : répartition par type/statut, genres favoris,
    temps total estimé, et note moyenne par catégorie.
    """
    stats = g.current_user.get_stats()
    return jsonify({"stats": stats})
