from flask import Blueprint, jsonify, request

from api.auth import login_required
from api.serializers import batch_load_avg_ratings, batch_load_genres, serialize_media
from models import Media

media_bp = Blueprint("media", __name__, url_prefix="/api/v1/media")


@media_bp.route("", methods=["GET"])
@login_required
def search_media():
    """Recherche et filtre le catalogue local de médias avec pagination.

    Le catalogue ne contient que les médias déjà importés depuis TMDB (via watchlist
    ou recommandations). Ce n'est pas une recherche live sur TMDB — pour ça, voir
    les routes /api/v1/tmdb/search.

    Les genres et notes moyennes sont chargés en batch pour éviter les N+1 queries.
    La taille de page est plafonnée à 100 pour limiter la charge serveur.
    """
    title = request.args.get("title")
    media_type = request.args.get("type")
    genre = request.args.get("genre")
    year_str = request.args.get("year")
    # Validation souple : on ignore les valeurs non numériques plutôt que de retourner une erreur
    year = int(year_str) if year_str and year_str.isdigit() else None
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)

    query = Media.search(title=title, media_type=media_type, genre=genre, year=year)
    total = query.count()
    results = list(query.order_by(Media.title).paginate(page, per_page))
    total_pages = max(1, (total + per_page - 1) // per_page)

    # Batch loading : on collecte les IDs puis charge genres et notes en deux requêtes
    # au lieu d'une requête par média (pattern N+1)
    media_ids = [m.id for m in results]
    genres_map = batch_load_genres(media_ids)
    ratings_map = batch_load_avg_ratings(media_ids)

    return jsonify({
        "results": [serialize_media(m, include_genres=True, include_avg_rating=True,
                                    _genres_map=genres_map, _ratings_map=ratings_map) for m in results],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    })


@media_bp.route("/<int:media_id>", methods=["GET"])
@login_required
def get_media(media_id):
    """Retourne le détail d'un média local par son ID interne.

    Filtre explicitement les médias soft-deletés pour ne pas les exposer,
    même si leur ID est connu.
    """
    media = Media.get_or_none((Media.id == media_id) & (Media.is_deleted == False))
    if media is None:
        return jsonify({"error": "Média introuvable"}), 404
    return jsonify({"media": serialize_media(media, include_genres=True, include_avg_rating=True)})


@media_bp.route("/by-tmdb/<int:tmdb_id>", methods=["GET"])
@login_required
def get_media_by_tmdb(tmdb_id):
    """Lookup d'un média local par son tmdb_id.

    Utile côté frontend pour vérifier si un résultat TMDB est déjà dans le catalogue
    local sans connaître son ID interne. Retourne 404 si le média n'a pas encore été
    importé (c'est-à-dire que personne ne l'a ajouté à sa watchlist).
    """
    media = Media.get_or_none((Media.tmdb_id == tmdb_id) & (Media.is_deleted == False))
    if media is None:
        return jsonify({"error": "Média introuvable"}), 404
    return jsonify({"media": serialize_media(media, include_genres=True, include_avg_rating=True)})
