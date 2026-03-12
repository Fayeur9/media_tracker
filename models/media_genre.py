from peewee import AutoField, ForeignKeyField

from models.database import BaseModel
from models.media import Media
from models.genre import Genre


class MediaGenre(BaseModel):
    """Table de jonction Many-to-Many entre Media et Genre.

    Peewee ne gère pas nativement les relations M2M avec soft-delete, donc
    cette table intermédiaire explicite permet de :
    - Soft-delete les associations sans perdre l'historique
    - Restaurer un lien supprimé plutôt que d'en créer un doublon (voir set_genres)
    - Filtrer côté requête avec is_deleted=False sur cette table ET sur Genre

    La contrainte UNIQUE (media, genre) est déclarée dans Meta.indexes et garantit
    qu'une même paire ne peut exister qu'une seule fois en base.
    """

    id = AutoField()
    # on_delete="CASCADE" au niveau SQL — mais le soft-delete applicatif prend
    # le dessus : on ne devrait jamais hard-delete un Media ou un Genre.
    media = ForeignKeyField(Media, backref="media_genres", on_delete="CASCADE")
    genre = ForeignKeyField(Genre, backref="genre_medias", on_delete="CASCADE")

    class Meta:
        table_name = "media_genres"
        # Empêche les doublons (media, genre) même après une soft-delete/restauration.
        indexes = ((("media", "genre"), True),)
