import datetime

from peewee import AutoField, DateTimeField, DeferredForeignKey, ForeignKeyField, TextField

from models.database import BaseModel
from models.media import Media


class Recommendation(BaseModel):
    """Représente une recommandation de média d'un utilisateur à un autre.

    Une recommandation ne peut être envoyée qu'entre amis (vérifié dans
    User.recommend_to). La contrainte UNIQUE (from_user, to_user, media) empêche
    d'envoyer deux fois la même recommandation — si une recommandation soft-deleted
    existe déjà, elle est restaurée plutôt que recréée.

    DeferredForeignKey est requis pour from_user et to_user car User est défini
    après Recommendation dans la chaîne d'imports.
    """

    id = AutoField()
    from_user = DeferredForeignKey("User", backref="sent_recommendations", on_delete="CASCADE")
    to_user = DeferredForeignKey("User", backref="received_recommendations", on_delete="CASCADE")
    media = ForeignKeyField(Media, backref="recommendations", on_delete="CASCADE")
    # Message optionnel accompagnant la recommandation.
    message = TextField(null=True)
    created_at = DateTimeField(default=datetime.datetime.now)

    class Meta:
        table_name = "recommendations"
        # Unicité sur le triplet : un utilisateur ne peut recommander le même
        # média qu'une seule fois à un ami donné (soft-delete + restauration
        # si besoin d'une "re-recommandation").
        indexes = ((("from_user", "to_user", "media"), True),)
