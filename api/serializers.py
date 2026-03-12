# Les serializers convertissent les objets Peewee en dictionnaires JSON-sérialisables.
# Toutes les fonctions `batch_load_*` suivent le même principe anti N+1 :
#   1. Collecter tous les IDs en amont (dans la route)
#   2. Charger les données associées en une seule requête SQL
#   3. Passer les maps résultantes aux serializers via les paramètres `_*_map`
# Sans ce pattern, lister 50 médias génèrerait 50+ requêtes SQL supplémentaires.
from peewee import JOIN, fn

from models import ActivityLog, Media, Watchlist
from models.genre import Genre
from models.media_genre import MediaGenre


def batch_load_genres(media_ids):
    """Charge les genres pour une liste de médias en une seule requête SQL.

    Retourne un dictionnaire {media_id: [{"id": ..., "name": ...}, ...]}
    prêt à être passé aux serializers via le paramètre `_genres_map`.

    Args:
        media_ids: liste d'identifiants Media.

    Returns:
        dict: mapping media_id → liste de genres sérialisés.
    """
    if not media_ids:
        return {}
    # La jointure sur MediaGenre (table d'association M2M) permet de récupérer
    # le media_id directement sans sous-requête supplémentaire.
    query = (
        Genre.select(Genre, MediaGenre.media_id)
        .join(MediaGenre)
        .where(
            (MediaGenre.media_id.in_(media_ids))
            & (MediaGenre.is_deleted == False)
            & (Genre.is_deleted == False)
        )
    )
    result = {}
    for genre in query:
        mid = genre.mediagenre.media_id
        result.setdefault(mid, []).append({"id": genre.id, "name": genre.name})
    return result


def batch_load_avg_ratings(media_ids):
    """Charge les notes moyennes pour une liste de médias en une seule requête SQL.

    Utilisé sur les pages de catalogue et de recherche pour afficher la note
    communautaire sans requête individuelle par média.

    Returns:
        dict: mapping media_id → note moyenne arrondie à 1 décimale (ou absent si aucune note).
    """
    if not media_ids:
        return {}
    query = (
        Watchlist.select(Watchlist.media_id, fn.AVG(Watchlist.rating).alias("avg"))
        .where(
            (Watchlist.media_id.in_(media_ids))
            & (Watchlist.rating.is_null(False))
            & (Watchlist.is_deleted == False)
        )
        .group_by(Watchlist.media_id)
    )
    return {row.media_id: round(float(row.avg), 1) for row in query}


def batch_load_seasons(media_ids):
    """Charge les saisons pour une liste de médias en une seule requête SQL.

    Les saisons sont triées par numéro croissant pour un affichage cohérent.

    Returns:
        dict: mapping media_id → liste d'objets Season (modèles Peewee, pas encore sérialisés).
    """
    from models.season import Season
    if not media_ids:
        return {}
    query = (
        Season.select()
        .where((Season.media_id.in_(media_ids)) & (Season.is_deleted == False))
        .order_by(Season.season_number.asc())
    )
    result = {}
    for s in query:
        result.setdefault(s.media_id, []).append(s)
    return result


def batch_load_watchlist_seasons(entry_ids):
    """Charge la progression par saison pour une liste d'entrées watchlist.

    Retourne un dictionnaire indexé par le tuple (watchlist_entry_id, season_id)
    pour un accès O(1) dans le serializer d'entrée watchlist.

    Returns:
        dict: mapping (entry_id, season_id) → nombre d'épisodes vus.
    """
    from models.watchlist_season import WatchlistSeason
    if not entry_ids:
        return {}
    query = (
        WatchlistSeason.select()
        .where(
            (WatchlistSeason.watchlist_entry_id.in_(entry_ids))
            & (WatchlistSeason.is_deleted == False)
        )
    )
    result = {}
    for ws in query:
        result[(ws.watchlist_entry_id, ws.season_id)] = ws.progress
    return result


def serialize_user(user):
    """Sérialise un utilisateur pour l'API publique (sans mot de passe ni is_deleted).

    L'URL de l'avatar est construite dynamiquement ici plutôt que stockée en base
    pour rester indépendant du domaine de déploiement.
    """
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "friend_code": user.friend_code,
        # L'avatar est None si l'utilisateur n'en a pas défini
        "avatar": f"/api/v1/profile/avatar/{user.avatar}" if user.avatar else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def serialize_user_admin(user):
    """Sérialise un utilisateur pour la vue d'administration.

    Étend serialize_user avec `is_deleted` pour permettre à l'admin
    de voir et restaurer les comptes soft-deleted.
    """
    data = serialize_user(user)
    data["is_deleted"] = user.is_deleted
    return data


def serialize_media(media, include_genres=False, include_avg_rating=False,
                    _genres_map=None, _ratings_map=None):
    """Sérialise un objet Media.

    Les paramètres `_genres_map` et `_ratings_map` permettent d'injecter des
    données pré-chargées en batch pour éviter le problème N+1. Si ces maps
    ne sont pas fournies, le serializer effectue des requêtes individuelles
    (acceptable pour les vues détail, coûteux pour les listes).

    Args:
        media: instance Media Peewee.
        include_genres: inclure la liste des genres.
        include_avg_rating: inclure la note moyenne communautaire.
        _genres_map: dict {media_id: [genres]} pré-chargé (optionnel).
        _ratings_map: dict {media_id: float} pré-chargé (optionnel).

    Returns:
        dict: représentation JSON du média.
    """
    data = {
        "id": media.id,
        "title": media.title,
        "media_type": media.media_type,
        # Libellé lisible du type (Film, Série, Anime) depuis les choix du modèle
        "type_label": dict(Media.TYPE_CHOICES).get(media.media_type, media.media_type),
        "year": media.year,
        "episodes": media.episodes,
        "synopsis": media.synopsis,
        "tmdb_id": media.tmdb_id,
        "poster_path": media.poster_path,
        "director": media.director,
        "created_at": media.created_at.isoformat() if media.created_at else None,
    }
    if include_genres:
        # Préférer la map pré-chargée ; fallback sur une requête individuelle
        if _genres_map is not None:
            data["genres"] = _genres_map.get(media.id, [])
        else:
            data["genres"] = [serialize_genre(g) for g in media.get_genres()]
    if include_avg_rating:
        if _ratings_map is not None:
            data["average_rating"] = _ratings_map.get(media.id)
        else:
            data["average_rating"] = media.get_average_rating()
    return data


def serialize_genre(genre):
    """Sérialise un Genre (id + nom)."""
    return {"id": genre.id, "name": genre.name}


def serialize_season(season):
    """Sérialise une saison (métadonnées uniquement, sans la progression)."""
    return {
        "id": season.id,
        "media_id": season.media_id,
        "season_number": season.season_number,
        "title": season.title,
        "episode_count": season.episode_count,
    }


def serialize_watchlist_entry(entry, include_media=True, include_seasons=False,
                             _genres_map=None, _seasons_map=None, _ws_map=None):
    """Sérialise une entrée de watchlist avec sa progression.

    La progression par saison (_ws_map) est indexée par (entry_id, season_id)
    pour un accès en O(1). Sans map pré-chargée, on retombe sur une requête
    par saison — acceptable uniquement pour les vues à entrée unique.

    Args:
        entry: instance Watchlist Peewee.
        include_media: inclure les métadonnées du média.
        include_seasons: inclure la progression par saison.
        _genres_map: map pré-chargée {media_id: [genres]}.
        _seasons_map: map pré-chargée {media_id: [Season]}.
        _ws_map: map pré-chargée {(entry_id, season_id): progress}.

    Returns:
        dict: représentation JSON de l'entrée watchlist.
    """
    data = {
        "id": entry.id,
        "status": entry.status,
        # Libellé localisé du statut (ex : "En cours", "Terminé")
        "status_label": dict(Watchlist.STATUS_CHOICES).get(entry.status, entry.status),
        "rating": round(float(entry.rating), 1) if entry.rating is not None else None,
        "progress": entry.progress,
        "global_rank": entry.global_rank,
        "type_rank": entry.type_rank,
        "started_at": str(entry.started_at) if entry.started_at else None,
        "completed_at": str(entry.completed_at) if entry.completed_at else None,
    }
    if include_media:
        data["media"] = serialize_media(entry.media, include_genres=True, _genres_map=_genres_map)
    if include_seasons:
        if _seasons_map is not None:
            seasons = _seasons_map.get(entry.media_id, [])
        else:
            seasons = list(entry.media.get_seasons())
        if seasons:
            season_data = []
            for season in seasons:
                if _ws_map is not None:
                    progress = _ws_map.get((entry.id, season.id), 0)
                else:
                    # Fallback : requête individuelle si pas de map pré-chargée
                    from models.watchlist_season import WatchlistSeason
                    ws = WatchlistSeason.get_or_none(
                        (WatchlistSeason.watchlist_entry == entry)
                        & (WatchlistSeason.season == season)
                        & (WatchlistSeason.is_deleted == False)
                    )
                    progress = ws.progress if ws else 0
                season_data.append({
                    "season": serialize_season(season),
                    "progress": progress,
                })
            data["seasons"] = season_data
    return data


def serialize_recommendation(rec, _genres_map=None, _users_map=None):
    """Sérialise une recommandation avec l'expéditeur, le destinataire et le média.

    Accepte des maps pré-chargées pour éviter les N+1 queries :
        _genres_map : dict {media_id: [genres]} propagé à serialize_media
        _users_map  : dict {user_id: User} pour éviter le lazy load sur from_user/to_user
    """
    # Utilise le map pré-chargé si disponible, sinon lazy load (fallback)
    from_user = (_users_map or {}).get(rec.from_user_id, rec.from_user)
    to_user = (_users_map or {}).get(rec.to_user_id, rec.to_user)
    return {
        "id": rec.id,
        "from_user": serialize_user(from_user) if from_user else None,
        "to_user": serialize_user(to_user) if to_user else None,
        "media": serialize_media(rec.media, include_genres=True, _genres_map=_genres_map),
        "message": rec.message,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
    }


def serialize_activity(entry, _users_map=None, _genres_map=None):
    """Sérialise une entrée du journal d'activité.

    N'inclut que les champs nécessaires à l'affichage dans le fil d'activité
    (pas de données sensibles de l'utilisateur).

    Accepte des maps pré-chargées pour éviter les N+1 queries :
        _users_map  : dict {user_id: User} pour éviter le lazy load sur entry.user
        _genres_map : dict {media_id: [genres]} propagé à serialize_media
    """
    # Utilise le map pré-chargé si disponible, sinon lazy load (fallback)
    user = (_users_map or {}).get(entry.user_id, entry.user)
    return {
        "id": entry.id,
        # Miniature de l'utilisateur pour le fil d'activité social
        "user": {"id": user.id, "username": user.username, "avatar": f"/api/v1/profile/avatar/{user.avatar}" if user.avatar else None},
        "event_type": entry.event_type,
        # Libellé lisible de l'événement (ex : "a ajouté", "a terminé")
        "event_label": dict(ActivityLog.EVENT_TYPES).get(entry.event_type, entry.event_type),
        "media": serialize_media(entry.media, _genres_map=_genres_map) if entry.media else None,
        "details": entry.details,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }
