"""Script de seeding : genres, médias, utilisateurs et données sociales."""

import datetime
import os

import pymysql
from dotenv import load_dotenv

from models import (
    User,
    Media,
    Genre,
    MediaGenre,
    Watchlist,
    Friendship,
    Recommendation,
    ActivityLog,
    db,
    create_tables,
)
from models.season import Season
from models.watchlist_season import WatchlistSeason

load_dotenv()


def ensure_database_exists():
    """Vérifie que la base de données existe, la crée si nécessaire."""
    db_name = os.getenv("DB_NAME", "media_tracker")
    conn = pymysql.connect(
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", 3306)),
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        conn.close()


def seed():
    """Peuple la base avec des données de démonstration."""
    ensure_database_exists()
    db.connect()
    create_tables()

    # ------------------------------------------------------------------
    # Genres
    # ------------------------------------------------------------------
    genre_names = [
        "Action", "Aventure", "Comédie", "Drame", "Fantasy",
        "Horreur", "Romance", "Sci-Fi", "Thriller", "Mystère",
        "Sport", "Tranche de vie", "Mecha", "Musical", "Documentaire",
    ]
    genres = {}
    for name in genre_names:
        genre, _ = Genre.get_or_create(name=name)
        genres[name] = genre
    print(f"{len(genres)} genres créés/existants.")

    # ------------------------------------------------------------------
    # Médias
    # ------------------------------------------------------------------
    IMG = "https://image.tmdb.org/t/p/w500"

    medias_data = [
        # === FILMS ===
        # Sci-Fi
        {
            "title": "Inception",
            "media_type": "movie",
            "year": 2010,
            "episodes": 1,
            "synopsis": "Un voleur qui s'infiltre dans les rêves pour voler des secrets.",
            "genres": ["Action", "Sci-Fi", "Thriller"],
            "director": "Christopher Nolan",
            "tmdb_id": 27205,
            "poster_path": f"{IMG}/oYuLEt3zVCKq57qu2F8dT7NIa6f.jpg",
        },
        {
            "title": "Interstellar",
            "media_type": "movie",
            "year": 2014,
            "episodes": 1,
            "synopsis": "Des explorateurs voyagent à travers un trou de ver dans l'espace.",
            "genres": ["Sci-Fi", "Drame", "Aventure"],
            "director": "Christopher Nolan",
            "tmdb_id": 157336,
            "poster_path": f"{IMG}/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg",
        },
        {
            "title": "Blade Runner 2049",
            "media_type": "movie",
            "year": 2017,
            "episodes": 1,
            "synopsis": "Un blade runner découvre un secret enfoui qui menace la société.",
            "genres": ["Sci-Fi", "Drame", "Thriller"],
            "director": "Denis Villeneuve",
            "tmdb_id": 335984,
            "poster_path": f"{IMG}/gajva2L0rPYkEWjzgFlBXCAVBE5.jpg",
        },
        {
            "title": "Matrix",
            "media_type": "movie",
            "year": 1999,
            "episodes": 1,
            "synopsis": "Un hacker découvre que la réalité est une simulation informatique.",
            "genres": ["Action", "Sci-Fi"],
            "director": "Lana Wachowski, Lilly Wachowski",
            "tmdb_id": 603,
            "poster_path": f"{IMG}/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg",
        },
        {
            "title": "Dune",
            "media_type": "movie",
            "year": 2021,
            "episodes": 1,
            "synopsis": "Paul Atreides doit assurer l'avenir de sa famille sur la planète Arrakis.",
            "genres": ["Sci-Fi", "Aventure", "Drame"],
            "director": "Denis Villeneuve",
            "tmdb_id": 438631,
            "poster_path": f"{IMG}/d5NXSklXo0qyIYkgV94XAgMIckC.jpg",
        },
        {
            "title": "Ex Machina",
            "media_type": "movie",
            "year": 2014,
            "episodes": 1,
            "synopsis": "Un programmeur évalue l'intelligence artificielle d'un robot humanoïde.",
            "genres": ["Sci-Fi", "Thriller"],
            "director": "Alex Garland",
            "tmdb_id": 264660,
            "poster_path": f"{IMG}/bYMJBDdJmJLFCByBQokbJGPQFyP.jpg",
        },
        {
            "title": "Premier Contact",
            "media_type": "movie",
            "year": 2016,
            "episodes": 1,
            "synopsis": "Une linguiste est recrutée pour communiquer avec des extraterrestres.",
            "genres": ["Sci-Fi", "Drame"],
            "director": "Denis Villeneuve",
            "tmdb_id": 329865,
            "poster_path": f"{IMG}/iOBgLSGMhuas8TE3Rex3MQnoVJv.jpg",
        },
        {
            "title": "Seul sur Mars",
            "media_type": "movie",
            "year": 2015,
            "episodes": 1,
            "synopsis": "Un astronaute abandonné sur Mars lutte pour survivre.",
            "genres": ["Sci-Fi", "Aventure"],
            "director": "Ridley Scott",
            "tmdb_id": 286217,
            "poster_path": f"{IMG}/5BHuvQ6p9kfc091Z8RiFNhCwL4b.jpg",
        },
        {
            "title": "Gravity",
            "media_type": "movie",
            "year": 2013,
            "episodes": 1,
            "synopsis": "Deux astronautes tentent de survivre après la destruction de leur navette.",
            "genres": ["Sci-Fi", "Thriller"],
            "director": "Alfonso Cuarón",
            "tmdb_id": 49047,
            "poster_path": f"{IMG}/kMSgLHiI0JOjG07bEMnS4B4htZ2.jpg",
        },
        {
            "title": "Alien",
            "media_type": "movie",
            "year": 1979,
            "episodes": 1,
            "synopsis": "L'équipage d'un vaisseau spatial affronte une créature extraterrestre mortelle.",
            "genres": ["Sci-Fi", "Horreur", "Thriller"],
            "director": "Ridley Scott",
            "tmdb_id": 348,
            "poster_path": f"{IMG}/vfrQk5IPloGg1v9Rzbh2Eg3VGyM.jpg",
        },
        # Autres films
        {
            "title": "Your Name",
            "media_type": "movie",
            "year": 2016,
            "episodes": 1,
            "synopsis": "Deux adolescents échangent mystérieusement de corps.",
            "genres": ["Romance", "Fantasy", "Drame"],
            "director": "Makoto Shinkai",
            "tmdb_id": 372058,
            "poster_path": f"{IMG}/q719jXXEhI1THrNY1ieBGnOa0PM.jpg",
        },

        # === SÉRIES ===
        # Action
        {
            "title": "24 Heures Chrono",
            "media_type": "series",
            "year": 2001,
            "episodes": 192,
            "synopsis": "L'agent Jack Bauer déjoue des menaces terroristes en temps réel.",
            "genres": ["Action", "Thriller"],
            "director": "Joel Surnow, Robert Cochran",
            "tmdb_id": 1973,
            "poster_path": f"{IMG}/iq7f0mhcNJavPJniiSEOyl0s4Fl.jpg",
        },
        {
            "title": "The Boys",
            "media_type": "series",
            "year": 2019,
            "episodes": 32,
            "synopsis": "Des justiciers traquent des super-héros corrompus.",
            "genres": ["Action", "Sci-Fi", "Drame"],
            "director": "Eric Kripke",
            "tmdb_id": 76479,
            "poster_path": f"{IMG}/2zmTngn1tYC1AvfnrFLhxeD82hz.jpg",
        },
        {
            "title": "Daredevil",
            "media_type": "series",
            "year": 2015,
            "episodes": 39,
            "synopsis": "Un avocat aveugle combat le crime la nuit dans Hell's Kitchen.",
            "genres": ["Action", "Drame"],
            "director": "Drew Goddard",
            "tmdb_id": 61889,
            "poster_path": f"{IMG}/QWbMUbGJOCMm8J2qpHPs73vsNR.jpg",
        },
        {
            "title": "Vikings",
            "media_type": "series",
            "year": 2013,
            "episodes": 89,
            "synopsis": "L'ascension du légendaire Ragnar Lothbrok, roi des Vikings.",
            "genres": ["Action", "Aventure", "Drame"],
            "director": "Michael Hirst",
            "tmdb_id": 44217,
            "poster_path": f"{IMG}/bQLrHIRNEVE21G0WkR2GpGsW3IU.jpg",
        },
        {
            "title": "Banshee",
            "media_type": "series",
            "year": 2013,
            "episodes": 38,
            "synopsis": "Un ex-détenu se fait passer pour le shérif d'une petite ville.",
            "genres": ["Action", "Thriller"],
            "director": "Jonathan Tropper, David Schickler",
            "tmdb_id": 60405,
            "poster_path": f"{IMG}/5mBITAp1NJOixIbOBkFbgyZPEBs.jpg",
        },
        {
            "title": "Strike Back",
            "media_type": "series",
            "year": 2010,
            "episodes": 63,
            "synopsis": "Une unité secrète britannique mène des opérations à haut risque.",
            "genres": ["Action", "Thriller"],
            "director": "Andy Harries",
            "tmdb_id": 37809,
            "poster_path": f"{IMG}/z8MHJsMmKMvmCcEBjSEIlWrNkJS.jpg",
        },
        {
            "title": "Spartacus",
            "media_type": "series",
            "year": 2010,
            "episodes": 39,
            "synopsis": "Un gladiateur thrace mène une révolte d'esclaves contre Rome.",
            "genres": ["Action", "Drame"],
            "director": "Steven S. DeKnight",
            "tmdb_id": 31548,
            "poster_path": f"{IMG}/l4K3bT3bOiMgcxDWqCO5LMyfyMZ.jpg",
        },
        # Autres séries
        {
            "title": "Breaking Bad",
            "media_type": "series",
            "year": 2008,
            "episodes": 62,
            "synopsis": "Un professeur de chimie se lance dans la production de méthamphétamine.",
            "genres": ["Drame", "Thriller"],
            "director": "Vince Gilligan",
            "tmdb_id": 1396,
            "poster_path": f"{IMG}/ztkUQFLlC19CCMYHW73UsJLANYg.jpg",
        },
        {
            "title": "Game of Thrones",
            "media_type": "series",
            "year": 2011,
            "episodes": 73,
            "synopsis": "Plusieurs familles nobles luttent pour le contrôle du Trône de Fer.",
            "genres": ["Fantasy", "Drame", "Action"],
            "director": "David Benioff, D. B. Weiss",
            "tmdb_id": 1399,
            "poster_path": f"{IMG}/1XS1oqL89opfnbLl8WnZY1O1uJx.jpg",
        },

        # === ANIMES ===
        # Aventure
        {
            "title": "One Piece",
            "media_type": "anime",
            "year": 1999,
            "episodes": 1100,
            "synopsis": "Un jeune pirate part à la recherche du trésor ultime, le One Piece.",
            "genres": ["Action", "Aventure", "Comédie"],
            "director": "Eiichiro Oda",
            "tmdb_id": 37854,
            "poster_path": f"{IMG}/cMD9Ygz11zjJzAovURpO75Qg7rT.jpg",
        },
        {
            "title": "Fullmetal Alchemist Brotherhood",
            "media_type": "anime",
            "year": 2009,
            "episodes": 64,
            "synopsis": "Deux frères alchimistes cherchent la pierre philosophale.",
            "genres": ["Action", "Aventure", "Fantasy"],
            "director": "Hiromu Arakawa",
            "tmdb_id": 31911,
            "poster_path": f"{IMG}/5ZFUEOULaVml7pQuXxhpR2SmVUw.jpg",
        },
        {
            "title": "Hunter x Hunter",
            "media_type": "anime",
            "year": 2011,
            "episodes": 148,
            "synopsis": "Gon part à l'aventure pour devenir Hunter et retrouver son père.",
            "genres": ["Aventure", "Action"],
            "director": "Yoshihiro Togashi",
            "tmdb_id": 46298,
            "poster_path": f"{IMG}/sVgQAhttEpH8GStWKmnuJIAYoqL.jpg",
        },
        {
            "title": "Made in Abyss",
            "media_type": "anime",
            "year": 2017,
            "episodes": 25,
            "synopsis": "Une orpheline descend dans un abysse mystérieux pour retrouver sa mère.",
            "genres": ["Aventure", "Fantasy", "Drame"],
            "director": "Akihito Tsukushi",
            "tmdb_id": 72636,
            "poster_path": f"{IMG}/aPjPWsTHBoFOBUEQfpm1XKZKPDI.jpg",
        },
        {
            "title": "Mushoku Tensei",
            "media_type": "anime",
            "year": 2021,
            "episodes": 23,
            "synopsis": "Un homme réincarné dans un monde fantastique décide de vivre pleinement.",
            "genres": ["Aventure", "Fantasy"],
            "director": "Rifujin na Magonote",
            "tmdb_id": 97986,
            "poster_path": f"{IMG}/gLkMPjNPXOQCiTCJKaBGHrgXjho.jpg",
        },
        {
            "title": "Vinland Saga",
            "media_type": "anime",
            "year": 2019,
            "episodes": 48,
            "synopsis": "Thorfinn cherche à venger son père dans l'ère des Vikings.",
            "genres": ["Aventure", "Action", "Drame"],
            "director": "Makoto Yukimura",
            "tmdb_id": 87456,
            "poster_path": f"{IMG}/kP1D0s2e0VR3qrAMwkNJsHRiKrE.jpg",
        },
        {
            "title": "Dr. Stone",
            "media_type": "anime",
            "year": 2019,
            "episodes": 35,
            "synopsis": "Un génie scientifique tente de reconstruire la civilisation après une pétrification.",
            "genres": ["Aventure", "Sci-Fi", "Comédie"],
            "director": "Riichiro Inagaki",
            "tmdb_id": 86031,
            "poster_path": f"{IMG}/dLlnzbBX9oFMPBodDjgUgNGKlZN.jpg",
        },
        # Autres animes
        {
            "title": "Attack on Titan",
            "media_type": "anime",
            "year": 2013,
            "episodes": 87,
            "synopsis": "L'humanité lutte pour sa survie contre des titans géants.",
            "genres": ["Action", "Drame", "Fantasy"],
            "director": "Hajime Isayama",
            "tmdb_id": 1429,
            "poster_path": f"{IMG}/hTP1DtLGFamjfu8WqjnuQdP1n4i.jpg",
        },
        {
            "title": "Death Note",
            "media_type": "anime",
            "year": 2006,
            "episodes": 37,
            "synopsis": "Un lycéen trouve un cahier permettant de tuer quiconque dont le nom y est inscrit.",
            "genres": ["Thriller", "Mystère"],
            "director": "Tsugumi Ohba",
            "tmdb_id": 13916,
            "poster_path": f"{IMG}/iigTJJskR1PcjjhJMcNBRMkh7PO.jpg",
        },
        {
            "title": "Steins;Gate",
            "media_type": "anime",
            "year": 2011,
            "episodes": 24,
            "synopsis": "Un scientifique fou découvre accidentellement le voyage dans le temps.",
            "genres": ["Sci-Fi", "Thriller", "Drame"],
            "director": "Jukki Hanada",
            "tmdb_id": 30983,
            "poster_path": f"{IMG}/lxxFdWHMSg65MiBekA02fwka4ym.jpg",
        },
    ]

    medias = {}
    for data in medias_data:
        media, created = Media.get_or_create(
            title=data["title"],
            media_type=data["media_type"],
            year=data["year"],
            defaults={
                "episodes": data["episodes"],
                "synopsis": data["synopsis"],
                "director": data.get("director"),
                "tmdb_id": data.get("tmdb_id"),
                "poster_path": data.get("poster_path"),
            },
        )
        if created:
            genre_objs = [genres[g] for g in data["genres"]]
            media.set_genres(genre_objs)
        else:
            updated = False
            if data.get("director") and not media.director:
                media.director = data["director"]
                updated = True
            if data.get("tmdb_id") and not media.tmdb_id:
                media.tmdb_id = data["tmdb_id"]
                updated = True
            if data.get("poster_path") and not media.poster_path:
                media.poster_path = data["poster_path"]
                updated = True
            if updated:
                media.save()
        medias[data["title"]] = media
    print(f"{len(medias)} médias créés/existants.")

    # ------------------------------------------------------------------
    # Utilisateurs
    # ------------------------------------------------------------------
    def get_or_register(username, email, password, role="user"):
        user = User.get_or_none(User.username == username)
        if not user:
            user = User.register(username, email, password)
            if role != "user":
                user.role = role
                user.save()
        elif user.role != role:
            user.role = role
            user.save()
        return user

    admin = get_or_register("admin", "admin@mediatracker.fr", "admin1234", role="admin")
    marc = get_or_register("marc", "marc@example.com", "marc1234")
    sophie = get_or_register("sophie", "sophie@example.com", "sophie1234")
    kenji = get_or_register("kenji", "kenji@example.com", "kenji1234")
    print(f"Utilisateurs : admin ({admin.friend_code}), marc ({marc.friend_code}), sophie ({sophie.friend_code}), kenji ({kenji.friend_code})")

    # ------------------------------------------------------------------
    # Helper : remplir une watchlist
    # ------------------------------------------------------------------
    def fill_watchlist(user, entries_data):
        """Crée les entrées watchlist pour un utilisateur.

        entries_data : list of (title, status, rating, progress, started, completed)
        """
        for title, status, rating, progress, started, completed in entries_data:
            Watchlist.get_or_create(
                user=user,
                media=medias[title],
                defaults={
                    "status": status,
                    "rating": rating,
                    "progress": progress,
                    "started_at": started,
                    "completed_at": completed,
                },
            )

    def fill_top_global(user, titles):
        for rank, title in enumerate(titles, 1):
            entry = Watchlist.get(
                (Watchlist.user == user) & (Watchlist.media == medias[title])
            )
            if entry.global_rank is None:
                entry.global_rank = rank
                entry.save()

    def fill_top_type(user, titles):
        for rank, title in enumerate(titles, 1):
            entry = Watchlist.get(
                (Watchlist.user == user) & (Watchlist.media == medias[title])
            )
            if entry.type_rank is None:
                entry.type_rank = rank
                entry.save()

    # ------------------------------------------------------------------
    # MARC — Fan de séries d'action
    # ------------------------------------------------------------------
    d = datetime.date
    marc_entries = [
        # Séries (cœur du profil)
        ("24 Heures Chrono", "completed", 8.5, 192, d(2023, 3, 1), d(2023, 8, 15)),
        ("The Boys", "watching", 9, 28, d(2024, 6, 1), None),
        ("Daredevil", "completed", 9.5, 39, d(2023, 9, 1), d(2023, 10, 20)),
        ("Vikings", "completed", 8, 89, d(2023, 11, 1), d(2024, 2, 10)),
        ("Banshee", "completed", 9, 38, d(2024, 3, 1), d(2024, 4, 15)),
        ("Strike Back", "completed", 7.5, 63, d(2024, 5, 1), d(2024, 7, 20)),
        ("Spartacus", "completed", 8.5, 39, d(2024, 8, 1), d(2024, 9, 10)),
        ("Game of Thrones", "completed", 7, 73, d(2022, 12, 1), d(2023, 3, 1)),
        ("Breaking Bad", "completed", 10, 62, d(2022, 6, 1), d(2022, 9, 1)),
        # Quelques films
        ("Inception", "completed", 8, 1, d(2023, 5, 10), d(2023, 5, 10)),
        ("Matrix", "completed", 9, 1, d(2023, 6, 1), d(2023, 6, 1)),
        # Un anime
        ("Attack on Titan", "watching", 7.5, 40, d(2024, 10, 1), None),
    ]
    fill_watchlist(marc, marc_entries)

    # Top global marc
    fill_top_global(marc, [
        "Daredevil", "Breaking Bad", "24 Heures Chrono", "Banshee",
        "Matrix", "The Boys", "Vikings", "Spartacus",
    ])
    # Top séries marc
    fill_top_type(marc, [
        "Daredevil", "Breaking Bad", "24 Heures Chrono", "Banshee",
        "The Boys", "Vikings", "Spartacus", "Strike Back", "Game of Thrones",
    ])
    print("Watchlist et tops de marc créés.")

    # ------------------------------------------------------------------
    # SOPHIE — Fan de films de science-fiction
    # ------------------------------------------------------------------
    sophie_entries = [
        # Films (cœur du profil)
        ("Inception", "completed", 9.5, 1, d(2023, 1, 5), d(2023, 1, 5)),
        ("Interstellar", "completed", 10, 1, d(2023, 2, 14), d(2023, 2, 14)),
        ("Blade Runner 2049", "completed", 9, 1, d(2023, 3, 20), d(2023, 3, 20)),
        ("Matrix", "completed", 8.5, 1, d(2023, 4, 10), d(2023, 4, 10)),
        ("Dune", "completed", 9, 1, d(2023, 5, 1), d(2023, 5, 1)),
        ("Ex Machina", "completed", 8.5, 1, d(2023, 6, 15), d(2023, 6, 15)),
        ("Premier Contact", "completed", 10, 1, d(2023, 7, 8), d(2023, 7, 8)),
        ("Seul sur Mars", "completed", 8, 1, d(2023, 8, 20), d(2023, 8, 20)),
        ("Gravity", "completed", 7.5, 1, d(2023, 9, 5), d(2023, 9, 5)),
        ("Alien", "completed", 8, 1, d(2023, 10, 31), d(2023, 10, 31)),
        # Quelques séries
        ("Breaking Bad", "completed", 9.5, 62, d(2024, 1, 1), d(2024, 3, 15)),
        ("The Boys", "plan_to_watch", None, 0, None, None),
        # Un anime
        ("Steins;Gate", "completed", 9, 24, d(2024, 4, 1), d(2024, 4, 20)),
    ]
    fill_watchlist(sophie, sophie_entries)

    # Top global sophie
    fill_top_global(sophie, [
        "Interstellar", "Premier Contact", "Inception", "Blade Runner 2049",
        "Dune", "Ex Machina", "Breaking Bad", "Steins;Gate", "Alien",
    ])
    # Top films sophie
    fill_top_type(sophie, [
        "Interstellar", "Premier Contact", "Inception", "Blade Runner 2049",
        "Dune", "Ex Machina", "Seul sur Mars", "Alien", "Matrix", "Gravity",
    ])
    print("Watchlist et tops de sophie créés.")

    # ------------------------------------------------------------------
    # KENJI — Fan d'animes d'aventure
    # ------------------------------------------------------------------
    kenji_entries = [
        # Animes (cœur du profil)
        ("One Piece", "watching", 10, 1100, d(2020, 1, 1), None),
        ("Fullmetal Alchemist Brotherhood", "completed", 10, 64, d(2021, 6, 1), d(2021, 7, 15)),
        ("Hunter x Hunter", "completed", 9.5, 148, d(2021, 8, 1), d(2021, 12, 1)),
        ("Made in Abyss", "completed", 9, 25, d(2022, 3, 1), d(2022, 3, 20)),
        ("Mushoku Tensei", "completed", 8.5, 23, d(2022, 5, 1), d(2022, 5, 25)),
        ("Vinland Saga", "completed", 10, 48, d(2022, 7, 1), d(2022, 8, 15)),
        ("Dr. Stone", "completed", 8, 35, d(2022, 9, 1), d(2022, 10, 10)),
        ("Attack on Titan", "completed", 9.5, 87, d(2021, 1, 1), d(2021, 5, 1)),
        ("Death Note", "completed", 8, 37, d(2020, 6, 1), d(2020, 7, 1)),
        # Quelques films
        ("Your Name", "completed", 9, 1, d(2023, 2, 14), d(2023, 2, 14)),
        ("Dune", "completed", 7.5, 1, d(2023, 5, 1), d(2023, 5, 1)),
        # Une série
        ("Vikings", "on_hold", 6.5, 30, d(2023, 8, 1), None),
    ]
    fill_watchlist(kenji, kenji_entries)

    # Top global kenji
    fill_top_global(kenji, [
        "Hunter x Hunter", "Fullmetal Alchemist Brotherhood", "One Piece",
        "Vinland Saga", "Attack on Titan", "Made in Abyss", "Your Name",
        "Dr. Stone", "Death Note",
    ])
    # Top animes kenji
    fill_top_type(kenji, [
        "Hunter x Hunter", "Fullmetal Alchemist Brotherhood", "One Piece",
        "Vinland Saga", "Attack on Titan", "Made in Abyss",
        "Dr. Stone", "Mushoku Tensei", "Death Note",
    ])
    print("Watchlist et tops de kenji créés.")

    # ------------------------------------------------------------------
    # Amitiés (tous amis entre eux)
    # ------------------------------------------------------------------
    pairs = [(marc, sophie), (marc, kenji), (sophie, kenji)]
    for user_a, user_b in pairs:
        existing = Friendship.get_or_none(
            (Friendship.user == user_a) & (Friendship.friend == user_b)
        )
        if not existing:
            Friendship.create(user=user_a, friend=user_b)
            Friendship.create(user=user_b, friend=user_a)
    print("Amitiés créées entre les 3 utilisateurs.")

    # ------------------------------------------------------------------
    # Recommandations croisées
    # ------------------------------------------------------------------
    recos = [
        (marc, sophie, "Daredevil", "La meilleure série d'action, tu vas adorer !"),
        (marc, kenji, "Banshee", "Essaie cette série, c'est intense."),
        (sophie, marc, "Interstellar", "Un chef-d'œuvre, il faut le voir absolument."),
        (sophie, kenji, "Ex Machina", "Si tu aimes la SF, celui-là est incontournable."),
        (kenji, marc, "Vinland Saga", "C'est comme Vikings mais en anime, tu vas kiffer."),
        (kenji, sophie, "Steins;Gate", "Vu que tu aimes la sci-fi, teste cet anime !"),
    ]
    for from_user, to_user, title, message in recos:
        existing = Recommendation.get_or_none(
            (Recommendation.from_user == from_user)
            & (Recommendation.to_user == to_user)
            & (Recommendation.media == medias[title])
        )
        if not existing:
            Recommendation.create(
                from_user=from_user,
                to_user=to_user,
                media=medias[title],
                message=message,
            )
    print("Recommandations croisées créées.")

    # ------------------------------------------------------------------
    # Historique d'activité (données pour le fil d'actualité)
    # ------------------------------------------------------------------
    now = datetime.datetime.now
    td = datetime.timedelta
    activity_data = [
        # Récents (aujourd'hui / hier)
        (marc, "add_to_list", medias["Dune"], "Ajouté à la liste", now() - td(minutes=15)),
        (sophie, "rating", medias["Inception"], "★ 10/10", now() - td(hours=1)),
        (kenji, "progress", medias["One Piece"], "1080/1100 ep.", now() - td(hours=3)),
        (marc, "status_change", medias["The Boys"], "A voir → En cours", now() - td(hours=6)),
        (sophie, "status_change", medias["Interstellar"], "En cours → Terminé", now() - td(hours=10)),
        (kenji, "rating", medias["Vinland Saga"], "★ 10/10", now() - td(hours=14)),

        # Cette semaine
        (marc, "progress", medias["Attack on Titan"], "40/87 ep.", now() - td(days=1)),
        (sophie, "recommendation", medias["Ex Machina"], "Recommandé à kenji", now() - td(days=1, hours=5)),
        (kenji, "add_to_list", medias["Steins;Gate"], "Ajouté à la liste", now() - td(days=2)),
        (marc, "rating", medias["Daredevil"], "★ 10/10", now() - td(days=2, hours=8)),
        (sophie, "status_change", medias["Breaking Bad"], "En cours → Terminé", now() - td(days=3)),
        (kenji, "status_change", medias["Death Note"], "A voir → En cours", now() - td(days=3, hours=12)),
        (marc, "status_change", medias["Banshee"], "En cours → Terminé", now() - td(days=4)),
        (sophie, "add_to_list", medias["The Boys"], "Ajouté à la liste", now() - td(days=4, hours=6)),
        (kenji, "progress", medias["Hunter x Hunter"], "148/148 ep.", now() - td(days=5)),

        # Semaine dernière
        (marc, "remove_from_list", medias["Gravity"], "Retiré de la liste", now() - td(days=6)),
        (sophie, "rating", medias["Blade Runner 2049"], "★ 9/10", now() - td(days=7)),
        (kenji, "recommendation", medias["Fullmetal Alchemist Brotherhood"], "Recommandé à marc", now() - td(days=7, hours=10)),
        (marc, "progress", medias["Vikings"], "89/89 ep.", now() - td(days=8)),
        (sophie, "add_to_list", medias["Dune"], "Ajouté à la liste", now() - td(days=9)),
        (kenji, "rating", medias["Made in Abyss"], "★ 9/10", now() - td(days=9, hours=5)),
        (marc, "status_change", medias["Strike Back"], "En cours → Terminé", now() - td(days=10)),
        (sophie, "progress", medias["Steins;Gate"], "24/24 ep.", now() - td(days=11)),
        (kenji, "status_change", medias["Mushoku Tensei"], "En cours → Terminé", now() - td(days=12)),
        (marc, "rating", medias["24 Heures Chrono"], "★ 9/10", now() - td(days=14)),
    ]
    for user_ref, event_type, media_ref, details, created in activity_data:
        ActivityLog.get_or_create(
            user=user_ref,
            event_type=event_type,
            media=media_ref,
            details=details,
            defaults={"created_at": created},
        )
    print("Historique d'activité créé.")

    # ------------------------------------------------------------------
    # Saisons pour séries et animes
    # ------------------------------------------------------------------
    seasons_data = {
        "Breaking Bad": [
            (1, "Saison 1", 7), (2, "Saison 2", 13), (3, "Saison 3", 13),
            (4, "Saison 4", 13), (5, "Saison 5", 16),
        ],
        "Game of Thrones": [
            (1, "Saison 1", 10), (2, "Saison 2", 10), (3, "Saison 3", 10),
            (4, "Saison 4", 10), (5, "Saison 5", 10), (6, "Saison 6", 10),
            (7, "Saison 7", 7), (8, "Saison 8", 6),
        ],
        "The Boys": [
            (1, "Saison 1", 8), (2, "Saison 2", 8), (3, "Saison 3", 8),
            (4, "Saison 4", 8),
        ],
        "Daredevil": [
            (1, "Saison 1", 13), (2, "Saison 2", 13), (3, "Saison 3", 13),
        ],
        "Vikings": [
            (1, "Saison 1", 9), (2, "Saison 2", 10), (3, "Saison 3", 10),
            (4, "Saison 4", 20), (5, "Saison 5", 20), (6, "Saison 6", 20),
        ],
        "Banshee": [
            (1, "Saison 1", 10), (2, "Saison 2", 10), (3, "Saison 3", 10),
            (4, "Saison 4", 8),
        ],
        "Spartacus": [
            (1, "Blood and Sand", 13), (2, "Vengeance", 10),
            (3, "War of the Damned", 10), (4, "Gods of the Arena", 6),
        ],
        "24 Heures Chrono": [
            (1, "Saison 1", 24), (2, "Saison 2", 24), (3, "Saison 3", 24),
            (4, "Saison 4", 24), (5, "Saison 5", 24), (6, "Saison 6", 24),
            (7, "Saison 7", 24), (8, "Saison 8", 24),
        ],
        "Strike Back": [
            (1, "Saison 1", 6), (2, "Saison 2", 10), (3, "Saison 3", 10),
            (4, "Saison 4", 10), (5, "Saison 5", 10), (6, "Saison 6", 10),
            (7, "Saison 7", 7),
        ],
        "Attack on Titan": [
            (1, "Saison 1", 25), (2, "Saison 2", 12), (3, "Saison 3", 22),
            (4, "The Final Season", 28),
        ],
        "One Piece": [
            (1, "East Blue", 61), (2, "Alabasta", 76), (3, "Skypiea", 52),
            (4, "Water 7", 35), (5, "Enies Lobby", 56), (6, "Thriller Bark", 48),
            (7, "Sabaody", 26), (8, "Marineford", 58), (9, "Fishman Island", 58),
            (10, "Dressrosa", 118), (11, "Whole Cake Island", 95),
            (12, "Wano", 197), (13, "Egghead", 220),
        ],
        "Vinland Saga": [
            (1, "Saison 1", 24), (2, "Saison 2", 24),
        ],
        "Fullmetal Alchemist Brotherhood": [
            (1, "Saison 1", 64),
        ],
        "Hunter x Hunter": [
            (1, "Saison 1", 148),
        ],
        "Death Note": [
            (1, "Saison 1", 37),
        ],
        "Steins;Gate": [
            (1, "Saison 1", 24),
        ],
        "Made in Abyss": [
            (1, "Saison 1", 13), (2, "Saison 2", 12),
        ],
        "Mushoku Tensei": [
            (1, "Saison 1", 11), (2, "Saison 2", 12),
        ],
        "Dr. Stone": [
            (1, "Saison 1", 24), (2, "Saison 2", 11),
        ],
    }

    all_seasons = {}
    for title, season_list in seasons_data.items():
        if title not in medias:
            continue
        media = medias[title]
        for season_num, season_title, ep_count in season_list:
            season, _ = Season.get_or_create(
                media=media,
                season_number=season_num,
                defaults={"title": season_title, "episode_count": ep_count},
            )
            all_seasons[(title, season_num)] = season
    print(f"Saisons créées pour {len(seasons_data)} médias.")

    # ------------------------------------------------------------------
    # WatchlistSeason — Progression par saison pour les entrées complétées
    # ------------------------------------------------------------------
    def fill_season_progress(user, title):
        """Remplit la progression par saison pour une entrée completed."""
        entry = Watchlist.get_or_none(
            (Watchlist.user == user) & (Watchlist.media == medias[title])
        )
        if not entry:
            return
        for (t, snum), season in all_seasons.items():
            if t != title:
                continue
            progress = season.episode_count if entry.status == "completed" else 0
            WatchlistSeason.get_or_create(
                watchlist_entry=entry,
                season=season,
                defaults={"progress": progress},
            )

    # Marc — séries complétées
    for title in ["24 Heures Chrono", "Daredevil", "Vikings", "Banshee",
                   "Strike Back", "Spartacus", "Game of Thrones", "Breaking Bad"]:
        fill_season_progress(marc, title)
    # Sophie — séries complétées
    for title in ["Breaking Bad", "Steins;Gate"]:
        fill_season_progress(sophie, title)
    # Kenji — animes complétés
    for title in ["Fullmetal Alchemist Brotherhood", "Hunter x Hunter", "Made in Abyss",
                   "Mushoku Tensei", "Vinland Saga", "Dr. Stone", "Attack on Titan", "Death Note"]:
        fill_season_progress(kenji, title)

    # Marc regarde Attack on Titan — progression partielle
    marc_aot = Watchlist.get_or_none(
        (Watchlist.user == marc) & (Watchlist.media == medias["Attack on Titan"])
    )
    if marc_aot:
        for (t, snum), season in all_seasons.items():
            if t != "Attack on Titan":
                continue
            if snum <= 2:
                progress = season.episode_count
            elif snum == 3:
                progress = 3
            else:
                progress = 0
            WatchlistSeason.get_or_create(
                watchlist_entry=marc_aot, season=season,
                defaults={"progress": progress},
            )

    print("Progression par saison créée.")

    db.close()
    print("\nSeeding terminé avec succès !")


if __name__ == "__main__":
    seed()
