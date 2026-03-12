import logging

from flask import Blueprint, g, jsonify, request

from api.auth import encode_token, decode_token, login_required
from api.extensions import limiter, login_lockout
from api.security_logger import log_failed_login, log_account_locked, log_login_success
from api.serializers import serialize_user
from api.validators import is_valid_email, is_valid_password
from models import User

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("10 per minute")
def login():
    """Authentifie un utilisateur et retourne un JWT.

    Le flux de sécurité est le suivant :
      1. Vérification du verrouillage de compte (LoginLockout en mémoire)
      2. Vérification des identifiants via User.authenticate (bcrypt)
      3. En cas d'échec : enregistrement de l'échec + journalisation sécurité
      4. En cas de succès : réinitialisation du compteur + émission du JWT

    Le token embarque token_version pour permettre l'invalidation globale de
    tous les tokens existants lors d'un changement de mot de passe.

    Corps JSON :
        username (str) : nom d'utilisateur
        password (str) : mot de passe en clair

    Retourne :
        200 : token JWT + objet utilisateur sérialisé
        400 : champs manquants
        401 : identifiants incorrects
        429 : compte temporairement verrouillé après trop d'échecs
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Nom d'utilisateur et mot de passe requis"}), 400

    ip = request.remote_addr

    # Le verrouillage est vérifié avant l'authentification pour court-circuiter
    # les tentatives de brute-force sans toucher à la base de données.
    if login_lockout.is_locked(username):
        log_account_locked(username, ip)
        return jsonify({"error": "Compte temporairement verrouillé, réessayez dans 15 minutes"}), 429

    user = User.authenticate(username, password)
    if user is None:
        login_lockout.record_failure(username)
        log_failed_login(username, ip)
        return jsonify({"error": "Identifiants incorrects"}), 401

    login_lockout.reset(username)
    log_login_success(user.id, user.username, ip)
    token = encode_token(user.id, user.token_version)
    return jsonify({"token": token, "user": serialize_user(user)}), 200


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per minute")
def register():
    """Crée un nouveau compte utilisateur et retourne un JWT d'emblée.

    L'unicité est vérifiée sur username ET email en une seule requête OR
    pour éviter un timing oracle : deux requêtes séparées révèleraient lequel
    est déjà pris selon le temps de réponse différentiel.

    Le token est émis immédiatement pour que l'utilisateur soit connecté
    dès la fin de l'inscription, sans aller-retour supplémentaire.

    Corps JSON :
        username (str) : nom d'utilisateur souhaité
        email    (str) : adresse email valide
        password (str) : mot de passe (min. 8 caractères)

    Retourne :
        201 : token JWT + objet utilisateur
        400 : validation échouée (champ manquant, format invalide, mot de passe trop court)
        409 : nom d'utilisateur ou email déjà utilisé
        500 : erreur inattendue
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if not username:
        return jsonify({"error": "Nom d'utilisateur requis"}), 400
    if len(username) > 50:
        return jsonify({"error": "Le nom d'utilisateur ne doit pas dépasser 50 caractères"}), 400
    if not email or not is_valid_email(email):
        return jsonify({"error": "Email invalide"}), 400
    if not is_valid_password(password):
        return jsonify({"error": "Le mot de passe doit contenir au moins 8 caractères"}), 400

    # Vérification d'unicité combinée sur username et email en une seule requête
    # pour éviter de révéler lequel est déjà pris par un timing différentiel.
    if User.get_or_none(
        ((User.username == username) | (User.email == email))
        & (User.is_deleted == False)
    ):
        return jsonify({"error": "Ce nom d'utilisateur ou email est déjà utilisé"}), 409

    try:
        user = User.register(username, email, password)
        token = encode_token(user.id, user.token_version)
        return jsonify({"token": token, "user": serialize_user(user)}), 201
    except Exception:
        logger.exception("Erreur lors de l'inscription")
        return jsonify({"error": "Erreur lors de l'inscription"}), 500


@auth_bp.route("/refresh", methods=["POST"])
@login_required
def refresh():
    """Renouvelle le JWT de l'utilisateur connecté sans redemander les identifiants.

    Le passage par @login_required garantit que le token courant est valide et
    que token_version n'a pas changé (changement de mot de passe). On émet un
    nouveau token avec une nouvelle date d'expiration.

    Retourne :
        200 : nouveau token JWT
        401 : token invalide, expiré ou révoqué
    """
    token = encode_token(g.current_user.id, g.current_user.token_version)
    return jsonify({"token": token}), 200


