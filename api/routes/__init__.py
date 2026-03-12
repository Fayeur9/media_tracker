# Chaque domaine métier est isolé dans son propre blueprint pour faciliter
# la maintenance et permettre des préfixes d'URL distincts par domaine.
from api.routes.activity_routes import activity_bp
from api.routes.admin_routes import admin_bp
from api.routes.auth_routes import auth_bp
from api.routes.friends_routes import friends_bp
from api.routes.genre_routes import genre_bp
from api.routes.media_routes import media_bp
from api.routes.profile_routes import profile_bp
from api.routes.recommendations_routes import recommendations_bp
from api.routes.season_routes import season_bp
from api.routes.stats_routes import stats_bp
from api.routes.tmdb_routes import tmdb_bp
from api.routes.tops_routes import tops_bp
from api.routes.watchlist_routes import watchlist_bp


def register_routes(app):
    """Enregistre tous les blueprints Flask sur l'application.

    Tous les blueprints partagent le préfixe /api/v1/ défini dans chaque module.
    L'ordre d'enregistrement n'a pas d'importance fonctionnelle ici car aucun
    blueprint ne dépend d'un autre au niveau du routage.
    """
    app.register_blueprint(admin_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(media_bp)
    app.register_blueprint(genre_bp)
    app.register_blueprint(watchlist_bp)
    app.register_blueprint(season_bp)
    app.register_blueprint(tops_bp)
    app.register_blueprint(friends_bp)
    app.register_blueprint(recommendations_bp)
    app.register_blueprint(stats_bp)
    app.register_blueprint(activity_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(tmdb_bp)
