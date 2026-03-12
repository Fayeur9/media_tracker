import datetime

from peewee import AutoField, DateTimeField, DeferredForeignKey

from models.database import BaseModel


class Friendship(BaseModel):
    """Représente une relation d'amitié entre deux utilisateurs.

    Les amitiés sont bidirectionnelles mais stockées comme deux enregistrements
    séparés (A→B et B→A). Ce choix simplifie toutes les requêtes de lecture :
    pour obtenir les amis d'un utilisateur, on filtre uniquement sur user == self,
    sans avoir à chercher dans les deux colonnes avec un OR.

    Conséquence : chaque ajout d'ami crée deux lignes, et chaque suppression
    doit soft-delete les deux lignes de manière atomique (voir User.remove_friend).

    DeferredForeignKey est requis car User est défini après Friendship dans
    la chaîne d'imports (friendship.py est chargé avant user.py).
    """

    id = AutoField()
    user = DeferredForeignKey("User", backref="friendships", on_delete="CASCADE")
    friend = DeferredForeignKey("User", backref="friend_of", on_delete="CASCADE")
    created_at = DateTimeField(default=datetime.datetime.now)

    class Meta:
        table_name = "friendships"
        # Empêche les doublons : une paire (user, friend) ne peut exister qu'une fois.
        # Le côté inverse (friend, user) est garanti par la logique applicative.
        indexes = ((("user", "friend"), True),)
