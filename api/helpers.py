from flask import g, jsonify

from models import Watchlist


def get_owned_entry(entry_id):
    """Récupère une entrée watchlist appartenant à l'utilisateur courant.

    Centralise la logique de "l'entrée existe-t-elle et m'appartient-elle ?"
    qui est répétée dans plusieurs routes (PATCH progress, DELETE, etc.).
    Retourner un tuple (objet, None) / (None, erreur) permet à l'appelant
    de court-circuiter avec un simple `return error_response` sans if/else.

    Args:
        entry_id: identifiant de l'entrée Watchlist à récupérer.

    Returns:
        tuple: (entry, None) si trouvée et appartenant à g.current_user,
               (None, (response, status_code)) sinon.
    """
    # On filtre sur is_deleted pour respecter le pattern soft-delete global
    entry = Watchlist.get_or_none(
        (Watchlist.id == entry_id) & (Watchlist.is_deleted == False)
    )
    if entry is None:
        return None, (jsonify({"error": "Entrée introuvable"}), 404)

    # Vérification d'appartenance : un utilisateur ne peut pas modifier
    # la watchlist d'un autre utilisateur, même avec un JWT valide.
    if entry.user_id != g.current_user.id:
        return None, (jsonify({"error": "Non autorisé"}), 403)

    return entry, None
