import datetime
import hashlib
import secrets
import string

import bcrypt

from peewee import AutoField, CharField, DateTimeField, IntegerField

from models.database import BaseModel


class User(BaseModel):
    """Modèle utilisateur central de l'application.

    Contient la majorité de la logique métier : authentification, gestion des
    amis, recommandations, statistiques et activité. Les relations vers d'autres
    modèles (Friendship, Recommendation) utilisent DeferredForeignKey pour éviter
    les imports circulaires au chargement des modules.
    """

    id = AutoField()
    username = CharField(50, unique=True, null=False)
    email = CharField(100, unique=True, null=False)
    password = CharField(255, null=False)
    # Code unique partageable pour ajouter des amis sans exposer l'email ou l'ID.
    # Format : XXXX-XXXX (alphanumérique majuscule), généré automatiquement au save().
    friend_code = CharField(9, unique=True, null=True)
    avatar = CharField(255, null=True)
    # Incrémenté à chaque changement de mot de passe pour invalider tous les JWT
    # existants sans liste noire — le payload JWT embarque la version au moment
    # de l'émission, et toute version obsolète est rejetée par @login_required.
    token_version = IntegerField(default=0)
    # Rôles supportés : "user" (défaut) et "admin".
    role = CharField(20, default="user")
    created_at = DateTimeField(default=datetime.datetime.now)

    # --- Propriétés et représentation ---

    @property
    def is_admin(self):
        """Vérifie si l'utilisateur est administrateur."""
        return self.role == "admin"

    def __str__(self):
        return self.username

    # --- Gestion du friend_code ---

    @staticmethod
    def generate_friend_code():
        """Génère un code ami unique au format XXXX-XXXX (alphanumérique majuscule).

        La boucle while garantit l'unicité en base — en pratique, la probabilité
        de collision est négligeable (36^8 combinaisons possibles).
        """
        alphabet = string.ascii_uppercase + string.digits  # 36 caractères, pas de tirets
        while True:
            raw = ''.join(secrets.choice(alphabet) for _ in range(8))
            code = f"{raw[:4]}-{raw[4:]}"  # format garanti XXXX-XXXX
            if User.get_or_none(
                (User.friend_code == code) & (User.is_deleted == False)
            ) is None:
                return code

    # --- Authentification et sécurité des mots de passe ---

    @staticmethod
    def hash_password(password):
        """Hash un mot de passe avec bcrypt (salt aléatoire inclus dans le hash)."""
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def _is_legacy_hash(hashed):
        """Détecte un ancien hash SHA-256 à l'absence du préfixe bcrypt '$2b$'.

        Utilisé pour la migration transparente des comptes créés avant l'adoption
        de bcrypt — ces hashes font 64 caractères hex sans préfixe.
        """
        return not hashed.startswith("$2b$")

    @staticmethod
    def check_password(password, hashed):
        """Vérifie un mot de passe contre un hash bcrypt ou un ancien hash SHA-256.

        La double vérification assure la compatibilité ascendante pendant
        la période de migration des comptes legacy.
        """
        if User._is_legacy_hash(hashed):
            return hashlib.sha256(password.encode("utf-8")).hexdigest() == hashed
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

    def save(self, *args, **kwargs):
        """Override save pour auto-générer le friend_code à la première sauvegarde."""
        if not self.friend_code:
            self.friend_code = User.generate_friend_code()
        return super().save(*args, **kwargs)

    @classmethod
    def register(cls, username, email, password):
        """Crée un utilisateur avec mot de passe hashé et code ami auto-généré.

        Utilise force_insert=True pour éviter que Peewee tente un UPDATE
        sur un objet sans PK persisté.
        """
        hashed = cls.hash_password(password)
        user = cls(username=username, email=email, password=hashed)
        user.save(force_insert=True)
        return user

    @classmethod
    def authenticate(cls, username, password):
        """Vérifie les credentials et retourne le User ou None.

        En cas de succès avec un hash legacy SHA-256, migre automatiquement
        le hash vers bcrypt pour sécuriser le compte sans action utilisateur.
        """
        user = cls.get_or_none(
            (cls.username == username) & (cls.is_deleted == False)
        )
        if user is None:
            return None
        if not cls.check_password(password, user.password):
            return None
        # Migration silencieuse : rehash SHA-256 → bcrypt lors de la connexion
        if cls._is_legacy_hash(user.password):
            user.password = cls.hash_password(password)
            user.save()
        return user

    # --- Tops et classements personnels ---

    def get_top_global(self):
        """Retourne la watchlist triée par global_rank (entrées classées uniquement)."""
        from models.watchlist import Watchlist

        return (
            Watchlist.select()
            .where(
                (Watchlist.user == self)
                & (Watchlist.global_rank.is_null(False))
                & (Watchlist.is_deleted == False)
            )
            .order_by(Watchlist.global_rank.asc())
        )

    def get_top_by_type(self, media_type):
        """Retourne le top filtré par type de média, trié par type_rank."""
        from models.watchlist import Watchlist
        from models.media import Media

        return (
            Watchlist.select()
            .join(Media)
            .where(
                (Watchlist.user == self)
                & (Watchlist.type_rank.is_null(False))
                & (Watchlist.is_deleted == False)
                & (Media.media_type == media_type)
                & (Media.is_deleted == False)
            )
            .order_by(Watchlist.type_rank.asc())
        )

    def get_recent_completed(self, limit=5):
        """Retourne les derniers médias terminés, triés par date de complétion décroissante."""
        from models.watchlist import Watchlist

        return (
            Watchlist.select()
            .where(
                (Watchlist.user == self)
                & (Watchlist.status == "completed")
                & (Watchlist.is_deleted == False)
            )
            .order_by(Watchlist.completed_at.desc())
            .limit(limit)
        )

    # --- Statistiques ---

    def get_stats(self):
        """Calcule les statistiques complètes de l'utilisateur.

        Retourne un dict avec : totaux par type (films/séries/animes), nombre
        d'épisodes vus, notes moyennes globales et par type, note moyenne par
        genre, distribution des statuts.

        Utilise un batch-load des genres pour éviter les requêtes N+1 :
        on collecte tous les media_ids d'abord, puis on charge les genres
        en une seule requête avec IN().
        """
        from models.watchlist import Watchlist
        from models.media import Media

        # Chargement de toutes les entrées watchlist avec le média en une requête
        entries = list(
            Watchlist.select(Watchlist, Media)
            .join(Media)
            .where(
                (Watchlist.user == self)
                & (Watchlist.is_deleted == False)
                & (Media.is_deleted == False)
            )
        )

        stats = {
            "total_movies": 0,
            "total_series": 0,
            "total_animes": 0,
            "total_episodes": 0,
            "avg_rating": None,
            "avg_rating_movie": None,
            "avg_rating_series": None,
            "avg_rating_anime": None,
            "avg_by_genre": {},
            "status_distribution": {},
        }

        ratings_all = []
        ratings_by_type = {"movie": [], "series": [], "anime": []}

        # Construit le dict une seule fois avant la boucle pour éviter de le recréer à chaque itération
        status_labels = dict(Watchlist.STATUS_CHOICES)

        for entry in entries:
            media = entry.media
            label = status_labels.get(entry.status, entry.status)
            stats["status_distribution"][label] = (
                stats["status_distribution"].get(label, 0) + 1
            )

            if media.media_type == "movie":
                stats["total_movies"] += 1
            elif media.media_type == "series":
                stats["total_series"] += 1
            elif media.media_type == "anime":
                stats["total_animes"] += 1

            # progress représente le nombre d'épisodes vus pour cet entrée
            stats["total_episodes"] += entry.progress or 0

            if entry.rating is not None:
                ratings_all.append(entry.rating)
                ratings_by_type[media.media_type].append(entry.rating)

        if ratings_all:
            stats["avg_rating"] = round(sum(ratings_all) / len(ratings_all), 1)
        for mtype in ("movie", "series", "anime"):
            vals = ratings_by_type[mtype]
            if vals:
                stats[f"avg_rating_{mtype}"] = round(sum(vals) / len(vals), 1)

        # Batch-load des genres pour éviter les requêtes N+1
        from models.media_genre import MediaGenre
        from models.genre import Genre

        media_ids = [entry.media_id for entry in entries]
        # Dictionnaire media_id → liste de noms de genres
        genre_map = {}
        if media_ids:
            genre_query = (
                Genre.select(Genre.name, MediaGenre.media_id)
                .join(MediaGenre)
                .where(
                    (MediaGenre.media_id.in_(media_ids))
                    & (MediaGenre.is_deleted == False)
                    & (Genre.is_deleted == False)
                )
            )
            for g in genre_query:
                genre_map.setdefault(g.mediagenre.media_id, []).append(g.name)

        # Calcul de la note moyenne par genre en croisant watchlist et genre_map
        genre_ratings = {}
        for entry in entries:
            if entry.rating is not None:
                for gname in genre_map.get(entry.media_id, []):
                    genre_ratings.setdefault(gname, []).append(entry.rating)
        for gname, vals in genre_ratings.items():
            stats["avg_by_genre"][gname] = round(sum(vals) / len(vals), 1)

        return stats

    # --- Gestion des amis ---

    def add_friend(self, friend_code):
        """Ajoute un ami via son code. Crée ou restaure la relation bidirectionnelle.

        Les amitiés sont bidirectionnelles : chaque relation crée deux enregistrements
        (self→friend et friend→self) pour simplifier les requêtes de liste sans
        avoir à chercher dans les deux colonnes à chaque fois.

        En cas de relation soft-deleted préexistante, restaure les deux côtés
        plutôt que de créer de nouveaux enregistrements (évite la violation UNIQUE).
        """
        from models.friendship import Friendship

        if friend_code == self.friend_code:
            raise ValueError("Vous ne pouvez pas vous ajouter vous-même.")
        friend = User.get_or_none(
            (User.friend_code == friend_code) & (User.is_deleted == False)
        )
        if friend is None:
            raise ValueError("Code ami invalide.")
        existing = Friendship.get_or_none(
            (Friendship.user == self) & (Friendship.friend == friend)
        )
        if existing and not existing.is_deleted:
            raise ValueError("Cet utilisateur est déjà votre ami.")
        database = self._meta.database
        with database.atomic():
            if existing and existing.is_deleted:
                # Restaurer les amitiés soft-deleted (les deux côtés)
                existing.is_deleted = False
                existing.save()
                reverse = Friendship.get_or_none(
                    (Friendship.user == friend) & (Friendship.friend == self)
                )
                if reverse:
                    reverse.is_deleted = False
                    reverse.save()
                else:
                    Friendship.create(user=friend, friend=self)
            else:
                Friendship.create(user=self, friend=friend)
                Friendship.create(user=friend, friend=self)
        return friend

    def remove_friend(self, friend):
        """Soft-delete la relation d'amitié dans les deux sens.

        Deux UPDATE en une transaction pour garantir que les deux enregistrements
        (self→friend et friend→self) sont supprimés atomiquement.
        """
        from models.friendship import Friendship

        database = self._meta.database
        with database.atomic():
            Friendship.update(is_deleted=True).where(
                (Friendship.user == self) & (Friendship.friend == friend)
                & (Friendship.is_deleted == False)
            ).execute()
            Friendship.update(is_deleted=True).where(
                (Friendship.user == friend) & (Friendship.friend == self)
                & (Friendship.is_deleted == False)
            ).execute()

    def get_friends(self):
        """Retourne la liste des amis actifs de l'utilisateur.

        Exploite la nature bidirectionnelle des amitiés : on cherche uniquement
        les Friendship.user == self, ce qui suffit grâce à la double insertion.
        """
        from models.friendship import Friendship

        return (
            User.select()
            .join(Friendship, on=(Friendship.friend == User.id))
            .where(
                (Friendship.user == self)
                & (Friendship.is_deleted == False)
                & (User.is_deleted == False)
            )
        )

    # --- Recommandations ---

    def recommend_to(self, friend, media, message=None):
        """Envoie une recommandation à un ami (ou restaure une recommandation soft-deleted).

        Vérifie d'abord que la relation d'amitié est active — on ne peut pas
        recommander à un inconnu. Si une recommandation soft-deleted existe déjà
        pour ce triplet (from, to, media), elle est restaurée plutôt que recréée.
        """
        from models.friendship import Friendship
        from models.recommendation import Recommendation

        is_friend = Friendship.get_or_none(
            (Friendship.user == self) & (Friendship.friend == friend)
            & (Friendship.is_deleted == False)
        )
        if not is_friend:
            raise ValueError("Vous ne pouvez recommander qu'à vos amis.")
        existing = Recommendation.get_or_none(
            (Recommendation.from_user == self)
            & (Recommendation.to_user == friend)
            & (Recommendation.media == media)
        )
        if existing and not existing.is_deleted:
            raise ValueError("Vous avez déjà recommandé ce média à cet ami.")
        if existing and existing.is_deleted:
            # Restauration avec mise à jour du message et de la date
            existing.is_deleted = False
            existing.message = message
            existing.created_at = datetime.datetime.utcnow()
            existing.save()
            return existing
        return Recommendation.create(
            from_user=self, to_user=friend, media=media, message=message
        )

    def get_received_recommendations(self):
        """Retourne les recommandations reçues avec relations pré-chargées (évite N+1).

        Utilise des alias et des jointures multiples pour charger en une requête
        l'expéditeur (FromUser) et le média — évitant les requêtes lazy supplémentaires
        lors de la sérialisation.
        """
        from models.recommendation import Recommendation
        from models.media import Media

        FromUser = User.alias()
        return (
            Recommendation.select(Recommendation, FromUser, Media)
            .join(FromUser, on=(Recommendation.from_user == FromUser.id))
            .switch(Recommendation)
            .join(Media, on=(Recommendation.media == Media.id))
            .where(
                (Recommendation.to_user == self)
                & (Recommendation.is_deleted == False)
            )
            .order_by(Recommendation.created_at.desc())
        )

    # --- Activité ---

    def get_activity(self, page=1, per_page=20):
        """Retourne l'historique d'activité paginé de l'utilisateur.

        Utilise un LEFT OUTER JOIN sur Media pour inclure les logs dont le
        média a été soft-deleted (on_delete=SET NULL ne s'applique qu'au hard delete).
        """
        from peewee import JOIN
        from models.activity_log import ActivityLog
        from models.media import Media

        query = (
            ActivityLog.select(ActivityLog, User, Media)
            .join(User, on=(ActivityLog.user == User.id))
            .switch(ActivityLog)
            .join(Media, JOIN.LEFT_OUTER, on=(ActivityLog.media == Media.id))
            .where(
                (ActivityLog.user == self)
                & (ActivityLog.is_deleted == False)
            )
            .order_by(ActivityLog.created_at.desc())
        )
        total = query.count()
        results = list(query.paginate(page, per_page))
        return results, total

    def get_friends_activity(self, page=1, per_page=20):
        """Retourne l'activité récente de tous les amis, paginée.

        Utilise une sous-requête pour récupérer les IDs des amis actifs,
        puis filtre les logs d'activité avec un IN(). Plus efficace qu'une
        jointure directe sur la table friendships dans ce contexte.
        """
        from peewee import JOIN
        from models.activity_log import ActivityLog
        from models.friendship import Friendship
        from models.media import Media

        # Sous-requête : IDs des amis actifs de l'utilisateur courant
        friend_ids = (
            Friendship.select(Friendship.friend)
            .where(
                (Friendship.user == self)
                & (Friendship.is_deleted == False)
            )
        )
        query = (
            ActivityLog.select(ActivityLog, User, Media)
            .join(User, on=(ActivityLog.user == User.id))
            .switch(ActivityLog)
            .join(Media, JOIN.LEFT_OUTER, on=(ActivityLog.media == Media.id))
            .where(
                ActivityLog.user.in_(friend_ids)
                & (ActivityLog.is_deleted == False)
            )
            .order_by(ActivityLog.created_at.desc())
        )
        total = query.count()
        results = list(query.paginate(page, per_page))
        return results, total

    # --- Suppression ---

    def soft_delete_cascade(self):
        """Soft-delete l'utilisateur et toutes ses données liées en une transaction.

        Supprime logiquement : watchlist, amitiés (dans les deux sens via OR),
        recommandations (envoyées et reçues) et logs d'activité.
        Utilise atomic() pour garantir l'intégrité — si une opération échoue,
        toutes les modifications sont annulées.
        """
        from models.watchlist import Watchlist
        from models.friendship import Friendship
        from models.recommendation import Recommendation
        from models.activity_log import ActivityLog

        database = self._meta.database
        with database.atomic():
            self.is_deleted = True
            self.save()
            Watchlist.update(is_deleted=True).where(
                Watchlist.user == self
            ).execute()
            # OR pour couvrir les deux côtés de la relation bidirectionnelle
            Friendship.update(is_deleted=True).where(
                (Friendship.user == self) | (Friendship.friend == self)
            ).execute()
            # OR pour couvrir les recommandations envoyées et reçues
            Recommendation.update(is_deleted=True).where(
                (Recommendation.from_user == self) | (Recommendation.to_user == self)
            ).execute()
            ActivityLog.update(is_deleted=True).where(
                ActivityLog.user == self
            ).execute()

    class Meta:
        table_name = "users"
