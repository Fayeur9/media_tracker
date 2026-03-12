import os
import uuid

from flask import Blueprint, g, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from api.auth import encode_token, login_required
from api.extensions import limiter
from api.security_logger import log_password_change, log_email_change, log_account_deleted
from api.serializers import serialize_user
from api.validators import is_valid_email, is_valid_password
from models import Friendship, User, Watchlist

profile_bp = Blueprint("profile", __name__, url_prefix="/api/v1/profile")

# Formats autorisés pour les avatars — double vérification extension + MIME type
# pour se protéger contre les uploads avec extension falsifiée
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "avatars")


def _allowed_file(filename):
    """Vérifie que le fichier a une extension autorisée."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _detect_image_type(header):
    """Détecte le type MIME réel d'une image par ses magic bytes.

    Prend les 12 premiers octets du fichier (déjà lus par l'appelant).
    Retourne le MIME type réel, ou None si le format n'est pas reconnu.
    Indépendant du Content-Type fourni par le client, qui peut être falsifié.
    """
    if header[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if header[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if header[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    return None


@profile_bp.route("", methods=["GET"])
@login_required
def get_profile():
    """Retourne le profil de l'utilisateur connecté avec ses compteurs sociaux.

    Les compteurs (amis, médias) sont calculés à la volée plutôt que stockés,
    pour garantir leur cohérence après des suppressions soft-delete.
    """
    user = g.current_user
    friends_count = (
        Friendship.select()
        .where((Friendship.user == user) & (Friendship.is_deleted == False))
        .count()
    )
    media_count = (
        Watchlist.select()
        .where((Watchlist.user == user) & (Watchlist.is_deleted == False))
        .count()
    )
    return jsonify({
        "user": serialize_user(user),
        "friends_count": friends_count,
        "media_count": media_count,
    })


@profile_bp.route("/password", methods=["PATCH"])
@login_required
@limiter.limit("5 per minute")
def change_password():
    """Change le mot de passe de l'utilisateur connecté.

    Après un changement réussi, le token_version est incrémenté pour invalider
    toutes les sessions actives (y compris les autres appareils). Un nouveau token
    est immédiatement renvoyé pour que la session courante reste active.
    Le rate limiting (5/min) protège contre les attaques par force brute.
    """
    user = g.current_user
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if not current_password or not new_password:
        return jsonify({"error": "Mot de passe actuel et nouveau requis"}), 400

    if not User.check_password(current_password, user.password):
        return jsonify({"error": "Mot de passe actuel incorrect"}), 401

    if not is_valid_password(new_password):
        return jsonify({"error": "Le nouveau mot de passe doit contenir au moins 8 caractères"}), 400

    user.password = User.hash_password(new_password)
    # Incrémenter token_version invalide tous les JWT existants pour cet utilisateur
    user.token_version += 1
    user.save()
    log_password_change(user.id, user.username, request.remote_addr)
    # On génère un nouveau token avec la nouvelle version pour maintenir la session courante
    token = encode_token(user.id, user.token_version)
    return jsonify({"message": "Mot de passe modifié avec succès", "token": token})


@profile_bp.route("/email", methods=["PATCH"])
@login_required
def change_email():
    """Change l'adresse email de l'utilisateur connecté.

    Vérifie l'unicité de l'email parmi les comptes actifs uniquement —
    un email d'un compte soft-deleté peut être réutilisé.
    """
    user = g.current_user
    data = request.get_json(silent=True) or {}
    new_email = (data.get("email") or "").strip()

    if not new_email or not is_valid_email(new_email):
        return jsonify({"error": "Email invalide"}), 400

    # On exclut l'utilisateur lui-même pour autoriser la "re-soumission" du même email
    existing = User.get_or_none(
        (User.email == new_email) & (User.is_deleted == False) & (User.id != user.id)
    )
    if existing:
        return jsonify({"error": "Cet email est déjà utilisé"}), 409

    old_email = user.email
    user.email = new_email
    user.save()
    log_email_change(user.id, user.username, old_email, new_email, request.remote_addr)
    return jsonify({"user": serialize_user(user)})


@profile_bp.route("", methods=["DELETE"])
@login_required
def delete_account():
    """Supprime le compte de l'utilisateur après confirmation par mot de passe.

    Utilise un soft-delete en cascade : watchlist, amitiés et recommandations
    sont marqués is_deleted mais non effacés, pour préserver l'historique
    et permettre une éventuelle restauration par un admin.
    Le mot de passe est requis pour éviter les suppressions accidentelles ou
    par un tiers ayant accès à une session ouverte.
    """
    user = g.current_user
    data = request.get_json(silent=True) or {}
    password = data.get("password") or ""

    if not password:
        return jsonify({"error": "Mot de passe requis pour confirmer la suppression"}), 400

    if not User.check_password(password, user.password):
        return jsonify({"error": "Mot de passe incorrect"}), 401

    username = user.username
    user.soft_delete_cascade()
    log_account_deleted(user.id, username, request.remote_addr)
    return jsonify({"message": f"Compte '{username}' supprimé"})


@profile_bp.route("/avatar", methods=["POST"])
@login_required
@limiter.limit("10 per minute")
def upload_avatar():
    """Téléverse un nouvel avatar pour l'utilisateur connecté.

    L'ancien fichier est supprimé du disque avant d'écrire le nouveau,
    pour éviter l'accumulation de fichiers orphelins.
    Le nom de fichier est généré avec UUID partiel pour éviter les collisions
    et rendre les URLs imprévisibles (sécurité par obscurité basique).
    Double validation : extension ET Content-Type pour contrer les uploads malveillants.
    """
    user = g.current_user
    if "avatar" not in request.files:
        return jsonify({"error": "Aucun fichier envoyé"}), 400

    file = request.files["avatar"]
    if file.filename == "":
        return jsonify({"error": "Aucun fichier sélectionné"}), 400

    if not _allowed_file(file.filename):
        return jsonify({"error": "Format non supporté (png, jpg, jpeg, gif, webp)"}), 400

    # Première passe rapide : Content-Type déclaré par le client
    if file.content_type not in ALLOWED_MIME_TYPES:
        return jsonify({"error": "Type MIME non autorisé"}), 400

    # Vérification de la taille avant d'écrire sur le disque (5 Mo max)
    file.seek(0, 2)
    size = file.tell()
    file.seek(0)
    if size > 5 * 1024 * 1024:
        return jsonify({"error": "Le fichier ne doit pas dépasser 5 Mo"}), 400

    # Validation par magic bytes — vérité de référence, indépendante du Content-Type client
    header = file.read(12)
    file.seek(0)
    if _detect_image_type(header) is None:
        return jsonify({"error": "Le contenu du fichier ne correspond pas à une image valide"}), 400

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    safe_name = secure_filename(file.filename)
    ext = safe_name.rsplit(".", 1)[1].lower()
    # Format : {user_id}_{uuid_court}.{ext} — unicité garantie même en cas d'upload simultané
    filename = f"{user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    new_path = os.path.join(UPLOAD_FOLDER, filename)

    # Ordre atomique : écrire → sauvegarder en base → supprimer l'ancien
    # Si l'écriture ou le save() échoue, l'ancien avatar reste intact.
    file.save(new_path)

    old_avatar = user.avatar
    user.avatar = filename
    user.save()

    # Suppression de l'ancien fichier seulement après que le save() a réussi
    if old_avatar:
        old_path = os.path.join(UPLOAD_FOLDER, old_avatar)
        try:
            if os.path.exists(old_path):
                os.remove(old_path)
        except OSError:
            pass  # Fichier déjà supprimé ou permissions — non bloquant

    return jsonify({"user": serialize_user(user)})


@profile_bp.route("/avatar", methods=["DELETE"])
@login_required
def delete_avatar():
    """Supprime l'avatar de l'utilisateur et son fichier physique sur le disque."""
    user = g.current_user
    if user.avatar:
        old_path = os.path.join(UPLOAD_FOLDER, user.avatar)
        try:
            if os.path.exists(old_path):
                os.remove(old_path)
        except OSError:
            pass  # Fichier déjà supprimé ou permissions — non bloquant
        user.avatar = None
        user.save()
    return jsonify({"user": serialize_user(user)})


@profile_bp.route("/avatar/<filename>", methods=["GET"])
def serve_avatar(filename):
    """Sert un fichier avatar depuis le dossier d'uploads.

    Pas d'auth requise : les images sont chargées via <img src> sans header
    Authorization. La non-devinabilité des noms (UUID) suffit comme protection.
    secure_filename() bloque les path traversal attacks (ex : ../../etc/passwd).
    """
    safe = secure_filename(filename)
    if not safe:
        return jsonify({"error": "Nom de fichier invalide"}), 400
    return send_from_directory(UPLOAD_FOLDER, safe)
