import datetime

from decimal import Decimal

from peewee import (
    AutoField,
    CharField,
    DateField,
    DecimalField,
    DeferredForeignKey,
    ForeignKeyField,
    IntegerField,
)

from models.database import BaseModel
from models.media import Media


class Watchlist(BaseModel):
    """Entrée de liste de suivi d'un utilisateur pour un média donné.

    Une entrée est unique par (user, media) — un utilisateur ne peut avoir
    qu'une seule entrée par média. Elle trace le statut de visionnage, la note,
    la progression en épisodes, et les classements personnels (top global et top
    par type). Les méthodes de rang gèrent automatiquement le décalage des autres
    entrées pour maintenir une liste ordonnée sans trous.

    DeferredForeignKey est utilisé pour User afin d'éviter l'import circulaire
    entre watchlist.py et user.py.
    """

    # Statuts de visionnage disponibles — utilisés pour la validation et l'affichage.
    STATUS_CHOICES = [
        ("plan_to_watch", "A voir"),
        ("watching", "En cours"),
        ("completed", "Terminé"),
        ("on_hold", "En pause"),
        ("dropped", "Abandonné"),
    ]

    id = AutoField()
    # DeferredForeignKey évite l'import circulaire : User importe Watchlist dans ses méthodes.
    user = DeferredForeignKey("User", backref="watchlist_entries", on_delete="CASCADE")
    media = ForeignKeyField(Media, backref="watchers", on_delete="CASCADE")
    status = CharField(default="plan_to_watch")
    # Note sur 10 par pas de 0.5 — DecimalField pour éviter les imprécisions float.
    rating = DecimalField(max_digits=3, decimal_places=1, null=True)
    # Nombre d'épisodes vus — mis à jour manuellement ou calculé depuis les saisons.
    progress = IntegerField(default=0)
    # Classement personnel tous médias confondus (1 à 15 max).
    global_rank = IntegerField(null=True)
    # Classement personnel par type de média (1 à 10 max).
    type_rank = IntegerField(null=True)
    started_at = DateField(null=True)
    completed_at = DateField(null=True)

    # --- Validation ---

    def save(self, *args, **kwargs):
        """Valide la note et les rangs avant toute sauvegarde.

        Les contraintes de validation :
        - Note : entre 0.5 et 10.0 inclus, multiple de 0.5
        - global_rank : entre 1 et 15 (top global limité à 15 entrées)
        - type_rank : entre 1 et 10 (top par type limité à 10 entrées)

        Utilise Decimal pour les comparaisons de note afin d'éviter les
        erreurs d'arrondi liées aux floats (ex: 0.1 + 0.2 != 0.3).
        """
        if self.rating is not None:
            r = Decimal(str(self.rating))
            if not (Decimal("0.5") <= r <= Decimal("10.0")):
                raise ValueError("La note doit être entre 0.5 et 10.")
            if r % Decimal("0.5") != 0:
                raise ValueError("La note doit être un multiple de 0.5.")
        if self.global_rank is not None and not (1 <= self.global_rank <= 15):
            raise ValueError("Le rang global doit être entre 1 et 15.")
        if self.type_rank is not None and not (1 <= self.type_rank <= 10):
            raise ValueError("Le rang par type doit être entre 1 et 10.")
        return super().save(*args, **kwargs)

    # --- Helpers internes pour les rangs ---

    def _active_filter(self):
        """Filtre Peewee réutilisable : même utilisateur, non supprimé, différent de self.

        Utilisé par les méthodes de rang pour cibler uniquement les autres entrées
        de la watchlist du même utilisateur lors des décalages.
        """
        return (
            (Watchlist.user == self.user)
            & (Watchlist.is_deleted == False)
            & (Watchlist.id != self.id)
        )

    def _type_subquery(self, media_type):
        """Sous-requête retournant les IDs de médias d'un type donné (non supprimés).

        Utilisée dans set_type_rank et remove_type_rank pour limiter le décalage
        des rangs aux entrées du même type de média.
        """
        return Media.select(Media.id).where(
            (Media.media_type == media_type) & (Media.is_deleted == False)
        )

    # --- Gestion du classement global ---

    def set_global_rank(self, position):
        """Insère cette entrée à la position donnée dans le top global (1-15).

        Algorithme d'insertion ordonnée :
        1. Si l'entrée avait déjà un rang, on la retire temporairement et on
           referme le trou (décrémente les rangs > ancien_rang).
        2. On pousse les entrées à partir de la position cible (incrémente les
           rangs >= position).
        3. On assigne la nouvelle position.

        Toutes les opérations sont dans une transaction atomic() pour garantir
        qu'aucun doublon de rang ne subsiste en cas d'erreur.
        """
        if not (1 <= position <= 15):
            raise ValueError("Le rang global doit être entre 1 et 15.")
        old_rank = self.global_rank
        database = self._meta.database
        with database.atomic():
            if old_rank is not None:
                # Retrait temporaire pour libérer la place sans bloquer les UPDATE suivants
                self.global_rank = None
                super(Watchlist, self).save()
                Watchlist.update(global_rank=Watchlist.global_rank - 1).where(
                    self._active_filter()
                    & (Watchlist.global_rank > old_rank)
                ).execute()
            Watchlist.update(global_rank=Watchlist.global_rank + 1).where(
                self._active_filter()
                & (Watchlist.global_rank >= position)
            ).execute()
            self.global_rank = position
            self.save()

    def remove_global_rank(self):
        """Retire cette entrée du top global et comble le trou laissé.

        Décrémente les rangs de toutes les entrées qui avaient un rang
        supérieur à l'ancien, pour éviter les trous dans la séquence.
        """
        if self.global_rank is None:
            return
        old_rank = self.global_rank
        database = self._meta.database
        with database.atomic():
            self.global_rank = None
            self.save()
            Watchlist.update(global_rank=Watchlist.global_rank - 1).where(
                self._active_filter()
                & (Watchlist.global_rank > old_rank)
            ).execute()

    # --- Gestion du classement par type ---

    def set_type_rank(self, position):
        """Insère cette entrée à la position donnée dans le top par type (1-10).

        Même algorithme que set_global_rank, mais le décalage est limité aux
        entrées du même type de média via _type_subquery().
        """
        if not (1 <= position <= 10):
            raise ValueError("Le rang par type doit être entre 1 et 10.")
        media_type = self.media.media_type
        old_rank = self.type_rank
        database = self._meta.database
        type_filter = Watchlist.media.in_(self._type_subquery(media_type))
        with database.atomic():
            if old_rank is not None:
                self.type_rank = None
                super(Watchlist, self).save()
                (
                    Watchlist.update(type_rank=Watchlist.type_rank - 1)
                    .where(
                        self._active_filter()
                        & (Watchlist.type_rank > old_rank)
                        & type_filter
                    )
                    .execute()
                )
            (
                Watchlist.update(type_rank=Watchlist.type_rank + 1)
                .where(
                    self._active_filter()
                    & (Watchlist.type_rank >= position)
                    & type_filter
                )
                .execute()
            )
            self.type_rank = position
            self.save()

    def remove_type_rank(self):
        """Retire cette entrée du top par type et comble le trou."""
        if self.type_rank is None:
            return
        media_type = self.media.media_type
        old_rank = self.type_rank
        database = self._meta.database
        type_filter = Watchlist.media.in_(self._type_subquery(media_type))
        with database.atomic():
            self.type_rank = None
            self.save()
            (
                Watchlist.update(type_rank=Watchlist.type_rank - 1)
                .where(
                    self._active_filter()
                    & (Watchlist.type_rank > old_rank)
                    & type_filter
                )
                .execute()
            )

    # --- Progression ---

    def compute_progress_from_seasons(self):
        """Recalcule la progression totale en agrégeant les épisodes vus par saison.

        Appelé après chaque mise à jour d'une WatchlistSeason pour maintenir
        le champ progress de l'entrée principale synchronisé avec le détail
        par saison.
        """
        from models.watchlist_season import WatchlistSeason
        from peewee import fn

        total = (
            WatchlistSeason.select(fn.SUM(WatchlistSeason.progress))
            .where(
                (WatchlistSeason.watchlist_entry == self)
                & (WatchlistSeason.is_deleted == False)
            )
            .scalar()
        )
        self.progress = total or 0
        self.save()
        return self.progress

    # --- Changement de statut ---

    def update_status(self, new_status):
        """Change le statut avec mise à jour automatique des dates de début et fin.

        Règles métier :
        - Passage à "watching" : enregistre started_at si pas encore défini
        - Passage à "completed" : enregistre completed_at (et started_at si absent)

        Ces dates ne sont jamais réinitialisées lors d'un retour à un statut
        antérieur, pour conserver l'historique.
        """
        valid_statuses = [s[0] for s in self.STATUS_CHOICES]
        if new_status not in valid_statuses:
            raise ValueError(f"Statut invalide. Choix : {valid_statuses}")
        today = datetime.date.today()
        if new_status == "watching" and self.started_at is None:
            self.started_at = today
        if new_status == "completed":
            self.completed_at = today
            if self.started_at is None:
                self.started_at = today
        self.status = new_status
        self.save()

    class Meta:
        table_name = "watchlist"
        # Contrainte unique : un utilisateur ne peut avoir qu'une entrée par média.
        indexes = ((("user", "media"), True),)
