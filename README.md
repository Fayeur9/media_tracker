# Media Tracker

Application web full-stack pour suivre vos films, séries et anime. Ajoutez des médias à votre watchlist, notez-les, suivez votre progression, et partagez vos recommandations avec vos amis.

---

## Stack technique

| Couche | Technologie |
|--------|-------------|
| Backend | Python 3.12 / Flask |
| ORM | Peewee |
| Base de données | MySQL |
| Auth | JWT (PyJWT) |
| Frontend | React 19 + Vite |
| Styling | Tailwind CSS 4 |
| API externe | TMDB (The Movie Database) |

---

## Prérequis

- Python 3.12+
- Node.js 18+
- MySQL 8+
- Un compte TMDB pour obtenir un token API (gratuit)

---

## Installation

### 1. Cloner le projet

```bash
git clone <url-du-repo>
cd media_tracker
```

### 2. Configurer l'environnement

```bash
cp .env.exemple .env
```

Remplir le fichier `.env` :

```env
DB_NAME=media_tracker
DB_USER=root
DB_PASSWORD=votre_mot_de_passe
DB_HOST=127.0.0.1
DB_PORT=3306

SECRET_KEY=une_cle_secrete_longue_et_aleatoire

TMDB_API_TOKEN=votre_token_tmdb_ici

API_PORT=8001
```

### 3. Backend

```bash
# Créer et activer l'environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# ou : .venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Créer la base de données MySQL
mysql -u root -p -e "CREATE DATABASE media_tracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Peupler avec des données de test (optionnel)
python seed.py
```

### 4. Frontend

```bash
cd frontend
npm install
```

---

## Lancement

### Backend (terminal 1)

```bash
source .venv/bin/activate
python api/run.py
# API disponible sur http://localhost:8001
```

### Frontend (terminal 2)

```bash
cd frontend
npm run dev
# Interface disponible sur http://localhost:5173
```

---

## Comptes de test (après `python seed.py`)

| Utilisateur | Mot de passe | Rôle |
|-------------|--------------|------|
| admin | admin1234 | Administrateur |
| marc | marc1234 | Utilisateur |
| sophie | sophie1234 | Utilisateur |
| kenji | kenji1234 | Utilisateur |

---

## Tests

Les tests utilisent SQLite en mémoire — **aucune base MySQL n'est requise** pour les lancer.

```bash
# Tous les tests
pytest test_app.py -v
pytest test_api.py -v

# Un groupe de tests spécifique
pytest test_app.py::TestHTTPAuth -v

# Un test précis
pytest test_app.py::TestHTTPAuth::test_login_success -v
```

**Couverture : 211 tests au total.**

---

## Structure du projet

```
media_tracker/
├── api/                    # Backend Flask
│   ├── __init__.py         # App factory
│   ├── run.py              # Point d'entrée
│   ├── auth.py             # JWT + décorateurs @login_required / @admin_required
│   ├── serializers.py      # Sérialisation des modèles (avec batch loading)
│   ├── tmdb.py             # Intégration TMDB
│   ├── helpers.py          # Fonctions partagées
│   ├── validators.py       # Validation email / mot de passe
│   ├── extensions.py       # Flask-Limiter, LoginLockout (anti-brute-force, stockage en mémoire)
│   └── routes/             # 13 blueprints
│       ├── auth_routes.py
│       ├── watchlist_routes.py
│       ├── media_routes.py
│       ├── friends_routes.py
│       ├── recommendations_routes.py
│       ├── stats_routes.py
│       ├── profile_routes.py
│       ├── tops_routes.py
│       ├── genre_routes.py
│       ├── season_routes.py
│       ├── activity_routes.py
│       ├── tmdb_routes.py
│       └── admin_routes.py
├── models/                 # ORM Peewee
│   ├── database.py         # Connexion MySQL + BaseModel (soft-delete)
│   ├── user.py             # Utilisateurs, amis, recommandations
│   ├── media.py            # Films / séries / anime
│   ├── watchlist.py        # Entrées watchlist (statuts, notes, rangs)
│   ├── season.py           # Saisons
│   ├── genre.py            # Genres
│   ├── friendship.py       # Relations d'amitié (bidirectionnelles)
│   ├── recommendation.py   # Recommandations entre amis
│   ├── activity_log.py     # Journal d'activité
│   └── __init__.py         # Migrations + indexes
├── frontend/               # React + Vite
│   └── src/
│       ├── App.jsx          # Routing
│       ├── api/             # Modules Axios (un par domaine)
│       ├── components/      # Composants réutilisables
│       ├── context/         # AuthContext, ToastContext
│       └── pages/           # Pages de l'application
├── test_app.py             # Tests modèles + intégration HTTP (145 tests)
├── test_api.py             # Tests API complémentaires (66 tests)
├── conftest.py             # Fixtures pytest
├── seed.py                 # Données de démonstration
└── requirements.txt        # Dépendances Python
```

---

## API

Toutes les routes sont préfixées par `/api/v1/`.

| Domaine | Préfixe |
|---------|---------|
| Authentification | `/api/v1/auth/` |
| Watchlist | `/api/v1/watchlist/` |
| Médias | `/api/v1/media/` |
| TMDB | `/api/v1/tmdb/` |
| Amis | `/api/v1/friends/` |
| Recommandations | `/api/v1/recommendations/` |
| Stats | `/api/v1/stats/` |
| Profil | `/api/v1/profile/` |
| Tops | `/api/v1/tops/` |
| Genres | `/api/v1/genres/` |
| Saisons | `/api/v1/seasons/` |
| Activité | `/api/v1/activity/` |
| Administration | `/api/v1/admin/` |

Health check : `GET /api/v1/health`
