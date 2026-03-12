import datetime

from peewee import AutoField, CharField, DateTimeField

from models.database import BaseModel


class Genre(BaseModel):
    """Représente un genre cinématographique ou thématique (Action, Drame, etc.).

    Les genres sont gérés par les administrateurs uniquement et partagés entre
    tous les médias via la table de jonction MediaGenre. La contrainte unique
    sur name empêche les doublons — la comparaison est insensible à la casse
    sur MySQL avec le collation par défaut (utf8mb4_general_ci).
    """

    id = AutoField()
    name = CharField(50, unique=True, null=False)
    created_at = DateTimeField(default=datetime.datetime.now)

    def __str__(self):
        return self.name

    class Meta:
        table_name = "genres"
