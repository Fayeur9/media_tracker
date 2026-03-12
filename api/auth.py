import datetime
from functools import wraps

import jwt
from flask import g, jsonify, request

from api.config import Config
from models import User


def encode_token(user_id, token_version=0):
    """Génère un JWT signé pour un utilisateur.

    Le champ `token_version` est inclus dans le payload pour permettre
    l'invalidation immédiate de tous les tokens existants lors d'un
    changement de mot de passe : il suffit d'incrémenter la version
    en base, et tous les anciens JWT seront rejetés à la prochaine requête.

    Args:
        user_id: identifiant de l'utilisateur en base.
        token_version: version courante du token (incrémentée au changement de MDP).

    Returns:
        str: token JWT encodé en HS256.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "user_id": user_id,
        "token_version": token_version,
        # Durée de vie configurable — 4h par défaut (cf. Config)
        "exp": now + datetime.timedelta(hours=Config.JWT_EXPIRATION_HOURS),
        "iat": now,
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm="HS256")


def decode_token(token):
    """Décode et vérifie un JWT.

    Absorbe silencieusement les erreurs JWT (expiré, signature invalide,
    malformé) et retourne None, ce qui simplifie la gestion dans les
    décorateurs sans propager d'exceptions.

    Returns:
        dict: payload si le token est valide, None sinon.
    """
    try:
        return jwt.decode(token, Config.SECRET_KEY, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def _authenticate():
    """Logique commune d'authentification JWT, partagée entre les décorateurs.

    Centraliser ici permet d'éviter la duplication entre `login_required`
    et `admin_required`, et facilite l'ajout futur de mécanismes
    d'authentification alternatifs (API key, OAuth…).

    Returns:
        tuple: (user, None) si authentifié, ou (None, response_erreur) sinon.
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.lower().startswith("bearer "):
        return None, (jsonify({"error": "Token manquant"}), 401)

    # Le token est tout ce qui suit le préfixe "Bearer " (7 caractères)
    token = auth_header[7:]
    payload = decode_token(token)
    if payload is None:
        return None, (jsonify({"error": "Token invalide ou expiré"}), 401)

    # On vérifie que l'utilisateur n'a pas été soft-deleted depuis l'émission du token
    user = User.get_or_none(
        (User.id == payload["user_id"]) & (User.is_deleted == False)
    )
    if user is None:
        return None, (jsonify({"error": "Utilisateur introuvable"}), 401)

    # Vérification de la version du token : si le mot de passe a été changé
    # depuis l'émission du JWT, token_version en base sera supérieur à celle
    # du payload, forçant une reconnexion.
    if payload.get("token_version", 0) != user.token_version:
        return None, (jsonify({"error": "Session expirée, veuillez vous reconnecter"}), 401)

    return user, None


def login_required(f):
    """Décorateur : exige un JWT valide pour accéder à la route.

    Injecte l'utilisateur authentifié dans `g.current_user` pour
    qu'il soit accessible dans la vue sans nouvelle requête SQL.
    """

    @wraps(f)
    def decorated(*args, **kwargs):
        user, error_response = _authenticate()
        if error_response is not None:
            return error_response

        g.current_user = user
        return f(*args, **kwargs)

    return decorated


def admin_required(f):
    """Décorateur : exige un JWT valide ET le rôle `admin`.

    Ce décorateur est autonome — il n'est pas nécessaire de l'empiler
    avec `@login_required`. Il effectue les deux vérifications en un seul
    passage : authentification JWT puis contrôle du rôle.

    Retourne 403 (et non 401) si l'utilisateur est authentifié mais
    n'est pas admin, conformément à la sémantique HTTP.
    """

    @wraps(f)
    def decorated(*args, **kwargs):
        user, error_response = _authenticate()
        if error_response is not None:
            return error_response

        if user.role != "admin":
            return jsonify({"error": "Accès réservé aux administrateurs"}), 403

        g.current_user = user
        return f(*args, **kwargs)

    return decorated
