import datetime

from peewee import (
    AutoField, CharField, DateTimeField,
    IntegerField, TextField, fn,
)

from models.database import BaseModel


class Media(BaseModel):
    """Représente un média (film, série ou anime) dans le catalogue local.

    La table medias est un cache local des données TMDB : les médias ne sont
    pas créés manuellement par les utilisateurs mais automatiquement via
    get_or_create_from_tmdb() lors de l'ajout à une watchlist ou d'une
    recommandation. Le champ tmdb_id garantit l'unicité et permet la
    resynchronisation avec l'API externe.
    """

    # Valeurs autorisées pour media_type — utilisées dans les validations API
    # et les labels affichés côté frontend.
    TYPE_CHOICES = [("movie", "Film"), ("series", "Série"), ("anime", "Anime")]

    id = AutoField()
    title = CharField(200, null=False)
    media_type = CharField(
        choices=TYPE_CHOICES,
        null=False,
    )
    year = IntegerField(null=True)
    # Pour les films : nombre total d'épisodes = 1 par convention.
    # Pour les séries/animes : total d'épisodes sur l'ensemble des saisons.
    episodes = IntegerField(default=1)
    synopsis = TextField(null=True)
    # Identifiant TMDB unique — NULL si le média a été créé manuellement (hors TMDB).
    tmdb_id = IntegerField(null=True, unique=True)
    # Chemin relatif vers l'affiche TMDB (ex: "/abc123.jpg"), à préfixer avec l'URL de base TMDB.
    poster_path = CharField(500, null=True)
    director = CharField(500, null=True)
    created_at = DateTimeField(default=datetime.datetime.now)

    def __str__(self):
        type_label = dict(self.TYPE_CHOICES).get(self.media_type, self.media_type)
        year_str = str(self.year) if self.year else "N/A"
        return f"{self.title} ({type_label}, {year_str})"

    @classmethod
    def search(cls, title=None, media_type=None, genre=None, year=None):
        """Recherche multi-critères dans le catalogue.

        La recherche par titre utilise LIKE %...% (contains) — insensible à la
        casse sur MySQL avec le collation par défaut. Les imports sont différés
        pour éviter les imports circulaires avec MediaGenre et Genre.
        """
        from models.media_genre import MediaGenre
        from models.genre import Genre

        query = cls.active()
        if title:
            query = query.where(cls.title.contains(title))
        if media_type:
            query = query.where(cls.media_type == media_type)
        if year:
            query = query.where(cls.year == year)
        # Le filtre par genre nécessite une double jointure (Media → MediaGenre → Genre)
        # et filtre les liens soft-deleted des deux côtés.
        if genre:
            query = (
                query.join(MediaGenre)
                .where(MediaGenre.is_deleted == False)
                .join(Genre)
                .where((Genre.name == genre) & (Genre.is_deleted == False))
            )
        return query

    def get_genres(self):
        """Retourne les genres actifs associés à ce média.

        Filtre les deux côtés de la relation (MediaGenre et Genre) pour
        ne pas exposer des genres soft-deleted.
        """
        from models.media_genre import MediaGenre
        from models.genre import Genre

        return (
            Genre.select()
            .join(MediaGenre)
            .where(
                (MediaGenre.media == self)
                & (MediaGenre.is_deleted == False)
                & (Genre.is_deleted == False)
            )
        )

    def set_genres(self, genre_list):
        """Remplace la liste des genres avec une stratégie soft-delete + restauration.

        Plutôt que supprimer et recréer, on soft-delete tous les liens existants
        puis on restaure ceux qui sont toujours valides. Cela évite de violer la
        contrainte UNIQUE (media, genre) lors d'une mise à jour.
        """
        from models.media_genre import MediaGenre

        # Soft-delete tous les liens actifs pour repartir d'une ardoise vierge
        MediaGenre.update(is_deleted=True).where(
            (MediaGenre.media == self) & (MediaGenre.is_deleted == False)
        ).execute()
        # Restaurer les liens existants (soft-deleted) ou créer de nouveaux liens
        for genre in genre_list:
            existing = MediaGenre.get_or_none(
                (MediaGenre.media == self) & (MediaGenre.genre == genre)
            )
            if existing:
                existing.is_deleted = False
                existing.save()
            else:
                MediaGenre.create(media=self, genre=genre)

    def get_seasons(self):
        """Retourne les saisons actives ordonnées par numéro de saison."""
        from models.season import Season

        return (
            Season.select()
            .where((Season.media == self) & (Season.is_deleted == False))
            .order_by(Season.season_number.asc())
        )

    def has_seasons(self):
        """Indique si des saisons sont définies pour ce média.

        Utilisé pour déterminer si le suivi de progression se fait par saison
        ou directement par nombre d'épisodes global.
        """
        from models.season import Season

        return (
            Season.select()
            .where((Season.media == self) & (Season.is_deleted == False))
            .count()
            > 0
        )

    def get_average_rating(self):
        """Calcule la note moyenne de ce média parmi tous ses watchers.

        Exclut les entrées sans note (rating NULL) et les entrées soft-deleted.
        Retourne None si aucune note n'existe encore.
        """
        from models.watchlist import Watchlist

        result = (
            Watchlist.select(fn.AVG(Watchlist.rating))
            .where(
                (Watchlist.media == self)
                & (Watchlist.rating.is_null(False))
                & (Watchlist.is_deleted == False)
            )
            .scalar()
        )
        return round(result, 1) if result else None

    def soft_delete_cascade(self):
        """Soft-delete le média et toutes ses dépendances en une seule transaction.

        Supprime logiquement : les liaisons genres (MediaGenre), les saisons
        (Season) et toutes les entrées watchlist associées. Utilise atomic()
        pour garantir la cohérence — soit tout est supprimé, soit rien.
        """
        from models.media_genre import MediaGenre
        from models.season import Season
        from models.watchlist import Watchlist

        database = self._meta.database
        with database.atomic():
            self.is_deleted = True
            self.save()
            MediaGenre.update(is_deleted=True).where(
                MediaGenre.media == self
            ).execute()
            Season.update(is_deleted=True).where(
                Season.media == self
            ).execute()
            Watchlist.update(is_deleted=True).where(
                Watchlist.media == self
            ).execute()

    class Meta:
        table_name = "medias"
        # Contrainte d'unicité composite : un même titre+type+année ne peut
        # apparaître qu'une seule fois — protège contre les doublons TMDB.
        indexes = ((("title", "media_type", "year"), True),)
