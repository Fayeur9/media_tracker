"""Logger dédié aux événements de sécurité sensibles.

Séparer les logs de sécurité du logger applicatif général permet de :
- Les router vers un fichier ou un service d'audit distinct (SIEM, Datadog…)
- Appliquer une rétention plus longue que les logs applicatifs
- Chercher et alerter plus facilement sur les incidents de sécurité

En production, configurer un FileHandler (ou un handler réseau) sur ce logger
plutôt que le StreamHandler par défaut.
"""
import logging

# Logger nommé "security" — distinct du logger racine de l'application.
# On peut le configurer indépendamment dans logging.ini ou dictConfig.
_logger = logging.getLogger("security")
_logger.setLevel(logging.INFO)

# On ne crée le handler qu'une fois pour éviter les doublons si le module
# est réimporté (ex : lors des tests qui recréent l'app Flask).
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        logging.Formatter("[%(asctime)s] SECURITY %(levelname)s: %(message)s")
    )
    _logger.addHandler(_handler)


def log_failed_login(username, ip):
    """Journalise une tentative de connexion échouée (mauvais mot de passe)."""
    _logger.warning("Login échoué pour '%s' depuis %s", username, ip)


def log_account_locked(username, ip):
    """Journalise le verrouillage d'un compte après trop d'échecs consécutifs."""
    _logger.warning("Compte '%s' verrouillé après trop de tentatives depuis %s", username, ip)


def log_password_change(user_id, username, ip):
    """Journalise un changement de mot de passe (action sensible qui invalide les sessions)."""
    _logger.info("Mot de passe changé pour '%s' (id=%s) depuis %s", username, user_id, ip)


def log_email_change(user_id, username, old_email, new_email, ip):
    """Journalise un changement d'email (traçabilité en cas de compromission de compte)."""
    _logger.info("Email changé pour '%s' (id=%s): %s -> %s depuis %s", username, user_id, old_email, new_email, ip)


def log_account_deleted(user_id, username, ip):
    """Journalise la suppression (soft-delete) d'un compte utilisateur."""
    _logger.warning("Compte supprimé: '%s' (id=%s) depuis %s", username, user_id, ip)


def log_login_success(user_id, username, ip):
    """Journalise un login réussi — utile pour corréler avec les échecs en analyse forensique."""
    _logger.info("Login réussi pour '%s' (id=%s) depuis %s", username, user_id, ip)
