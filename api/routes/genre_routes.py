from flask import Blueprint, jsonify, request

from api.auth import admin_required, login_required
from api.serializers import serialize_genre
from models import Genre, MediaGenre

# La lecture des genres est ouverte à tous les utilisateurs connectés,
# mais la création et la suppression sont réservées aux administrateurs.
genre_bp = Blueprint("genres", __name__, url_prefix="/api/v1/genres")


@genre_bp.route("", methods=["GET"])
@login_required
def list_genres():
    """Retourne la liste de tous les genres actifs, triés alphabétiquement.

    Retourne :
        200 : liste de genres sérialisés
    """
    genres = list(Genre.active().order_by(Genre.name))
    return jsonify({"genres": [serialize_genre(g) for g in genres]})


@genre_bp.route("", methods=["POST"])
@admin_required
def create_genre():
    """Crée un nouveau genre ou restaure un genre précédemment supprimé.

    Si un genre avec le même nom existe mais est soft-deleted, il est restauré
    plutôt que de créer un doublon. Cela garantit l'unicité du nom tout en
    permettant de recycler un genre supprimé par erreur.

    Corps JSON :
        name (str) : nom du genre

    Retourne :
        201 : genre créé ou restauré
        400 : nom manquant
        409 : genre actif avec ce nom existe déjà
    """
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip().title()
    if not name:
        return jsonify({"error": "Le nom du genre est requis"}), 400

    existing = Genre.get_or_none(Genre.name == name)
    # Restauration d'un genre supprimé plutôt que création d'un doublon
    if existing and existing.is_deleted:
        existing.is_deleted = False
        existing.save()
        return jsonify({"genre": serialize_genre(existing)}), 201
    if existing:
        return jsonify({"error": "Ce genre existe déjà"}), 409

    genre = Genre.create(name=name)
    return jsonify({"genre": serialize_genre(genre)}), 201


@genre_bp.route("/<int:genre_id>", methods=["DELETE"])
@admin_required
def delete_genre(genre_id):
    """Supprime logiquement un genre et désactive ses associations aux médias.

    La suppression cascade sur MediaGenre est intentionnelle : un genre supprimé
    ne doit plus apparaître dans les listes de genres des médias. Les médias
    eux-mêmes ne sont pas supprimés — seule l'association est désactivée.

    Retourne :
        200 : message de confirmation
        404 : genre introuvable ou déjà supprimé
    """
    genre = Genre.get_or_none((Genre.id == genre_id) & (Genre.is_deleted == False))
    if genre is None:
        return jsonify({"error": "Genre introuvable"}), 404

    genre.soft_delete()
    # Cascade sur les associations média↔genre pour cohérence des données
    MediaGenre.update(is_deleted=True).where(
        (MediaGenre.genre == genre) & (MediaGenre.is_deleted == False)
    ).execute()
    return jsonify({"message": f"Genre '{genre.name}' supprimé"})
