import logging

from flask import Blueprint, g, jsonify, request
from peewee import fn

from api.auth import admin_required
from api.extensions import limiter
from api.serializers import serialize_user_admin
from models import ActivityLog, Friendship, Media, Recommendation, User, Watchlist, WatchlistSeason
from models.database import db

logger = logging.getLogger(__name__)

# Toutes les routes de ce blueprint sont protégées par @admin_required,
# ce qui implique déjà une vérification JWT + contrôle du champ role.
admin_bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


# ---------------------------------------------------------------------------
# Endpoints utilisateurs
# ---------------------------------------------------------------------------


@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    """Liste tous les utilisateurs avec pagination et recherche textuelle.

    Contrairement aux autres endpoints, cette liste inclut les comptes
    soft-deleted afin que l'admin puisse les restaurer. Le sérialiseur
    serialize_user_admin expose le champ is_deleted à cet effet.

    Paramètres de requête :
        page     (int)  : numéro de page, défaut 1
        per_page (int)  : éléments par page, défaut 20, maximum 100
        search   (str)  : filtre sur le nom d'utilisateur ou l'email

    Retourne :
        200 : liste d'utilisateurs + métadonnées de pagination
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    search = request.args.get("search", "").strip()

    query = User.select()
    if search:
        query = query.where(
            (User.username.contains(search)) | (User.email.contains(search))
        )

    total = query.count()
    results = list(query.order_by(User.created_at.desc()).paginate(page, per_page))
    total_pages = max(1, (total + per_page - 1) // per_page)

    return jsonify({
        "results": [serialize_user_admin(u) for u in results],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })


@admin_bp.route("/users/<int:user_id>/role", methods=["PATCH"])
@admin_required
@limiter.limit("20 per minute")
def change_user_role(user_id):
    """Modifie le rôle d'un utilisateur (passage admin ↔ user).

    La garde d'auto-rétrogradation empêche un admin de se retirer ses propres
    droits, ce qui éviterait un verrouillage irréversible de la plateforme si
    c'est le seul administrateur.

    Corps JSON :
        role (str) : "admin" ou "user"

    Retourne :
        200 : utilisateur mis à jour
        400 : rôle invalide
        403 : tentative d'auto-rétrogradation
        404 : utilisateur introuvable
        500 : erreur inattendue
    """
    data = request.get_json(silent=True) or {}
    new_role = data.get("role", "").strip()

    if new_role not in ("admin", "user"):
        return jsonify({"error": "Rôle invalide (admin ou user)"}), 400

    # On cherche l'utilisateur même s'il est soft-deleted pour pouvoir changer
    # son rôle avant une éventuelle restauration.
    user = User.get_or_none(User.id == user_id)
    if user is None:
        return jsonify({"error": "Utilisateur introuvable"}), 404

    # Garde de sécurité : un admin ne peut pas se retirer ses propres droits
    if user.id == g.current_user.id and new_role != "admin":
        return jsonify({"error": "Vous ne pouvez pas retirer votre propre rôle administrateur"}), 403

    try:
        user.role = new_role
        user.save()
        return jsonify({"user": serialize_user_admin(user)})
    except Exception:
        logger.exception("Erreur lors du changement de rôle de l'utilisateur %s", user_id)
        return jsonify({"error": "Erreur lors du changement de rôle"}), 500


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@admin_required
@limiter.limit("20 per minute")
def delete_user(user_id):
    """Supprime logiquement (soft-delete) un utilisateur et toutes ses données liées.

    La suppression est déléguée à User.soft_delete_cascade() qui propage le
    flag is_deleted sur la watchlist, les amitiés, les recommandations et le
    journal d'activité en une seule transaction.

    La même garde d'auto-suppression que pour le rôle s'applique ici.

    Retourne :
        200 : message de confirmation
        403 : tentative d'auto-suppression
        404 : utilisateur introuvable ou déjà supprimé
        500 : erreur inattendue
    """
    # On filtre les déjà supprimés pour renvoyer un 404 cohérent
    user = User.get_or_none((User.id == user_id) & (User.is_deleted == False))
    if user is None:
        return jsonify({"error": "Utilisateur introuvable"}), 404

    if user.id == g.current_user.id:
        return jsonify({"error": "Vous ne pouvez pas supprimer votre propre compte"}), 403

    try:
        user.soft_delete_cascade()
        return jsonify({"message": f"Utilisateur '{user.username}' supprimé"})
    except Exception:
        logger.exception("Erreur lors de la suppression de l'utilisateur %s", user_id)
        return jsonify({"error": "Erreur lors de la suppression de l'utilisateur"}), 500


@admin_bp.route("/users/<int:user_id>/restore", methods=["PATCH"])
@admin_required
@limiter.limit("20 per minute")
def restore_user(user_id):
    """Restaure un compte utilisateur précédemment supprimé de façon logique.

    La restauration est atomique : si une étape échoue, toute la transaction
    est annulée pour éviter un état partiellement restauré (ex. compte actif
    mais watchlist encore supprimée).

    Retourne :
        200 : utilisateur restauré
        404 : utilisateur introuvable ou non supprimé
        500 : erreur inattendue
    """
    user = User.get_or_none((User.id == user_id) & (User.is_deleted == True))
    if user is None:
        return jsonify({"error": "Utilisateur introuvable ou non supprimé"}), 404

    try:
        with db.atomic():
            user.is_deleted = False
            user.save()

            # Restauration cascade : toutes les données liées à l'utilisateur
            # sont réactivées. Choix de design intentionnel : un admin qui
            # restaure un compte prend explicitement la décision de réactiver
            # l'ensemble des données de l'utilisateur.
            Watchlist.update(is_deleted=False).where(Watchlist.user == user).execute()

            # Les WatchlistSeason sont liées à la watchlist, pas directement à
            # l'utilisateur, d'où la collecte d'IDs intermédiaire.
            watchlist_ids = [w.id for w in Watchlist.select(Watchlist.id).where(Watchlist.user == user)]
            if watchlist_ids:
                WatchlistSeason.update(is_deleted=False).where(
                    WatchlistSeason.watchlist_entry_id.in_(watchlist_ids)
                ).execute()

            # Restauration des amitiés : seulement si l'autre partie est encore active
            # (évite de restaurer des liens vers des comptes supprimés)
            active_users_subq = User.select(User.id).where(User.is_deleted == False)
            Friendship.update(is_deleted=False).where(
                ((Friendship.user == user) & (Friendship.friend.in_(active_users_subq)))
                | ((Friendship.friend == user) & (Friendship.user.in_(active_users_subq)))
            ).execute()

            # Même principe pour les recommandations : on ne restaure que les liens
            # dont l'autre participant (from_user ou to_user) est encore actif.
            Recommendation.update(is_deleted=False).where(
                ((Recommendation.from_user == user) & (Recommendation.to_user.in_(active_users_subq)))
                | ((Recommendation.to_user == user) & (Recommendation.from_user.in_(active_users_subq)))
            ).execute()

            ActivityLog.update(is_deleted=False).where(ActivityLog.user == user).execute()

        return jsonify({"user": serialize_user_admin(user)})
    except Exception:
        logger.exception("Erreur lors de la restauration de l'utilisateur %s", user_id)
        return jsonify({"error": "Erreur lors de la restauration de l'utilisateur"}), 500


# ---------------------------------------------------------------------------
# Endpoint statistiques
# ---------------------------------------------------------------------------


@admin_bp.route("/stats", methods=["GET"])
@admin_required
def global_stats():
    """Retourne les statistiques globales de la plateforme pour le tableau de bord admin.

    Les compteurs excluent les entrées soft-deleted pour refléter l'état réel
    actif. La distribution par type de média est calculée en une seule requête
    GROUP BY plutôt qu'une requête par type.

    Retourne :
        200 : total utilisateurs, médias, entrées watchlist, répartition par type
        500 : erreur inattendue
    """
    try:
        total_users = User.select().where(User.is_deleted == False).count()
        total_media = Media.select().where(Media.is_deleted == False).count()
        total_watchlist = Watchlist.select().where(Watchlist.is_deleted == False).count()

        # Une seule requête agrégée au lieu d'une requête par type de média
        type_distribution = {}
        for row in (
            Media.select(Media.media_type, fn.COUNT(Media.id).alias("count"))
            .where(Media.is_deleted == False)
            .group_by(Media.media_type)
        ):
            # On traduit la clé technique (ex. "movie") en libellé lisible (ex. "Film")
            label = dict(Media.TYPE_CHOICES).get(row.media_type, row.media_type)
            type_distribution[label] = row.count

        return jsonify({
            "total_users": total_users,
            "total_media": total_media,
            "total_watchlist": total_watchlist,
            "type_distribution": type_distribution,
        })
    except Exception:
        logger.exception("Erreur lors du calcul des statistiques admin")
        return jsonify({"error": "Erreur lors du calcul des statistiques"}), 500
