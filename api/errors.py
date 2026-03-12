# Centraliser les handlers d'erreurs HTTP garantit que l'API renvoie
# toujours du JSON (et non du HTML), même pour les erreurs non gérées
# explicitement dans les routes (ex : 404 Flask natif, 429 rate limiter).
from flask import jsonify


def register_error_handlers(app):
    """Enregistre les handlers d'erreurs HTTP globaux sur l'application Flask.

    Sans ces handlers, Flask renvoie des pages HTML d'erreur par défaut,
    ce qui casse les clients API qui attendent du JSON. En les centralisant
    ici, on garantit un format de réponse uniforme pour toutes les erreurs.
    """

    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Requête invalide"}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Non autorisé"}), 401

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Ressource introuvable"}), 404

    @app.errorhandler(409)
    def conflict(e):
        return jsonify({"error": "Conflit"}), 409

    # Déclenché automatiquement par Flask quand MAX_CONTENT_LENGTH est dépassé
    @app.errorhandler(413)
    def request_entity_too_large(e):
        return jsonify({"error": "Fichier trop volumineux (max 5 Mo)"}), 413

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({"error": "Données non traitables"}), 422

    # Déclenché automatiquement par Flask-Limiter quand la limite est atteinte
    @app.errorhandler(429)
    def too_many_requests(e):
        return jsonify({"error": "Trop de requêtes, veuillez réessayer plus tard"}), 429

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Erreur serveur interne"}), 500
