# Pattern "Application Factory" : permet d'instancier plusieurs configurations
# de l'app (test, prod) sans état global — requis pour pytest et gunicorn.
from flask import Flask, jsonify
from flask_compress import Compress
from flask_cors import CORS

from api.config import Config
from api.errors import register_error_handlers
from api.extensions import limiter
from models import db, create_tables

# Instance Compress créée ici pour pouvoir l'initialiser dans create_app()
# sans dépendance circulaire avec l'objet app.
compress = Compress()


def create_app():
    """Crée et configure l'application Flask (Application Factory).

    Cette approche permet de créer plusieurs instances de l'application
    avec des configurations différentes (test, production), ce qui est
    indispensable pour pytest et les déploiements multi-workers.

    Returns:
        Flask: l'application configurée et prête à recevoir des requêtes.
    """
    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY
    # Limite la taille des corps de requête pour prévenir les uploads abusifs
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB

    # Compression Gzip des réponses HTTP pour réduire la bande passante
    compress.init_app(app)

    # Rate limiter global (200 req/min par IP) — protège contre le scraping et les attaques
    limiter.init_app(app)

    # CORS restreint aux origines configurées ; supports_credentials permet
    # d'envoyer les cookies/headers Authorization depuis le frontend React.
    CORS(app, origins=Config.CORS_ORIGINS, supports_credentials=True)

    # Peewee ne gère pas les connexions automatiquement avec Flask :
    # on ouvre la connexion au début de chaque requête et on la ferme
    # systématiquement à la fin (même en cas d'exception).
    @app.before_request
    def _db_connect():
        if db.is_closed():
            db.connect()

    @app.teardown_request
    def _db_close(exc):
        if not db.is_closed():
            db.close()

    # Création des tables (+ migrations ALTER TABLE) au premier démarrage.
    # On gère manuellement la connexion car le contexte d'application n'a
    # pas encore de cycle de requête actif à ce stade.
    with app.app_context():
        if db.is_closed():
            db.connect()
        create_tables()
        if not db.is_closed():
            db.close()

    # En-têtes de sécurité HTTP ajoutés à chaque réponse :
    # - nosniff : empêche le sniffing de Content-Type par le navigateur
    # - DENY : interdit l'intégration dans un <iframe> (clickjacking)
    # - HSTS : force HTTPS pendant 1 an
    # - CSP : liste blanche des sources autorisées (images TMDB incluses)
    @app.after_request
    def _set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' https://image.tmdb.org data:; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'"
        )
        return response

    # Endpoint minimal pour les health checks (load balancer, Docker, etc.)
    @app.route("/api/v1/health")
    def health_check():
        return jsonify({"status": "ok"})

    # Import différé pour éviter les imports circulaires au moment
    # où les modèles ne sont pas encore tous chargés.
    from api.routes import register_routes
    register_routes(app)

    # Handlers JSON pour toutes les erreurs HTTP standard
    register_error_handlers(app)

    return app
