import logging

from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.extensions import limiter
from api.serializers import (
    batch_load_genres,
    batch_load_seasons,
    batch_load_watchlist_seasons,
    serialize_recommendation,
    serialize_user,
    serialize_watchlist_entry,
)
from models import Friendship, Recommendation, User

logger = logging.getLogger(__name__)

friends_bp = Blueprint("friends", __name__, url_prefix="/api/v1/friends")


@friends_bp.route("", methods=["GET"])
@login_required
def list_friends():
    """Retourne la liste des amis de l'utilisateur connecté.

    Retourne :
        200 : liste d'utilisateurs sérialisés + nombre total
    """
    friends = list(g.current_user.get_friends())
    return jsonify({
        "friends": [serialize_user(f) for f in friends],
        "count": len(friends),
    })


@friends_bp.route("/code", methods=["GET"])
@login_required
def get_friend_code():
    """Retourne le code ami unique de l'utilisateur connecté.

    Ce code est généré à la création du compte et sert d'identifiant public
    pour l'ajout d'amis, évitant d'exposer l'ID interne ou l'email.

    Retourne :
        200 : code ami (chaîne alphanumérique unique)
    """
    return jsonify({"friend_code": g.current_user.friend_code})


@friends_bp.route("", methods=["POST"])
@login_required
@limiter.limit("20 per minute")
def add_friend():
    """Ajoute un ami via son code ami unique.

    L'ajout crée deux lignes Friendship (A→B et B→A) pour que la relation
    soit symétrique et requêtable depuis les deux côtés sans UNION. La logique
    métier (vérification du code, doublon, auto-ajout) est gérée dans
    User.add_friend() et lève ValueError en cas d'erreur.

    Corps JSON :
        friend_code (str) : code ami de l'utilisateur à ajouter

    Retourne :
        201 : profil de l'ami ajouté
        400 : code manquant ou ajout impossible (code invalide, déjà ami, auto-ajout)
    """
    data = request.get_json(silent=True) or {}
    # On normalise en majuscules car le code ami est stocké en majuscules
    friend_code = (data.get("friend_code") or "").strip().upper()

    if not friend_code:
        return jsonify({"error": "Code ami requis"}), 400

    import re
    if not re.fullmatch(r"[A-Z0-9]{4}-[A-Z0-9]{4}", friend_code):
        return jsonify({"error": "Format de code ami invalide (ex : ABCD-1234)"}), 400

    try:
        friend = g.current_user.add_friend(friend_code)
        return jsonify({"friend": serialize_user(friend)}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@friends_bp.route("/<int:friend_id>/profile", methods=["GET"])
@login_required
def get_friend_profile(friend_id):
    """Retourne le profil public d'un ami avec son top et ses médias récents.

    L'accès est restreint aux utilisateurs ayant une relation d'amitié active
    avec la cible : on vérifie l'existence d'une ligne Friendship non supprimée
    dans le sens user→friend (la relation bidirectionnelle garantit que si A
    est ami avec B, la ligne A→B existe).

    Les données de watchlist, genres et saisons sont chargées en batch pour
    éviter les requêtes N+1 qui dégraderaient les performances sur les grands
    catalogues.

    Retourne :
        200 : profil ami + top_global + recent_completed + recommandations envoyées
        403 : l'utilisateur cible n'est pas dans la liste d'amis
        404 : utilisateur introuvable
    """
    user = g.current_user
    friend = User.get_or_none((User.id == friend_id) & (User.is_deleted == False))
    if friend is None:
        return jsonify({"error": "Utilisateur introuvable"}), 404

    # On vérifie uniquement le sens user→friend : la création bidirectionnelle
    # garantit que si A a ajouté B, la ligne A→B existe forcément.
    friendship = Friendship.get_or_none(
        (Friendship.user == user)
        & (Friendship.friend == friend)
        & (Friendship.is_deleted == False)
    )
    if friendship is None:
        return jsonify({"error": "Cet utilisateur n'est pas dans vos amis"}), 403

    top_global = list(friend.get_top_global())
    recent_completed = list(friend.get_recent_completed())

    # Recommandations que l'utilisateur connecté a envoyées à cet ami
    sent_recos = list(
        Recommendation.select()
        .where(
            (Recommendation.from_user == user)
            & (Recommendation.to_user == friend)
            & (Recommendation.is_deleted == False)
        )
        .order_by(Recommendation.created_at.desc())
    )

    # Batch loading pour éviter les N+1 sur genres, saisons et progressions.
    # On fusionne les media_ids des entrées watchlist et des recommandations
    # pour charger les genres en une seule requête.
    watchlist_entries = top_global + recent_completed
    media_ids = [e.media_id for e in watchlist_entries]
    entry_ids = [e.id for e in watchlist_entries]
    reco_media_ids = [r.media_id for r in sent_recos]

    genres_map = batch_load_genres(list(set(media_ids + reco_media_ids)))
    seasons_map = batch_load_seasons(media_ids)
    ws_map = batch_load_watchlist_seasons(entry_ids)

    # Batch load des utilisateurs liés aux recommandations pour éviter N+1
    reco_user_ids = list({uid for r in sent_recos for uid in (r.from_user_id, r.to_user_id)})
    reco_users_map = {u.id: u for u in User.select().where(User.id.in_(reco_user_ids))} if reco_user_ids else {}

    return jsonify({
        "friend": serialize_user(friend),
        "top_global": [
            serialize_watchlist_entry(
                e, include_seasons=True,
                _genres_map=genres_map, _seasons_map=seasons_map, _ws_map=ws_map,
            )
            for e in top_global
        ],
        "recent_completed": [
            serialize_watchlist_entry(
                e, include_seasons=True,
                _genres_map=genres_map, _seasons_map=seasons_map, _ws_map=ws_map,
            )
            for e in recent_completed
        ],
        "sent_recommendations": [
            serialize_recommendation(r, _genres_map=genres_map, _users_map=reco_users_map) for r in sent_recos
        ],
    })


@friends_bp.route("/<int:friend_id>", methods=["DELETE"])
@login_required
def remove_friend(friend_id):
    """Supprime logiquement la relation d'amitié avec un utilisateur.

    La suppression est bidirectionnelle : User.remove_friend() soft-delete
    les deux lignes Friendship (A→B et B→A) pour maintenir la cohérence
    de la relation symétrique.

    Retourne :
        200 : message de confirmation
        400 : erreur lors de la suppression (ex. pas ami avec cet utilisateur)
        404 : utilisateur introuvable
    """
    friend = User.get_or_none((User.id == friend_id) & (User.is_deleted == False))
    if friend is None:
        return jsonify({"error": "Utilisateur introuvable"}), 404

    try:
        g.current_user.remove_friend(friend)
        return jsonify({"message": f"{friend.username} retiré de vos amis"})
    except Exception:
        logger.exception("Erreur lors de la suppression de l'ami %s", friend_id)
        return jsonify({"error": "Erreur lors de la suppression de l'ami"}), 400
