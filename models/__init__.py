import re

from peewee import OperationalError

from models.database import db, BaseModel
from models.genre import Genre
from models.media import Media
from models.media_genre import MediaGenre
from models.watchlist import Watchlist
from models.season import Season
from models.watchlist_season import WatchlistSeason
from models.friendship import Friendship
from models.recommendation import Recommendation
from models.activity_log import ActivityLog
# User importé en dernier : il utilise DeferredForeignKey vers lui-même
# (via Friendship et Recommendation) — Peewee résout ces références différées
# uniquement si la classe User est déjà définie au moment de l'accès.
from models.user import User

# Liste ordonnée pour la création des tables et les migrations.
ALL_MODELS = [
    User, Media, Genre, MediaGenre, Watchlist,
    Season, WatchlistSeason,
    Friendship, Recommendation, ActivityLog,
]


def create_tables():
    """Crée les tables manquantes et applique les migrations de schéma.

    Utilise une approche idempotente : chaque ALTER TABLE est entouré d'un
    try/except OperationalError pour ignorer les colonnes déjà existantes.
    Cela permet de lancer create_tables() à chaque démarrage sans risque.

    Les index de performance sont également créés ici avec IF NOT EXISTS
    pour la même raison.
    """
    db.create_tables(ALL_MODELS, safe=True)

    # --- Migrations : ajout de is_deleted à toutes les tables existantes ---
    # Le nom de chaque table est validé par regex avant d'être injecté dans
    # le SQL pour prévenir toute injection SQL via les métadonnées Peewee.
    _SAFE_TABLES = {m._meta.table_name for m in ALL_MODELS}
    for table in _SAFE_TABLES:
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table):
            continue
        try:
            db.execute_sql(
                "ALTER TABLE `" + table + "` ADD COLUMN `is_deleted` "
                "BOOL NOT NULL DEFAULT 0"
            )
        except OperationalError:
            # Colonne déjà présente — migration déjà appliquée, on ignore.
            pass

    # --- Migration : champs TMDB sur la table medias ---
    # Ajoutés après la conception initiale pour supporter l'intégration TMDB.
    try:
        db.execute_sql("ALTER TABLE `medias` ADD COLUMN `tmdb_id` INT NULL UNIQUE")
    except OperationalError:
        pass
    try:
        db.execute_sql("ALTER TABLE `medias` ADD COLUMN `poster_path` VARCHAR(500) NULL")
    except OperationalError:
        pass

    # --- Migration : rating IntegerField -> DecimalField(3,1) ---
    # Passage aux notes décimales (ex: 7.5) pour une granularité au demi-point.
    try:
        db.execute_sql("ALTER TABLE `watchlist` MODIFY COLUMN `rating` DECIMAL(3,1) NULL")
    except OperationalError:
        pass

    # --- Migrations : colonnes supplémentaires ajoutées progressivement ---
    try:
        db.execute_sql("ALTER TABLE `medias` ADD COLUMN `director` VARCHAR(500) NULL")
    except OperationalError:
        pass
    try:
        db.execute_sql("ALTER TABLE `users` ADD COLUMN `avatar` VARCHAR(255) NULL")
    except OperationalError:
        pass

    # token_version permet d'invalider tous les JWT d'un utilisateur en une
    # seule opération (ex: changement de mot de passe, suppression de compte).
    try:
        db.execute_sql("ALTER TABLE `users` ADD COLUMN `token_version` INT NOT NULL DEFAULT 0")
    except OperationalError:
        pass

    # Colonne role pour la gestion des droits admin sans table séparée.
    try:
        db.execute_sql("ALTER TABLE `users` ADD COLUMN `role` VARCHAR(20) NOT NULL DEFAULT 'user'")
    except OperationalError:
        pass

    # --- Migration : created_at sur la table genres ---
    # Ajouté pour uniformiser avec les autres modèles qui ont tous un created_at.
    try:
        db.execute_sql("ALTER TABLE `genres` ADD COLUMN `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP")
    except OperationalError:
        pass

    # --- Index de performance ---
    # Ces index accélèrent les requêtes les plus fréquentes identifiées lors
    # des tests de charge (filtres sur user+deleted, tri par date, jointures).
    _INDEXES = [
        "CREATE INDEX idx_watchlist_user_deleted ON `watchlist` (`user_id`, `is_deleted`)",
        "CREATE INDEX idx_watchlist_media ON `watchlist` (`media_id`)",
        "CREATE INDEX idx_watchlist_status ON `watchlist` (`status`)",
        "CREATE INDEX idx_activity_user_created ON `activity_logs` (`user_id`, `created_at`)",
        "CREATE INDEX idx_activity_deleted ON `activity_logs` (`is_deleted`)",
        "CREATE INDEX idx_friendship_user_deleted ON `friendships` (`user_id`, `is_deleted`)",
        "CREATE INDEX idx_friendship_friend_deleted ON `friendships` (friend_id, is_deleted)",
        "CREATE INDEX idx_media_genre_media ON `media_genres` (`media_id`, `is_deleted`)",
        "CREATE INDEX idx_media_title ON `medias` (`title`)",
        "CREATE INDEX idx_media_type ON `medias` (`media_type`)",
        "CREATE INDEX idx_season_media ON `seasons` (`media_id`, `is_deleted`)",
        "CREATE INDEX idx_ws_entry ON `watchlist_seasons` (`watchlist_entry_id`, `is_deleted`)",
    ]
    for sql in _INDEXES:
        try:
            db.execute_sql(sql)
        except OperationalError:
            pass
