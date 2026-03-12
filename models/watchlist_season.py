from peewee import AutoField, ForeignKeyField, IntegerField

from models.database import BaseModel
from models.season import Season
from models.watchlist import Watchlist


class WatchlistSeason(BaseModel):
    """Suivi de la progression d'un utilisateur pour une saison spécifique.

    Permet un suivi granulaire épisode par épisode, saison par saison, en
    complément de la progression globale stockée dans Watchlist.progress.
    Après chaque mise à jour, le code appelant doit invoquer
    watchlist_entry.compute_progress_from_seasons() pour recalculer le total.

    La contrainte UNIQUE (watchlist_entry, season) garantit qu'une entrée de
    suivi de saison est unique par entrée de watchlist.
    """

    id = AutoField()
    # Référence à l'entrée watchlist parente — le backref 'season_progress'
    # permet d'accéder à toutes les saisons suivies depuis un Watchlist.
    watchlist_entry = ForeignKeyField(Watchlist, backref="season_progress", on_delete="CASCADE")
    season = ForeignKeyField(Season, backref="user_progress", on_delete="CASCADE")
    # Nombre d'épisodes vus pour cette saison spécifique.
    progress = IntegerField(default=0)

    def save(self, *args, **kwargs):
        """Valide la progression avant sauvegarde.

        La progression est bornée entre 0 et le nombre d'épisodes de la saison
        pour éviter des valeurs incohérentes (ex: 15 épisodes vus sur une saison
        de 12 épisodes).
        """
        if self.progress < 0:
            raise ValueError("La progression ne peut pas être négative.")
        if self.progress > self.season.episode_count:
            raise ValueError(
                f"La progression ne peut pas dépasser {self.season.episode_count} épisodes."
            )
        return super().save(*args, **kwargs)

    class Meta:
        table_name = "watchlist_seasons"
        indexes = ((("watchlist_entry", "season"), True),)
