from peewee import AutoField, CharField, ForeignKeyField, IntegerField

from models.database import BaseModel
from models.media import Media


class Season(BaseModel):
    """Représente une saison d'une série ou d'un anime.

    Les saisons sont importées automatiquement depuis TMDB lors de la création
    d'un média via get_or_create_from_tmdb(). Elles permettent un suivi de
    progression granulaire (épisode par épisode, saison par saison) via
    WatchlistSeason.

    La contrainte UNIQUE (media, season_number) empêche les doublons de numéros
    de saison pour un même média.
    """

    id = AutoField()
    media = ForeignKeyField(Media, backref="seasons", on_delete="CASCADE")
    # Numéro de saison (1, 2, 3...) — TMDB peut inclure une saison 0 pour
    # les épisodes spéciaux ou les bonus.
    season_number = IntegerField(null=False)
    # Titre optionnel de la saison (ex: "Saison des Enfers" pour certains animes).
    title = CharField(200, null=True)
    episode_count = IntegerField(default=0)

    def __str__(self):
        label = f"Saison {self.season_number}"
        if self.title:
            label += f" - {self.title}"
        return label

    class Meta:
        table_name = "seasons"
        # Garantit qu'un numéro de saison est unique par média.
        indexes = ((("media", "season_number"), True),)
