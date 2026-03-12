import os

from dotenv import load_dotenv
from peewee import BooleanField, Model, MySQLDatabase

load_dotenv()

# Connexion MySQL configurée via variables d'environnement pour éviter les
# credentials en dur dans le code source.
db = MySQLDatabase(
    os.getenv("DB_NAME", "media_tracker"),
    user=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", 3306)),
)


class BaseModel(Model):
    """Modèle de base partagé par tous les modèles de l'application.

    Implémente le pattern soft-delete : les enregistrements ne sont jamais
    supprimés physiquement, ils sont marqués is_deleted=True. Cela permet
    la restauration ultérieure et conserve l'historique complet des données.
    """

    # Drapeau de suppression logique — toujours filtrer sur is_deleted=False
    # dans les requêtes métier, sauf cas explicites (ex: restauration admin).
    is_deleted = BooleanField(default=False)

    @classmethod
    def active(cls):
        """Retourne un SELECT filtré sur les enregistrements non supprimés.

        Point d'entrée recommandé pour toutes les requêtes de lecture afin
        de ne jamais exposer accidentellement des enregistrements supprimés.
        """
        return cls.select().where(cls.is_deleted == False)

    def soft_delete(self):
        """Suppression logique : marque l'enregistrement comme supprimé sans le retirer de la base.

        Permet la restauration ultérieure et conserve l'historique des données.
        """
        self.is_deleted = True
        self.save()

    class Meta:
        database = db
