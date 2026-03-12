import requests
from flask import Blueprint, g, jsonify, request

from api.auth import login_required
from api.extensions import limiter
from api.serializers import batch_load_genres, serialize_recommendation
from models import ActivityLog, Media, User
from models.friendship import Friendship

recommendations_bp = Blueprint("recommendations", __name__, url_prefix="/api/v1/recommendations")


@recommendations_bp.route("", methods=["GET"])
@login_required
def get_received():
    """Retourne les recommandations reçues par l'utilisateur connecté.

    Les genres sont chargés en batch pour éviter les N+1 queries lors
    de la sérialisation de chaque recommandation.
    """
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    page = max(1, page or 1)
    per_page = max(1, min(50, per_page or 20))

    query = g.current_user.get_received_recommendations()
    total = query.count()
    recos = list(query.paginate(page, per_page))
    total_pages = max(1, (total + per_page - 1) // per_page)

    media_ids = [r.media_id for r in recos]
    genres_map = batch_load_genres(media_ids)

    # Batch load des utilisateurs (expéditeurs + destinataires) pour éviter N+1
    user_ids = list({uid for r in recos for uid in (r.from_user_id, r.to_user_id)})
    users_map = {u.id: u for u in User.select().where(User.id.in_(user_ids))} if user_ids else {}

    return jsonify({
        "recommendations": [serialize_recommendation(r, _genres_map=genres_map, _users_map=users_map) for r in recos],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })


@recommendations_bp.route("", methods=["POST"])
@login_required
@limiter.limit("20 per minute")
def send_recommendation():
    """Envoie une recommandation de média à un ami.

    Accepte deux modes d'identification du média :
    - tmdb_id + media_type : importe le média depuis TMDB si nécessaire
      (architecture TMDB-first — le média est créé localement à la volée)
    - media_id : référence directe à un média déjà présent dans le catalogue local

    Le rate limiting (20/min) évite le spam de recommandations.
    L'activité est loguée pour apparaître dans le fil d'activité de l'expéditeur.
    """
    user = g.current_user
    data = request.get_json(silent=True) or {}
    friend_id = data.get("friend_id")
    tmdb_id = data.get("tmdb_id")
    media_type = data.get("media_type")
    media_id = data.get("media_id")
    message = (data.get("message") or "").strip() or None
    if message and len(message) > 500:
        return jsonify({"error": "Le message ne doit pas dépasser 500 caractères"}), 400

    if not friend_id:
        return jsonify({"error": "friend_id requis"}), 400

    # Import local pour éviter la dépendance circulaire au niveau module
    if tmdb_id and media_type:
        from api.tmdb import get_or_create_from_tmdb
        try:
            media = get_or_create_from_tmdb(tmdb_id, media_type)
        except requests.RequestException:
            return jsonify({"error": "Impossible de récupérer ce média depuis TMDB"}), 502
    elif media_id:
        media = Media.get_or_none((Media.id == media_id) & (Media.is_deleted == False))
        if media is None:
            return jsonify({"error": "Média introuvable"}), 404
    else:
        return jsonify({"error": "tmdb_id + media_type ou media_id requis"}), 400

    friend = User.get_or_none((User.id == friend_id) & (User.is_deleted == False))
    if friend is None:
        return jsonify({"error": "Ami introuvable"}), 404

    # Vérifier que friend est bien un ami de l'utilisateur courant
    friendship = Friendship.get_or_none(
        (Friendship.user == user)
        & (Friendship.friend == friend)
        & (Friendship.is_deleted == False)
    )
    if friendship is None:
        return jsonify({"error": "Cet utilisateur n'est pas dans vos amis"}), 403

    try:
        rec = user.recommend_to(friend, media, message)
        ActivityLog.log(
            user, "recommendation",
            media=media,
            details=f"Recommandé à {friend.username}",
        )
        return jsonify({"recommendation": serialize_recommendation(rec)}), 201
    except ValueError:
        # recommend_to() lève ValueError si la recommandation est invalide
        # (ex : l'utilisateur se recommande à lui-même, ou doublon)
        return jsonify({"error": "Impossible d'envoyer cette recommandation"}), 400
