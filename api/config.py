import json
import os
import warnings

# Charge le fichier .env dans les variables d'environnement au démarrage.
# En production (Docker, systemd), les variables sont injectées directement
# dans l'environnement du processus et load_dotenv() est sans effet.
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Centralise toute la configuration de l'application.

    Les valeurs sont lues depuis les variables d'environnement (fichier .env
    en développement, variables système en production). Les valeurs par défaut
    ne sont là que pour faciliter le démarrage en local — elles ne sont
    pas sûres pour un déploiement en production.
    """

    # Clé de signature des JWT et des sessions Flask.
    # DOIT être remplacée par une valeur aléatoire longue en production.
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-production")

    # Hôte et port d'écoute du serveur Flask/gunicorn
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", 8000))

    # Le mode debug active le rechargement automatique et les tracebacks HTTP.
    # Ne jamais activer en production (expose les internals).
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"

    # Liste JSON des origines CORS autorisées.
    # En dev : le serveur Vite (5173). En prod : le domaine public.
    CORS_ORIGINS = json.loads(os.getenv("CORS_ORIGINS", '["http://localhost:5173"]'))

    # Durée de vie des JWT — 4h est un bon compromis entre sécurité et confort.
    # Une valeur plus courte nécessiterait un mécanisme de refresh token.
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", 4))

    # Token Bearer TMDB (API v4 "Read Access Token").
    # Sans ce token, toute recherche ou import depuis TMDB échouera.
    TMDB_API_TOKEN = os.getenv("TMDB_API_TOKEN", "")

    # URLs de base de l'API et du CDN d'images TMDB
    TMDB_BASE_URL = "https://api.themoviedb.org/3"
    TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p"


# Avertissement au démarrage si la SECRET_KEY est celle par défaut.
# Utilise warnings et non un logger car le logging n'est pas encore configuré
# au moment où ce module est importé.
if Config.SECRET_KEY == "dev-secret-change-in-production":
    warnings.warn("⚠️  SECRET_KEY non configurée ! Ne pas utiliser en production.", stacklevel=2)
