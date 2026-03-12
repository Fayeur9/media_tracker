import logging
import time
from collections import defaultdict

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

logger = logging.getLogger(__name__)

# Rate limiter global : 200 requêtes/minute par adresse IP.
# `get_remote_address` utilise l'IP du client (ou X-Forwarded-For derrière un proxy).
# `storage_uri="memory://"` : stockage en mémoire — non persistant et non partagé
# entre les workers gunicorn. En production multi-workers, utiliser Redis :
#   storage_uri="redis://localhost:6379"
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
    default_limits=["200 per minute"],
)


class LoginLockout:
    """Verrouillage de compte après trop de tentatives de connexion échouées.

    Mécanisme de défense contre les attaques par force brute sur l'endpoint
    de login : après MAX_ATTEMPTS échecs dans une fenêtre glissante de
    LOCKOUT_DURATION secondes, le compte est temporairement bloqué.

    LIMITATION : stockage en mémoire (defaultdict). Les données de verrouillage
    sont perdues au redémarrage du serveur et ne sont pas partagées entre les
    workers en multi-processus (gunicorn --workers > 1).
    TODO: remplacer par un backend Redis (ou la base MySQL) en production pour
    garantir la persistance et le partage inter-workers.
    """

    MAX_ATTEMPTS = 5
    LOCKOUT_DURATION = 900  # 15 minutes (en secondes)

    def __init__(self):
        # Dictionnaire {username: [timestamp_echec, ...]}
        # defaultdict évite de tester l'existence de la clé avant d'y accéder.
        self._attempts = defaultdict(list)

    def _cleanup(self, username):
        """Supprime les tentatives dont la fenêtre glissante est expirée.

        Appelé avant chaque vérification pour éviter de garder indéfiniment
        des données en mémoire. La fenêtre glissante signifie que le compteur
        se réinitialise naturellement après LOCKOUT_DURATION sans connexion réussie.
        """
        cutoff = time.time() - self.LOCKOUT_DURATION
        self._attempts[username] = [
            t for t in self._attempts[username] if t > cutoff
        ]

    def is_locked(self, username):
        """Vérifie si le compte est actuellement verrouillé.

        Returns:
            bool: True si le nombre de tentatives récentes atteint MAX_ATTEMPTS.
        """
        self._cleanup(username)
        return len(self._attempts[username]) >= self.MAX_ATTEMPTS

    def record_failure(self, username):
        """Enregistre l'horodatage d'une tentative de connexion échouée."""
        self._attempts[username].append(time.time())

    def reset(self, username):
        """Réinitialise le compteur après un login réussi.

        On supprime complètement l'entrée plutôt que de la vider pour
        libérer la mémoire sur les instances à long terme.
        """
        self._attempts.pop(username, None)


# Instance partagée — importée par les routes d'authentification
login_lockout = LoginLockout()
