# Design & Architecture — Media Tracker

Ce document décrit les choix architecturaux et les patterns utilisés dans le projet.

---

## Vue d'ensemble

Media Tracker est une application web full-stack organisée en deux parties indépendantes :

- **Backend** : API REST Flask, exposée sur le port 8001
- **Frontend** : SPA React servie par Vite sur le port 5173 en développement

Le frontend communique avec le backend exclusivement via HTTP/JSON. En production, un reverse proxy (Nginx) peut servir les assets statiques du build Vite et proxier les requêtes `/api/` vers Flask.

```
Navigateur
    │
    ├── GET /           → Frontend React (Vite / Nginx)
    │
    └── /api/v1/*       → Backend Flask (port 8001)
                              │
                              ├── Peewee ORM
                              │       └── MySQL
                              │
                              └── TMDB API (externe)
```

---

## Backend

### App Factory

L'application Flask est créée via le pattern **App Factory** (`api/__init__.py`). Cela permet d'instancier l'application avec des configurations différentes selon le contexte (production, tests avec SQLite en mémoire).

```python
def create_app(config=None):
    app = Flask(__name__)
    # ... configuration, blueprints, extensions
    return app
```

### Blueprints

Chaque domaine métier est isolé dans un blueprint séparé dans `api/routes/`. Tous sont enregistrés dans `api/routes/__init__.py` et préfixés par `/api/v1/`.

13 blueprints : `auth`, `watchlist`, `media`, `tmdb`, `friends`, `recommendations`, `stats`, `profile`, `tops`, `genres`, `seasons`, `activity`, `admin`.

### Authentification JWT

- Tokens signés HS256 avec `PyJWT`, expirés après **4 heures**
- Le token est envoyé dans le header `Authorization: Bearer <token>`
- Le décorateur `@login_required` vérifie le token et injecte `g.current_user`
- Le décorateur `@admin_required` étend `@login_required` avec une vérification de rôle (retourne 403 si non admin)
- **Token versioning** : chaque utilisateur a un champ `token_version`. Changer de mot de passe incrémente ce compteur, invalidant tous les tokens existants sans avoir besoin de liste noire.

### Sécurité

| Mesure | Implémentation |
|--------|----------------|
| Brute force | `LoginLockout` (in-memory) + Flask-Limiter |
| Rate limiting | Flask-Limiter sur tous les endpoints sensibles |
| En-têtes HTTP | `X-Content-Type-Options`, `X-Frame-Options`, `HSTS`, `CSP` |
| Validation upload | Magic bytes (lecture des octets de signature) |
| Hachage mots de passe | bcrypt avec migration transparente depuis SHA-256 legacy |
| Injection SQL | Impossible par construction (ORM Peewee exclusif) |

### Serializers et Batch Loading

Tous les modèles sont sérialisés via des fonctions centralisées dans `api/serializers.py`. Pour les endpoints qui retournent des listes, le pattern **batch loading** est appliqué systématiquement pour éviter les requêtes N+1 :

```python
# Pattern type pour un endpoint de liste
entries = list(query)                              # 1 requête
media_ids = [e.media_id for e in entries]

genres_map = batch_load_genres(media_ids)          # 1 requête
seasons_map = batch_load_seasons(media_ids)        # 1 requête

result = [serialize_watchlist(e,
    _genres_map=genres_map,
    _seasons_map=seasons_map
) for e in entries]                                # 0 requête supplémentaire
```

Les serializers acceptent des kwargs `_*_map` optionnels. Sans eux, ils fonctionnent en mode lazy load (pratique pour les endpoints à entrée unique).

---

## Modèles de données

### Diagramme simplifié

```
User ──────────────── Watchlist ──── Media
  │                                    │
  ├── Friendship (bidirectionnelle)     ├── Season
  │                                    └── MediaGenre ── Genre
  ├── Recommendation
  │
  └── ActivityLog
```

### Soft-delete universel

Aucun `DELETE` SQL n'est jamais exécuté. Tous les modèles héritent de `BaseModel` qui fournit :

- `is_deleted = BooleanField(default=False)` — drapeau de suppression
- `soft_delete()` — marque `is_deleted=True` et sauvegarde
- `active()` — `SELECT ... WHERE is_deleted = 0` (classmethod)

**Règle** : toutes les requêtes métier filtrent sur `is_deleted == False`. La seule exception est l'interface admin qui peut voir les comptes supprimés pour les restaurer.

### Migrations

Comme Peewee ne fournit pas de système de migration, les évolutions de schéma sont gérées via des `ALTER TABLE` dans `models/__init__.py`, exécutés au démarrage. Les colonnes sont ajoutées uniquement si elles n'existent pas (try/except sur l'opération).

### Amitiés bidirectionnelles

Chaque relation d'amitié crée **deux lignes** dans la table `Friendship` :
- `(user=A, friend=B)`
- `(user=B, friend=A)`

Cela simplifie toutes les requêtes : pour lister les amis de A, un seul `WHERE user=A`.

---

## Intégration TMDB

Le projet utilise une architecture **TMDB-first** : la table `Media` est un cache local des données TMDB. Les utilisateurs n'ajoutent pas de médias manuellement — ils les cherchent via l'API TMDB.

La fonction centrale est `get_or_create_from_tmdb(tmdb_id, media_type)` dans `api/tmdb.py` :

```
1. Chercher Media par tmdb_id
   ├── Trouvé et actif → retourner
   ├── Trouvé mais soft-deleted → restaurer et mettre à jour
   └── Pas trouvé → appeler l'API TMDB, créer Media + genres + saisons
```

Les conflits UNIQUE (race conditions, insertions concurrentes) sont gérés via `except IntegrityError` avec fallback sur `(title, media_type, year)`.

---

## Frontend

### Architecture

```
src/
├── App.jsx              # Routing React Router
├── main.jsx             # Point d'entrée
├── constants.js         # Constantes partagées (STATUS_CHOICES, etc.)
├── api/                 # Couche HTTP (un module par domaine)
│   ├── client.js        # Instance Axios configurée
│   ├── auth.js
│   ├── watchlist.js
│   └── ...
├── context/
│   ├── AuthContext.jsx  # Authentification globale
│   └── ToastContext.jsx # Notifications toast
├── components/
│   ├── layout/          # Layout, Navbar, ProtectedRoute
│   └── ui/              # Composants réutilisables
└── pages/               # Une page par route
```

### Client Axios

`api/client.js` configure une instance Axios unique :
- `baseURL: "/api/v1"` (proxy Vite en dev → `http://localhost:8001`)
- Intercepteur de requête : attache automatiquement le token JWT depuis `localStorage`
- Intercepteur de réponse : redirige vers `/login` sur 401

### Gestion de l'état

Pas de Redux ni de store global. L'état est géré via :
- **React Context** : `AuthContext` (user + token) et `ToastContext` (notifications)
- **État local** (`useState`) : données propres à chaque page
- **Pas de cache client** : chaque navigation recharge les données depuis l'API

### Routing et protection

Les pages authentifiées sont enveloppées dans `<ProtectedRoute>` qui redirige vers `/login` si l'utilisateur n'est pas connecté. La page admin est de plus protégée par `<AdminRoute>` qui vérifie `user.role === "admin"`.

---

## Tests

Deux fichiers de tests couvrent l'ensemble de l'application :

| Fichier | Couverture | Tests |
|---------|-----------|-------|
| `test_app.py` | Modèles ORM + intégration HTTP | 145 |
| `test_api.py` | Endpoints API complémentaires | 66 |
| **Total** | | **211** |

### Stratégie

- **Tests modèles** : ORM direct, sans HTTP. Vérifient la logique métier (statuts, rangs, amis, recommandations, stats).
- **Tests HTTP** : Flask test client avec JWT. Vérifient les codes de retour, la structure des réponses, les permissions (401/403), et l'ownership.
- **Base de données** : SQLite en mémoire via fixture `setup_db`. Chaque test repart d'une base vide. Aucune connexion MySQL n'est requise pour les tests.
- **Mocks TMDB** : `unittest.mock.patch` sur les fonctions d'appel TMDB pour isoler les tests des requêtes réseau.

### Cas testés

- Auth : login, register, JWT expiré, token_version, utilisateur supprimé
- Watchlist : ajout, statuts, notes, progression, ownership
- Tops : rangs global/type, limites, décalages
- Amis : ajout, suppression, bidirectionnalité, codes invalides
- Recommandations : envoi, contraintes (amis uniquement, doublons)
- Stats : totaux, moyennes, distribution par statut et genre
- Admin : liste utilisateurs, changement de rôle, suppression, auto-suppression interdite
- Soft-delete : cascade utilisateur et média, restauration, filtre `active()`

---

## Décisions architecturales notables

| Décision | Raison |
|----------|--------|
| Soft-delete universel | Permettre la restauration, conserver l'historique |
| Token versioning | Invalider toutes les sessions sans liste noire Redis |
| Batch loading systématique | Éviter les requêtes N+1 sur les listes |
| TMDB-first | Éviter la saisie manuelle, données riches et à jour |
| App Factory Flask | Isolation des tests (SQLite) sans impact sur la prod |
| Amitiés bidirectionnelles en 2 lignes | Simplifier toutes les requêtes de lecture |
| Migrations manuelles | Peewee n'a pas de système de migration natif |
