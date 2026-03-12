import logging

from flask import Blueprint, jsonify, request

from api.auth import login_required
from api.tmdb import search_multi, search_movies, search_tv, get_movie_details, get_tv_details, get_credits

logger = logging.getLogger(__name__)

# Ce blueprint est un proxy vers l'API TMDB : il relaie les requêtes du frontend
# sans stocker de données localement. L'import dans le catalogue se fait uniquement
# quand l'utilisateur ajoute un média à sa watchlist (via get_or_create_from_tmdb).
tmdb_bp = Blueprint("tmdb", __name__, url_prefix="/api/v1/tmdb")


@tmdb_bp.route("/search", methods=["GET"])
@login_required
def tmdb_search():
    """Recherche des médias sur TMDB en temps réel.

    Trois modes selon le paramètre 'type' :
    - 'movie' : films uniquement
    - 'series', 'tv' ou 'anime' : séries TV (le filtre anime est appliqué côté résultats)
    - (absent) : recherche multi tous types via l'endpoint /search/multi de TMDB

    Les erreurs TMDB remontent en 502 (Bad Gateway) pour distinguer les pannes
    de service externe des erreurs applicatives (4xx).
    """
    query = request.args.get("query", "").strip()
    if not query:
        return jsonify({"error": "Le paramètre 'query' est requis"}), 400

    media_type = request.args.get("type", "")
    page = request.args.get("page", 1, type=int)

    try:
        if media_type == "movie":
            data = search_movies(query, page)
        elif media_type in ("series", "tv", "anime"):
            data = search_tv(query, page)
            if media_type == "anime":
                # TMDB ne distingue pas les animes nativement : on filtre sur le media_type
                # retourné par notre couche tmdb.py qui détecte l'anime via origin_country
                data["results"] = [r for r in data["results"] if r["media_type"] == "anime"]
        else:
            data = search_multi(query, page)

        return jsonify(data)
    except Exception:
        logger.exception("Erreur TMDB")
        return jsonify({"error": "Erreur lors de la communication avec TMDB"}), 502


@tmdb_bp.route("/details/<int:tmdb_id>", methods=["GET"])
@login_required
def tmdb_details(tmdb_id):
    """Récupère les détails complets d'un film ou série depuis TMDB.

    Utilisé par le frontend pour afficher la fiche détaillée avant qu'un utilisateur
    n'ajoute le média à sa watchlist. À ce stade, le média peut ne pas encore exister
    dans le catalogue local.
    """
    media_type = request.args.get("type", "movie")

    try:
        if media_type == "movie":
            data = get_movie_details(tmdb_id)
        else:
            data = get_tv_details(tmdb_id)
        return jsonify({"details": data})
    except Exception:
        logger.exception("Erreur TMDB")
        return jsonify({"error": "Erreur lors de la communication avec TMDB"}), 502


@tmdb_bp.route("/credits/<int:tmdb_id>", methods=["GET"])
@login_required
def tmdb_credits(tmdb_id):
    """Récupère le casting et les réalisateurs depuis TMDB.

    Ces données ne sont pas stockées localement (trop volumineuses et rarement consultées),
    elles sont donc toujours récupérées en direct depuis l'API TMDB.
    """
    media_type = request.args.get("type", "movie")

    try:
        data = get_credits(tmdb_id, media_type)
        return jsonify(data)
    except Exception:
        logger.exception("Erreur TMDB")
        return jsonify({"error": "Erreur lors de la communication avec TMDB"}), 502
