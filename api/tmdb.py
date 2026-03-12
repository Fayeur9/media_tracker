"""Service TMDB — recherche et récupération de métadonnées.

Ce module implémente une architecture "cache-first" : la table Media locale
sert de cache persistant pour les données TMDB. On n'appelle jamais TMDB
pour un média déjà en base — ce qui réduit la latence, économise les quotas
API et garantit la cohérence des données même si TMDB est indisponible.

Flux principal : get_or_create_from_tmdb() est la seule fonction appelée
depuis les routes (watchlist, recommandations). Toutes les autres sont des
helpers internes.
"""

import logging

import requests
from peewee import IntegrityError
from api.config import Config

logger = logging.getLogger(__name__)

# En-têtes communs à toutes les requêtes TMDB.
# L'API v4 utilise un Bearer token (TMDB_API_TOKEN) et non une clé query string.
# La fonction est appelée à la demande pour éviter "Bearer None" si TMDB_API_TOKEN
# n'est pas encore chargé au moment de l'import du module.
def _get_headers():
    return {
        "Authorization": f"Bearer {Config.TMDB_API_TOKEN}",
        "accept": "application/json",
    }

# Cache en mémoire du mapping {tmdb_genre_id: nom} pour éviter de rappeler
# l'API à chaque recherche. Se réinitialise au redémarrage du serveur.
TMDB_GENRE_MAP = None


def _get(endpoint, params=None):
    """Effectue un appel GET authentifié à l'API TMDB v3.

    La langue est forcée en français pour que les titres et synopsis
    soient localisés. Le timeout de 10s évite de bloquer un worker Flask
    indéfiniment si TMDB est lent.

    Args:
        endpoint: chemin relatif (ex : "/search/multi").
        params: paramètres query string supplémentaires.

    Returns:
        dict: corps de la réponse JSON.

    Raises:
        requests.HTTPError: si le statut HTTP indique une erreur (4xx, 5xx).
    """
    url = f"{Config.TMDB_BASE_URL}{endpoint}"
    params = params or {}
    params.setdefault("language", "fr-FR")
    resp = requests.get(url, headers=_get_headers(), params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def _load_genre_map():
    """Charge et met en cache le mapping {id_genre_tmdb: nom} pour films et séries.

    TMDB utilise des IDs numériques pour les genres dans les résultats de
    recherche (ex: 16 = Animation). Ce mapping permet de les convertir en
    noms lisibles sans appel API supplémentaire par résultat.

    Le cache est initialisé une seule fois et partagé pour toute la durée
    de vie du processus (acceptable car les genres TMDB changent très rarement).

    Returns:
        dict: {genre_id (int): nom (str)}.
    """
    global TMDB_GENRE_MAP
    if TMDB_GENRE_MAP is not None:
        return TMDB_GENRE_MAP
    TMDB_GENRE_MAP = {}
    # Les genres films et séries sont dans deux endpoints séparés chez TMDB
    for kind in ("movie", "tv"):
        data = _get(f"/genre/{kind}/list")
        for g in data.get("genres", []):
            TMDB_GENRE_MAP[g["id"]] = g["name"]
    return TMDB_GENRE_MAP


def _poster_url(path, size="w500"):
    """Construit l'URL complète d'une image TMDB à partir de son chemin relatif.

    TMDB retourne des chemins relatifs (ex : "/abc123.jpg") qu'il faut préfixer
    avec l'URL du CDN et la taille souhaitée.

    Args:
        path: chemin relatif retourné par TMDB (peut être None).
        size: taille de l'image (w92, w185, w500, original…).

    Returns:
        str: URL complète, ou None si path est absent.
    """
    if not path:
        return None
    return f"{Config.TMDB_IMAGE_BASE}/{size}{path}"


def search_multi(query, page=1):
    """Recherche multi-type (films + séries + animes) sur TMDB.

    Filtre les résultats pour n'inclure que les films et séries TV
    (TMDB retourne aussi des personnes dans la recherche multi).

    Returns:
        dict: {results, page, total_pages, total_results}.
    """
    data = _get("/search/multi", {"query": query, "page": page, "include_adult": False})
    genre_map = _load_genre_map()
    results = []
    for item in data.get("results", []):
        media_type = item.get("media_type")
        # On ignore les résultats "person" qui n'ont pas de sens dans ce contexte
        if media_type not in ("movie", "tv"):
            continue
        results.append(_format_result(item, media_type, genre_map))
    return {
        "results": results,
        "page": data.get("page", 1),
        "total_pages": data.get("total_pages", 1),
        "total_results": data.get("total_results", 0),
    }


def search_movies(query, page=1):
    """Recherche uniquement des films sur TMDB.

    Returns:
        dict: {results, page, total_pages, total_results}.
    """
    data = _get("/search/movie", {"query": query, "page": page, "include_adult": False})
    genre_map = _load_genre_map()
    return {
        "results": [_format_result(item, "movie", genre_map) for item in data.get("results", [])],
        "page": data.get("page", 1),
        "total_pages": data.get("total_pages", 1),
        "total_results": data.get("total_results", 0),
    }


def search_tv(query, page=1):
    """Recherche uniquement des séries et animes sur TMDB.

    TMDB ne distingue pas séries et animes — la détection d'anime
    est faite côté application via _is_anime().

    Returns:
        dict: {results, page, total_pages, total_results}.
    """
    data = _get("/search/tv", {"query": query, "page": page, "include_adult": False})
    genre_map = _load_genre_map()
    return {
        "results": [_format_result(item, "tv", genre_map) for item in data.get("results", [])],
        "page": data.get("page", 1),
        "total_pages": data.get("total_pages", 1),
        "total_results": data.get("total_results", 0),
    }


def get_movie_details(tmdb_id):
    """Récupère les détails complets d'un film (avec crédits en une seule requête).

    `append_to_response` est une fonctionnalité TMDB qui fusionne plusieurs
    endpoints en un seul appel, évitant une requête supplémentaire pour les crédits.

    Returns:
        dict: détails formatés du film.
    """
    data = _get(f"/movie/{tmdb_id}", {"append_to_response": "credits"})
    return _format_details(data, "movie")


def get_tv_details(tmdb_id):
    """Récupère les détails complets d'une série ou anime (avec crédits).

    Returns:
        dict: détails formatés de la série/anime.
    """
    data = _get(f"/tv/{tmdb_id}", {"append_to_response": "credits"})
    return _format_details(data, "tv")


def get_credits(tmdb_id, media_type="movie"):
    """Récupère les crédits (cast + réalisateurs) d'un film ou série.

    Returns:
        dict: {cast: [...], directors: [...]}.
    """
    endpoint = "movie" if media_type == "movie" else "tv"
    data = _get(f"/{endpoint}/{tmdb_id}/credits")
    return _format_credits(data)


def _is_anime(item):
    """Détecte heuristiquement si une entrée TV TMDB est un anime.

    Critères : genre Animation (id=16) ET origine japonaise (pays JP
    ou langue originale japonaise). Cette heuristique couvre la quasi-totalité
    des animes sans faux positifs sur les dessins animés occidentaux.

    Args:
        item: entrée brute de l'API TMDB (résultat ou détails).

    Returns:
        bool: True si l'entrée est probablement un anime.
    """
    genre_ids = item.get("genre_ids", [])
    genres = item.get("genres", [])
    # Les détails utilisent "genres" (objets), les résultats "genre_ids" (entiers)
    if genres:
        genre_ids = [g["id"] for g in genres]
    is_animation = 16 in genre_ids
    origin = item.get("origin_country", [])
    original_language = item.get("original_language", "")
    return is_animation and ("JP" in origin or original_language == "ja")


def _format_result(item, media_type, genre_map):
    """Formate un résultat brut TMDB en dictionnaire normalisé pour l'API.

    Normalise les différences de nommage entre films (title, release_date)
    et séries (name, first_air_date), et détecte les animes.

    Args:
        item: entrée brute de l'API TMDB.
        media_type: "movie" ou "tv".
        genre_map: mapping {id: nom} des genres TMDB.

    Returns:
        dict: résultat normalisé pour le frontend.
    """
    if media_type == "movie":
        title = item.get("title", "")
        year_str = (item.get("release_date") or "")[:4]
        our_type = "movie"
    else:
        title = item.get("name", "")
        year_str = (item.get("first_air_date") or "")[:4]
        # Distinguer anime et série classique à partir des métadonnées TMDB
        our_type = "anime" if _is_anime(item) else "series"

    genre_names = [genre_map.get(gid, "") for gid in item.get("genre_ids", []) if genre_map.get(gid)]

    return {
        "tmdb_id": item["id"],
        "title": title,
        "media_type": our_type,
        "type_label": {"movie": "Film", "series": "Série", "anime": "Anime"}.get(our_type, our_type),
        # On ne garde que l'année pour ne pas stocker la date complète inutilement
        "year": int(year_str) if year_str and year_str.isdigit() else None,
        "synopsis": item.get("overview", ""),
        "poster_path": _poster_url(item.get("poster_path")),
        "vote_average": item.get("vote_average"),
        "genre_names": genre_names,
        "original_title": item.get("original_title") or item.get("original_name", ""),
    }


def _format_details(data, media_type):
    """Formate les détails complets TMDB en dictionnaire normalisé.

    Inclut les saisons pour les séries/animes et extrait le réalisateur
    depuis les crédits (films) ou les créateurs (séries).

    Args:
        data: réponse brute TMDB (avec `credits` fusionné si append_to_response).
        media_type: "movie" ou "tv".

    Returns:
        dict: détails complets normalisés.
    """
    if media_type == "movie":
        title = data.get("title", "")
        year_str = (data.get("release_date") or "")[:4]
        our_type = "movie"
        episodes = 1
    else:
        title = data.get("name", "")
        year_str = (data.get("first_air_date") or "")[:4]
        our_type = "anime" if _is_anime(data) else "series"
        episodes = data.get("number_of_episodes") or None

    genre_names = [g["name"] for g in data.get("genres", [])]

    result = {
        "tmdb_id": data["id"],
        "title": title,
        "media_type": our_type,
        "type_label": {"movie": "Film", "series": "Série", "anime": "Anime"}.get(our_type, our_type),
        "year": int(year_str) if year_str and year_str.isdigit() else None,
        "episodes": episodes,
        "synopsis": data.get("overview", ""),
        "poster_path": _poster_url(data.get("poster_path")),
        "vote_average": data.get("vote_average"),
        "genre_names": genre_names,
        "original_title": data.get("original_title") or data.get("original_name", ""),
    }

    # Extraction du réalisateur : "Director" dans le crew pour les films,
    # "created_by" (champ dédié) pour les séries — les deux structures diffèrent.
    credits = data.get("credits", {})
    if media_type == "movie":
        directors = [c["name"] for c in credits.get("crew", []) if c.get("job") == "Director"]
    else:
        # Pour les séries, on prend les créateurs
        directors = [c["name"] for c in data.get("created_by", [])]
    result["director"] = ", ".join(directors) if directors else None

    # Les saisons ne s'appliquent qu'aux séries/animes
    if media_type == "tv":
        seasons = []
        for s in data.get("seasons", []):
            # La saison 0 ("Specials") regroupe des épisodes hors-série non pertinents
            if s.get("season_number", 0) == 0:
                continue
            seasons.append({
                "season_number": s["season_number"],
                "title": s.get("name"),
                "episode_count": s.get("episode_count", 0),
            })
        result["seasons"] = seasons

    return result


def get_or_create_from_tmdb(tmdb_id, media_type):
    """Récupère ou crée un Media local à partir d'un identifiant TMDB.

    C'est la fonction centrale de l'architecture cache-first. Elle garantit
    qu'on ne crée jamais de doublon en base et qu'on ne rappelle jamais TMDB
    pour un média déjà connu.

    Cas gérés :
    1. Le média existe en base (même soft-deleted) → on le restaure et le retourne.
    2. Le média n'existe pas → appel TMDB, création Media + genres + saisons.
    3. Conflit UNIQUE (même titre/type/année sans tmdb_id) → on rattache le tmdb_id
       au média existant plutôt que de lever une erreur.

    La transaction atomique (atomic()) garantit qu'un média créé partiellement
    (genres ou saisons échouées) est annulé, évitant les états incohérents.

    Args:
        tmdb_id: identifiant TMDB (int ou str).
        media_type: type TMDB : "movie" ou "tv".

    Returns:
        Media: instance du modèle local (nouvelle ou existante).

    Raises:
        IntegrityError: uniquement si le conflit UNIQUE ne peut pas être résolu.
        requests.HTTPError: si l'appel TMDB échoue.
    """
    from models import Genre, Media, MediaGenre
    from models.season import Season

    tmdb_id = int(tmdb_id)

    # 1. Recherche par tmdb_id en priorité — inclut les soft-deleted pour
    #    les restaurer plutôt que de créer un doublon.
    existing = Media.get_or_none(Media.tmdb_id == tmdb_id)
    if existing:
        if existing.is_deleted:
            existing.is_deleted = False
            existing.save()
        return existing

    # 2. Récupération des métadonnées TMDB — effectuée seulement si nécessaire
    if media_type == "movie":
        details = get_movie_details(tmdb_id)
    else:
        details = get_tv_details(tmdb_id)

    our_type = details["media_type"]  # movie, series, ou anime (après détection _is_anime)

    # 3. Création atomique : si une étape échoue (genres, saisons),
    #    toute la transaction est annulée (pas de Media orphelin).
    database = Media._meta.database
    with database.atomic():
        try:
            media = Media.create(
                title=details["title"],
                media_type=our_type,
                year=details.get("year"),
                episodes=details.get("episodes"),
                synopsis=details.get("synopsis"),
                tmdb_id=tmdb_id,
                poster_path=details.get("poster_path"),
                director=details.get("director"),
            )
        except IntegrityError:
            # Un média avec le même (title, media_type, year) existe sans tmdb_id.
            # Cas courant : le média a été créé manuellement avant l'intégration TMDB.
            # On rattache le tmdb_id plutôt que de créer un doublon.
            title = details["title"]
            year = details.get("year")
            logger.warning(
                f"[TMDB] Collision détectée : tmdb_id={tmdb_id} → "
                f"fallback sur (title={title}, type={our_type}, year={year})"
            )
            candidates = list(
                Media.select().where(
                    (Media.title == title)
                    & (Media.media_type == our_type)
                    & (Media.year == year)
                )
            )
            if len(candidates) > 1:
                logger.warning(
                    f"[TMDB] Attention : {len(candidates)} candidats trouvés pour "
                    f"(title={title}, type={our_type}, year={year}) — "
                    f"risque de rattachement incorrect du tmdb_id={tmdb_id}"
                )
                # Priorité au candidat dont le tmdb_id correspond déjà (cas de re-création)
                exact = next((m for m in candidates if m.tmdb_id == tmdb_id), None)
                media = exact if exact else candidates[0]
            elif len(candidates) == 1:
                media = candidates[0]
            else:
                media = None

            if media:
                media.tmdb_id = tmdb_id
                # On enrichit les champs manquants sans écraser les données existantes
                if details.get("poster_path"):
                    media.poster_path = details["poster_path"]
                if details.get("director"):
                    media.director = details["director"]
                if details.get("synopsis") and not media.synopsis:
                    media.synopsis = details["synopsis"]
                if media.is_deleted:
                    media.is_deleted = False
                media.save()
                return media
            raise

        # 4. Association des genres : on crée le genre local s'il n'existe pas encore.
        # Les genres TMDB sont en français grâce au paramètre language=fr-FR.
        # get_or_create évite la race condition TOCTOU (check-then-act).
        for name in details.get("genre_names", []):
            genre, created = Genre.get_or_create(
                name=name,
                defaults={"is_deleted": False}
            )
            if not created and genre.is_deleted:
                genre.is_deleted = False
                genre.save()
            MediaGenre.get_or_create(media=media, genre=genre)

        # 5. Import des saisons — uniquement pour les séries et animes.
        # La saison 0 ("Specials") est déjà filtrée dans _format_details().
        if media_type == "tv":
            for s in details.get("seasons", []):
                Season.create(
                    media=media,
                    season_number=s["season_number"],
                    title=s.get("title"),
                    episode_count=s.get("episode_count", 0),
                )

    return media


def _format_credits(data):
    """Formate les crédits TMDB (acteurs + réalisateurs).

    Limite le cast aux 20 premiers acteurs pour ne pas surcharger
    les réponses API avec des données rarement consultées.

    Returns:
        dict: {cast: [...], directors: [...]}.
    """
    cast = []
    for person in data.get("cast", [])[:20]:  # Top 20 acteurs
        cast.append({
            "name": person.get("name"),
            "character": person.get("character"),
            # Taille w185 (petite) suffisante pour les thumbnails d'acteurs
            "profile_path": _poster_url(person.get("profile_path"), "w185"),
        })
    directors = [
        c["name"] for c in data.get("crew", [])
        if c.get("job") == "Director"
    ]
    return {"cast": cast, "directors": directors}
