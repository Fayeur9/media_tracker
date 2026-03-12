import datetime

from peewee import (
    AutoField,
    CharField,
    DateTimeField,
    DeferredForeignKey,
    ForeignKeyField,
    TextField,
)

from models.database import BaseModel
from models.media import Media


class ActivityLog(BaseModel):
    """Journal d'activité traçant toutes les actions significatives des utilisateurs.

    Chaque action métier importante (ajout à la liste, changement de statut,
    notation, progression, recommandation) génère une entrée dans ce journal.
    Le journal est utilisé pour afficher le fil d'activité personnel et le fil
    d'activité des amis.

    Le lien vers Media est nullable avec on_delete=SET NULL : si le média est
    hard-deleted (ce qui ne devrait jamais arriver avec le soft-delete), le log
    conserve son existence mais perd la référence au média. En pratique, les médias
    étant soft-deleted, la jointure LEFT OUTER est utilisée pour inclure ces cas.
    """

    # Types d'événements enregistrés — utilisés pour l'affichage et le filtrage.
    EVENT_TYPES = [
        ("add_to_list", "Ajout à la liste"),
        ("status_change", "Changement de statut"),
        ("rating", "Note attribuée"),
        ("progress", "Progression mise à jour"),
        ("remove_from_list", "Retiré de la liste"),
        ("recommendation", "Recommandation"),
    ]

    # Ensemble des clés valides pour une validation rapide en O(1)
    _VALID_EVENT_TYPES = {key for key, _ in EVENT_TYPES}

    id = AutoField()
    user = DeferredForeignKey("User", backref="activity_logs", on_delete="CASCADE")
    event_type = CharField(50, null=False)
    # Nullable : certains événements (ex: recommandation sans média direct)
    # peuvent ne pas avoir de média associé. SET NULL préserve le log même
    # si le média est supprimé.
    media = ForeignKeyField(Media, backref="activity_logs", null=True, on_delete="SET NULL")
    # Champ libre pour stocker des informations contextuelles (ex: "Statut : En cours → Terminé").
    details = TextField(null=True)
    created_at = DateTimeField(default=datetime.datetime.now)

    @classmethod
    def log(cls, user, event_type, media=None, details=None):
        """Crée une entrée d'activité pour l'utilisateur donné.

        Point d'entrée unique pour la création de logs — centralise la logique
        de création et facilite l'ajout futur de comportements (ex: limite du
        nombre de logs, envoi de notifications).

        Lève ValueError si event_type n'est pas dans EVENT_TYPES.
        """
        if event_type not in cls._VALID_EVENT_TYPES:
            raise ValueError(f"Type d'événement invalide : {event_type}")
        return cls.create(
            user=user,
            event_type=event_type,
            media=media,
            details=details,
        )

    class Meta:
        table_name = "activity_logs"
