"""Tests pytest avec base SQLite en mémoire."""

import datetime
import json
from unittest.mock import patch, MagicMock

import jwt as pyjwt
import pytest
from peewee import SqliteDatabase

from models import (
    User,
    Media,
    Genre,
    MediaGenre,
    Watchlist,
    Friendship,
    Recommendation,
    ActivityLog,
    Season,
    ALL_MODELS,
)


def auth_header(user):
    """Génère un header Authorization JWT pour un utilisateur."""
    from api.auth import encode_token
    token = encode_token(user.id, user.token_version)
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ===================================================================
# User
# ===================================================================

class TestUser:
    def test_register(self):
        user = User.register("testuser", "test@example.com", "password123")
        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert User.check_password("password123", user.password)

    def test_friend_code_auto_generated(self):
        user = User.register("codetest", "code@example.com", "pass")
        assert user.friend_code is not None
        assert len(user.friend_code) == 9
        assert user.friend_code[4] == "-"

    def test_authenticate_success(self):
        User.register("auth_user", "auth@example.com", "mypassword")
        user = User.authenticate("auth_user", "mypassword")
        assert user is not None
        assert user.username == "auth_user"

    def test_authenticate_wrong_password(self):
        User.register("auth_user2", "auth2@example.com", "correct")
        user = User.authenticate("auth_user2", "wrong")
        assert user is None

    def test_authenticate_nonexistent_user(self):
        user = User.authenticate("nobody", "password")
        assert user is None

    def test_username_unique(self):
        User.register("unique", "u1@example.com", "pass")
        with pytest.raises(Exception):
            User.register("unique", "u2@example.com", "pass")

    def test_email_unique(self):
        User.register("user_a", "same@example.com", "pass")
        with pytest.raises(Exception):
            User.register("user_b", "same@example.com", "pass")


# ===================================================================
# Media
# ===================================================================

class TestMedia:
    def test_create_media(self):
        media = Media.create(title="Test Film", media_type="movie", year=2020, episodes=1)
        assert media.id is not None
        assert str(media) == "Test Film (Film, 2020)"

    def test_search_by_title(self):
        Media.create(title="Inception", media_type="movie", year=2010)
        Media.create(title="Interstellar", media_type="movie", year=2014)
        results = list(Media.search(title="ince"))
        assert len(results) == 1
        assert results[0].title == "Inception"

    def test_search_by_type(self):
        Media.create(title="Film A", media_type="movie", year=2020)
        Media.create(title="Anime A", media_type="anime", year=2020)
        results = list(Media.search(media_type="anime"))
        assert len(results) == 1

    def test_search_by_genre(self):
        media = Media.create(title="Action Movie", media_type="movie", year=2020)
        genre = Genre.create(name="Action")
        MediaGenre.create(media=media, genre=genre)
        Media.create(title="Comedy Movie", media_type="movie", year=2020)
        results = list(Media.search(genre="Action"))
        assert len(results) == 1
        assert results[0].title == "Action Movie"

    def test_search_by_year(self):
        Media.create(title="Old", media_type="movie", year=2000)
        Media.create(title="New", media_type="movie", year=2023)
        results = list(Media.search(year=2023))
        assert len(results) == 1
        assert results[0].title == "New"

    def test_unique_title_type_year(self):
        Media.create(title="Dupe", media_type="movie", year=2020)
        with pytest.raises(Exception):
            Media.create(title="Dupe", media_type="movie", year=2020)

    def test_set_and_get_genres(self):
        media = Media.create(title="Multi Genre", media_type="movie", year=2020)
        g1 = Genre.create(name="Sci-Fi")
        g2 = Genre.create(name="Thriller")
        media.set_genres([g1, g2])
        genres = list(media.get_genres())
        genre_names = {g.name for g in genres}
        assert genre_names == {"Sci-Fi", "Thriller"}

    def test_set_genres_replaces(self):
        media = Media.create(title="Replace", media_type="movie", year=2021)
        g1 = Genre.create(name="Drama")
        g2 = Genre.create(name="Horror")
        media.set_genres([g1])
        media.set_genres([g2])
        genres = list(media.get_genres())
        assert len(genres) == 1
        assert genres[0].name == "Horror"

    def test_average_rating(self):
        media = Media.create(title="Rated", media_type="movie", year=2020)
        u1 = User.register("rater1", "r1@example.com", "pass")
        u2 = User.register("rater2", "r2@example.com", "pass")
        Watchlist.create(user=u1, media=media, rating=8)
        Watchlist.create(user=u2, media=media, rating=6)
        assert media.get_average_rating() == 7.0

    def test_average_rating_none(self):
        media = Media.create(title="Unrated", media_type="movie", year=2020)
        assert media.get_average_rating() is None

    def test_delete_media(self):
        """Le soft-delete cascade marque le média et ses dépendances comme supprimés"""
        # Crée un média avec genre et watchlist
        media = Media.create(title="ToDelete", media_type="movie", year=2020)
        user = User.register("deltest", "del@test.com", "pass12345")
        genre = Genre.create(name="TestGenre")
        MediaGenre.create(media=media, genre=genre)
        entry = Watchlist.create(user=user, media=media, status="completed")

        mid = media.id
        media.soft_delete_cascade()

        # Le média doit être marqué comme supprimé, pas effacé
        m = Media.get_by_id(mid)
        assert m.is_deleted == True
        # La watchlist associée doit aussi être supprimée
        assert Watchlist.get_or_none((Watchlist.media == media) & (Watchlist.user == user)).is_deleted == True


# ===================================================================
# Genre
# ===================================================================

class TestGenre:
    def test_create_genre(self):
        genre = Genre.create(name="Fantasy")
        assert str(genre) == "Fantasy"

    def test_unique_genre(self):
        Genre.create(name="Unique")
        with pytest.raises(Exception):
            Genre.create(name="Unique")

    def test_genre_media_m2m(self):
        genre = Genre.create(name="Romance")
        m1 = Media.create(title="M1", media_type="movie", year=2020)
        m2 = Media.create(title="M2", media_type="movie", year=2021)
        MediaGenre.create(media=m1, genre=genre)
        MediaGenre.create(media=m2, genre=genre)
        medias = (
            Media.select()
            .join(MediaGenre)
            .where(MediaGenre.genre == genre)
        )
        assert len(list(medias)) == 2


# ===================================================================
# Watchlist
# ===================================================================

class TestWatchlist:
    def _make_user_media(self):
        user = User.register("wl_user", "wl@example.com", "pass")
        media = Media.create(title="WL Media", media_type="anime", year=2020, episodes=24)
        return user, media

    def test_add_to_watchlist(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        assert entry.status == "plan_to_watch"
        assert entry.progress == 0

    def test_update_status_watching_sets_started_at(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.update_status("watching")
        assert entry.started_at == datetime.date.today()
        assert entry.status == "watching"

    def test_update_status_completed_sets_completed_at(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.update_status("completed")
        assert entry.completed_at == datetime.date.today()
        assert entry.started_at == datetime.date.today()

    def test_started_at_not_overwritten(self):
        user, media = self._make_user_media()
        past_date = datetime.date(2023, 1, 1)
        entry = Watchlist.create(user=user, media=media, started_at=past_date)
        entry.update_status("watching")
        assert entry.started_at == past_date

    def test_rating_validation(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.rating = 11
        with pytest.raises(ValueError):
            entry.save()

    def test_rating_valid(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.rating = 8
        entry.save()
        reloaded = Watchlist.get_by_id(entry.id)
        assert reloaded.rating == 8

    def test_rating_boundary_low(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.rating = 0
        with pytest.raises(ValueError):
            entry.save()

    def test_progress_update(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        entry.progress = 12
        entry.save()
        assert Watchlist.get_by_id(entry.id).progress == 12

    def test_invalid_status(self):
        user, media = self._make_user_media()
        entry = Watchlist.create(user=user, media=media)
        with pytest.raises(ValueError):
            entry.update_status("invalid_status")


# ===================================================================
# Tops
# ===================================================================

class TestTops:
    def _setup_entries(self):
        user = User.register("top_user", "top@example.com", "pass")
        medias = []
        for i in range(5):
            m = Media.create(title=f"Top Media {i}", media_type="anime", year=2020 + i)
            medias.append(m)
        entries = []
        for m in medias:
            e = Watchlist.create(user=user, media=m)
            entries.append(e)
        return user, entries

    def test_set_global_rank(self):
        user, entries = self._setup_entries()
        entries[0].set_global_rank(1)
        reloaded = Watchlist.get_by_id(entries[0].id)
        assert reloaded.global_rank == 1

    def test_global_rank_shift(self):
        user, entries = self._setup_entries()
        entries[0].set_global_rank(1)
        entries[1].set_global_rank(1)  # Devrait pousser entries[0] en 2
        e0 = Watchlist.get_by_id(entries[0].id)
        e1 = Watchlist.get_by_id(entries[1].id)
        assert e1.global_rank == 1
        assert e0.global_rank == 2

    def test_remove_global_rank_fills_gap(self):
        user, entries = self._setup_entries()
        entries[0].set_global_rank(1)
        entries[1].set_global_rank(2)
        entries[2].set_global_rank(3)
        entries[0].remove_global_rank()
        e1 = Watchlist.get_by_id(entries[1].id)
        e2 = Watchlist.get_by_id(entries[2].id)
        assert e1.global_rank == 1
        assert e2.global_rank == 2

    def test_global_rank_limit_15(self):
        user = User.register("limit_user", "limit@example.com", "pass")
        entries = []
        for i in range(16):
            m = Media.create(title=f"Limit {i}", media_type="movie", year=2020)
            e = Watchlist.create(user=user, media=m)
            entries.append(e)
        for i in range(15):
            entries[i].set_global_rank(i + 1)
        with pytest.raises(ValueError):
            entries[15].set_global_rank(16)

    def test_type_rank_set(self):
        user, entries = self._setup_entries()
        entries[0].set_type_rank(1)
        reloaded = Watchlist.get_by_id(entries[0].id)
        assert reloaded.type_rank == 1

    def test_type_rank_shift(self):
        user, entries = self._setup_entries()
        entries[0].set_type_rank(1)
        entries[1].set_type_rank(1)
        e0 = Watchlist.get_by_id(entries[0].id)
        e1 = Watchlist.get_by_id(entries[1].id)
        assert e1.type_rank == 1
        assert e0.type_rank == 2

    def test_remove_type_rank(self):
        user, entries = self._setup_entries()
        entries[0].set_type_rank(1)
        entries[1].set_type_rank(2)
        entries[0].remove_type_rank()
        e1 = Watchlist.get_by_id(entries[1].id)
        assert e1.type_rank == 1

    def test_type_rank_limit_10(self):
        user = User.register("type_limit", "tl@example.com", "pass")
        entries = []
        for i in range(11):
            m = Media.create(title=f"TypeLimit {i}", media_type="anime", year=2020)
            e = Watchlist.create(user=user, media=m)
            entries.append(e)
        for i in range(10):
            entries[i].set_type_rank(i + 1)
        with pytest.raises(ValueError):
            entries[10].set_type_rank(11)

    def test_get_top_global(self):
        user, entries = self._setup_entries()
        entries[2].set_global_rank(1)
        entries[0].set_global_rank(2)
        top = list(user.get_top_global())
        assert len(top) == 2
        assert top[0].id == entries[2].id
        assert top[1].id == entries[0].id

    def test_get_top_by_type(self):
        user = User.register("type_top", "tt@example.com", "pass")
        anime = Media.create(title="Anime1", media_type="anime", year=2020)
        movie = Media.create(title="Movie1", media_type="movie", year=2020)
        e_anime = Watchlist.create(user=user, media=anime)
        e_movie = Watchlist.create(user=user, media=movie)
        e_anime.set_type_rank(1)
        e_movie.set_type_rank(1)
        top_anime = list(user.get_top_by_type("anime"))
        assert len(top_anime) == 1
        assert top_anime[0].media.title == "Anime1"


# ===================================================================
# Amis
# ===================================================================

class TestFriendship:
    def test_add_friend(self):
        u1 = User.register("friend1", "f1@example.com", "pass")
        u2 = User.register("friend2", "f2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        friends = list(u1.get_friends())
        assert len(friends) == 1
        assert friends[0].username == "friend2"

    def test_bidirectional(self):
        u1 = User.register("bi1", "bi1@example.com", "pass")
        u2 = User.register("bi2", "bi2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        assert len(list(u1.get_friends())) == 1
        assert len(list(u2.get_friends())) == 1

    def test_remove_friend_bidirectional(self):
        u1 = User.register("rm1", "rm1@example.com", "pass")
        u2 = User.register("rm2", "rm2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        u1.remove_friend(u2)
        assert len(list(u1.get_friends())) == 0
        assert len(list(u2.get_friends())) == 0

    def test_invalid_friend_code(self):
        u1 = User.register("inv1", "inv@example.com", "pass")
        with pytest.raises(ValueError, match="Code ami invalide"):
            u1.add_friend("ZZZZ-ZZZZ")

    def test_add_self(self):
        u1 = User.register("self1", "self@example.com", "pass")
        with pytest.raises(ValueError, match="vous-même"):
            u1.add_friend(u1.friend_code)

    def test_duplicate_friend(self):
        u1 = User.register("dup1", "dup1@example.com", "pass")
        u2 = User.register("dup2", "dup2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        with pytest.raises(ValueError, match="déjà votre ami"):
            u1.add_friend(u2.friend_code)


# ===================================================================
# Recommandations
# ===================================================================

class TestRecommendation:
    def test_create_recommendation(self):
        u1 = User.register("rec1", "rec1@example.com", "pass")
        u2 = User.register("rec2", "rec2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        media = Media.create(title="RecMedia", media_type="movie", year=2020)
        reco = u1.recommend_to(u2, media, "À voir absolument !")
        assert reco.id is not None
        assert reco.message == "À voir absolument !"

    def test_unique_recommendation(self):
        u1 = User.register("uniq1", "uniq1@example.com", "pass")
        u2 = User.register("uniq2", "uniq2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        media = Media.create(title="UniqMedia", media_type="movie", year=2020)
        u1.recommend_to(u2, media)
        with pytest.raises(ValueError, match="déjà recommandé"):
            u1.recommend_to(u2, media)

    def test_only_friends_can_recommend(self):
        u1 = User.register("nof1", "nof1@example.com", "pass")
        u2 = User.register("nof2", "nof2@example.com", "pass")
        media = Media.create(title="NoFriend", media_type="movie", year=2020)
        with pytest.raises(ValueError, match="amis"):
            u1.recommend_to(u2, media)

    def test_get_received_recommendations(self):
        u1 = User.register("gr1", "gr1@example.com", "pass")
        u2 = User.register("gr2", "gr2@example.com", "pass")
        u1.add_friend(u2.friend_code)
        m1 = Media.create(title="Rec1", media_type="movie", year=2020)
        m2 = Media.create(title="Rec2", media_type="anime", year=2021)
        u1.recommend_to(u2, m1)
        u1.recommend_to(u2, m2, "Trop bien")
        recos = list(u2.get_received_recommendations())
        assert len(recos) == 2


# ===================================================================
# Stats
# ===================================================================

class TestStats:
    def test_stats_totals(self):
        user = User.register("stat_user", "stat@example.com", "pass")
        m1 = Media.create(title="SM1", media_type="movie", year=2020)
        m2 = Media.create(title="SM2", media_type="series", year=2020, episodes=10)
        m3 = Media.create(title="SM3", media_type="anime", year=2020, episodes=24)
        Watchlist.create(user=user, media=m1, status="completed", rating=8, progress=1)
        Watchlist.create(user=user, media=m2, status="watching", rating=7, progress=5)
        Watchlist.create(user=user, media=m3, status="watching", rating=9, progress=12)

        stats = user.get_stats()
        assert stats["total_movies"] == 1
        assert stats["total_series"] == 1
        assert stats["total_animes"] == 1
        assert stats["total_episodes"] == 18  # 1 + 5 + 12

    def test_stats_averages(self):
        user = User.register("avg_user", "avg@example.com", "pass")
        m1 = Media.create(title="AM1", media_type="movie", year=2020)
        m2 = Media.create(title="AM2", media_type="movie", year=2021)
        Watchlist.create(user=user, media=m1, rating=8)
        Watchlist.create(user=user, media=m2, rating=6)
        stats = user.get_stats()
        assert stats["avg_rating"] == 7.0
        assert stats["avg_rating_movie"] == 7.0

    def test_stats_by_genre(self):
        user = User.register("genre_stat", "gs@example.com", "pass")
        genre = Genre.create(name="TestGenre")
        m1 = Media.create(title="GM1", media_type="movie", year=2020)
        MediaGenre.create(media=m1, genre=genre)
        Watchlist.create(user=user, media=m1, rating=9)
        stats = user.get_stats()
        assert "TestGenre" in stats["avg_by_genre"]
        assert stats["avg_by_genre"]["TestGenre"] == 9.0

    def test_stats_status_distribution(self):
        user = User.register("dist_user", "dist@example.com", "pass")
        m1 = Media.create(title="DM1", media_type="movie", year=2020)
        m2 = Media.create(title="DM2", media_type="movie", year=2021)
        m3 = Media.create(title="DM3", media_type="movie", year=2022)
        Watchlist.create(user=user, media=m1, status="completed")
        Watchlist.create(user=user, media=m2, status="completed")
        Watchlist.create(user=user, media=m3, status="watching")
        stats = user.get_stats()
        assert stats["status_distribution"]["Terminé"] == 2
        assert stats["status_distribution"]["En cours"] == 1

    def test_stats_empty(self):
        user = User.register("empty_stat", "empty@example.com", "pass")
        stats = user.get_stats()
        assert stats["total_movies"] == 0
        assert stats["avg_rating"] is None


# ===================================================================
# HTTP Auth (C3)
# ===================================================================

class TestHTTPAuth:
    def test_login_success(self, client):
        User.register("httpuser", "http@example.com", "password123")
        resp = client.post("/api/v1/auth/login", json={
            "username": "httpuser",
            "password": "password123",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["username"] == "httpuser"

    def test_login_invalid_credentials(self, client):
        User.register("httpuser2", "http2@example.com", "password123")
        resp = client.post("/api/v1/auth/login", json={
            "username": "httpuser2",
            "password": "wrongpassword",
        })
        assert resp.status_code == 401
        data = resp.get_json()
        assert "error" in data

    def test_login_missing_fields(self, client):
        resp = client.post("/api/v1/auth/login", json={
            "password": "password123",
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_register_success(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password123",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["username"] == "newuser"

    def test_register_duplicate(self, client):
        User.register("duphttp", "duphttp@example.com", "password123")
        resp = client.post("/api/v1/auth/register", json={
            "username": "duphttp",
            "email": "other@example.com",
            "password": "password123",
        })
        assert resp.status_code == 409
        data = resp.get_json()
        assert "error" in data

    def test_register_invalid_email(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "username": "bademail",
            "email": "not-an-email",
            "password": "password123",
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "Email invalide" in data["error"]

    def test_protected_route_no_token(self, client):
        resp = client.get("/api/v1/media")
        assert resp.status_code == 401
        data = resp.get_json()
        assert "error" in data

    def test_protected_route_invalid_token(self, client):
        resp = client.get("/api/v1/media", headers={
            "Authorization": "Bearer token_bidon_invalide",
        })
        assert resp.status_code == 401
        data = resp.get_json()
        assert "error" in data

    def test_refresh_token(self, client):
        user = User.register("refreshuser", "refresh@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/auth/refresh", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "token" in data


# ===================================================================
# Soft Delete (C4)
# ===================================================================

class TestSoftDelete:
    def test_soft_delete_user(self):
        user = User.register("sduser", "sd@example.com", "password123")
        user_id = user.id
        user.soft_delete()
        assert user.is_deleted is True
        # L'objet existe encore en base
        reloaded = User.get_or_none(User.id == user_id)
        assert reloaded is not None
        assert reloaded.is_deleted is True

    def test_soft_delete_cascade_user(self):
        user = User.register("cascuser", "casc@example.com", "password123")
        friend = User.register("cascfriend", "cascf@example.com", "password123")
        media = Media.create(title="CascMedia", media_type="movie", year=2020)
        # Watchlist
        wl = Watchlist.create(user=user, media=media)
        # Friendship
        user.add_friend(friend.friend_code)
        # Recommendation
        reco = user.recommend_to(friend, media, "super")
        # Activity log
        activity = ActivityLog.log(user, "add_to_list", media=media)

        user.soft_delete_cascade()

        assert User.get_by_id(user.id).is_deleted is True
        assert Watchlist.get_by_id(wl.id).is_deleted is True
        # Les deux sens de la friendship sont soft-deleted
        for f in Friendship.select().where(
            (Friendship.user == user) | (Friendship.friend == user)
        ):
            assert f.is_deleted is True
        assert Recommendation.get_by_id(reco.id).is_deleted is True
        assert ActivityLog.get_by_id(activity.id).is_deleted is True

    def test_active_filter(self):
        user = User.register("activeuser", "active@example.com", "password123")
        user.soft_delete()
        active_users = list(User.active())
        assert all(u.id != user.id for u in active_users)

    def test_soft_delete_media(self):
        media = Media.create(title="SDMedia", media_type="movie", year=2020)
        genre = Genre.create(name="SDGenre")
        MediaGenre.create(media=media, genre=genre)
        media.soft_delete_cascade()
        assert Media.get_by_id(media.id).is_deleted is True
        mg_entries = list(MediaGenre.select().where(MediaGenre.media == media))
        assert len(mg_entries) > 0
        for mg in mg_entries:
            assert mg.is_deleted is True


# ===================================================================
# JWT (C5)
# ===================================================================

class TestJWT:
    def test_encode_decode_token(self):
        from api.auth import encode_token, decode_token
        user = User.register("jwtuser", "jwt@example.com", "password123")
        token = encode_token(user.id, user.token_version)
        payload = decode_token(token)
        assert payload is not None
        assert payload["user_id"] == user.id
        assert payload["token_version"] == user.token_version

    def test_expired_token(self):
        from api.auth import decode_token
        from api.config import Config
        now = datetime.datetime.now(datetime.timezone.utc)
        payload = {
            "user_id": 999,
            "token_version": 0,
            "exp": now - datetime.timedelta(hours=1),
            "iat": now - datetime.timedelta(hours=2),
        }
        token = pyjwt.encode(payload, Config.SECRET_KEY, algorithm="HS256")
        result = decode_token(token)
        assert result is None

    def test_token_version_mismatch(self, client):
        user = User.register("vermis", "ver@example.com", "password123")
        from api.auth import encode_token
        old_token = encode_token(user.id, user.token_version)
        # Simuler un changement de mot de passe qui incrémente token_version
        user.token_version += 1
        user.save()
        resp = client.get("/api/v1/media", headers={
            "Authorization": f"Bearer {old_token}",
            "Content-Type": "application/json",
        })
        assert resp.status_code == 401
        data = resp.get_json()
        assert "Session expirée" in data["error"]

    def test_deleted_user_token(self, client):
        user = User.register("deltoken", "deltoken@example.com", "password123")
        from api.auth import encode_token
        token = encode_token(user.id, user.token_version)
        user.soft_delete()
        resp = client.get("/api/v1/media", headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        })
        assert resp.status_code == 401
        data = resp.get_json()
        assert "Utilisateur introuvable" in data["error"]


# ===================================================================
# Admin Role
# ===================================================================

class TestAdminRole:
    def test_user_default_role(self):
        user = User.register("defrole", "def@example.com", "password123")
        assert user.role == "user"

    def test_admin_role(self):
        user = User.register("admrole", "adm@example.com", "password123")
        user.role = "admin"
        user.save()
        reloaded = User.get_by_id(user.id)
        assert reloaded.is_admin is True

    def test_admin_required_as_user(self, client):
        user = User.register("normuser", "norm@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/admin/users", headers=headers)
        assert resp.status_code == 403
        data = resp.get_json()
        assert "Accès réservé aux administrateurs" in data["error"]

    def test_admin_required_as_admin(self, client):
        admin = User.register("adminuser", "admin@example.com", "password123")
        admin.role = "admin"
        admin.save()
        headers = auth_header(admin)
        resp = client.get("/api/v1/admin/users", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "results" in data

    def test_admin_users_list(self, client):
        admin = User.register("listadmin", "ladm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        headers = auth_header(admin)
        resp = client.get("/api/v1/admin/users", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "results" in data
        assert "pagination" in data

    def test_admin_users_list_as_user(self, client):
        user = User.register("listuser", "luser@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/admin/users", headers=headers)
        assert resp.status_code == 403

    def test_admin_change_role(self, client):
        admin = User.register("roleadmin", "radm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        target = User.register("roletarget", "rtgt@example.com", "password123")
        headers = auth_header(admin)
        resp = client.patch(f"/api/v1/admin/users/{target.id}/role", headers=headers, json={
            "role": "admin",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["user"]["role"] == "admin"

    def test_admin_delete_user(self, client):
        admin = User.register("deladmin", "dadm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        target = User.register("deltarget", "dtgt@example.com", "password123")
        headers = auth_header(admin)
        resp = client.delete(f"/api/v1/admin/users/{target.id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "supprimé" in data["message"]
        # Vérifier que l'utilisateur est bien soft-deleted
        assert User.get_by_id(target.id).is_deleted is True

    def test_admin_cannot_self_delete(self, client):
        admin = User.register("selfdeladm", "selfadm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        headers = auth_header(admin)
        resp = client.delete(f"/api/v1/admin/users/{admin.id}", headers=headers)
        assert resp.status_code == 403
        data = resp.get_json()
        assert "votre propre compte" in data["error"]


# ===================================================================
# TMDB get_or_create_from_tmdb
# ===================================================================

MOCK_MOVIE_DETAILS = {
    "tmdb_id": 550,
    "title": "Fight Club",
    "media_type": "movie",
    "type_label": "Film",
    "year": 1999,
    "episodes": 1,
    "synopsis": "Un homme souffrant d'insomnie...",
    "poster_path": "https://image.tmdb.org/t/p/w500/poster.jpg",
    "vote_average": 8.4,
    "genre_names": ["Drame", "Thriller"],
    "original_title": "Fight Club",
    "director": "David Fincher",
}

MOCK_TV_DETAILS = {
    "tmdb_id": 1399,
    "title": "Breaking Bad",
    "media_type": "series",
    "type_label": "Série",
    "year": 2008,
    "episodes": 62,
    "synopsis": "Un professeur de chimie...",
    "poster_path": "https://image.tmdb.org/t/p/w500/bb.jpg",
    "vote_average": 8.9,
    "genre_names": ["Drame", "Crime"],
    "original_title": "Breaking Bad",
    "director": "Vince Gilligan",
    "seasons": [
        {"season_number": 1, "title": "Saison 1", "episode_count": 7},
        {"season_number": 2, "title": "Saison 2", "episode_count": 13},
    ],
}


class TestTmdbGetOrCreate:
    @patch("api.tmdb.get_movie_details", return_value=MOCK_MOVIE_DETAILS)
    def test_create_movie(self, mock_details):
        from api.tmdb import get_or_create_from_tmdb
        media = get_or_create_from_tmdb(550, "movie")
        assert media.title == "Fight Club"
        assert media.tmdb_id == 550
        assert media.media_type == "movie"
        assert media.director == "David Fincher"
        # Genres créés
        genres = [g.name for g in media.get_genres()]
        assert "Drame" in genres
        assert "Thriller" in genres

    @patch("api.tmdb.get_tv_details", return_value=MOCK_TV_DETAILS)
    def test_create_tv_with_seasons(self, mock_details):
        from api.tmdb import get_or_create_from_tmdb
        media = get_or_create_from_tmdb(1399, "tv")
        assert media.title == "Breaking Bad"
        assert media.tmdb_id == 1399
        assert media.media_type == "series"
        # Saisons créées
        seasons = list(media.get_seasons())
        assert len(seasons) == 2
        assert seasons[0].season_number == 1
        assert seasons[0].episode_count == 7

    @patch("api.tmdb.get_movie_details", return_value=MOCK_MOVIE_DETAILS)
    def test_existing_returns_same(self, mock_details):
        from api.tmdb import get_or_create_from_tmdb
        media1 = get_or_create_from_tmdb(550, "movie")
        media2 = get_or_create_from_tmdb(550, "movie")
        assert media1.id == media2.id
        # L'API TMDB ne devrait être appelée qu'une seule fois
        assert mock_details.call_count == 1

    @patch("api.tmdb.get_movie_details", return_value=MOCK_MOVIE_DETAILS)
    def test_soft_deleted_restored(self, mock_details):
        from api.tmdb import get_or_create_from_tmdb
        media = get_or_create_from_tmdb(550, "movie")
        media.is_deleted = True
        media.save()
        # Deuxième appel devrait restaurer
        media2 = get_or_create_from_tmdb(550, "movie")
        assert media2.id == media.id
        assert media2.is_deleted is False


class TestWatchlistTmdb:
    @patch("api.tmdb.get_movie_details", return_value=MOCK_MOVIE_DETAILS)
    def test_add_to_watchlist_via_tmdb(self, mock_details, client):
        user = User.register("wltmdb", "wltmdb@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/watchlist", headers=headers, json={
            "tmdb_id": 550,
            "media_type": "movie",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["entry"]["media"]["tmdb_id"] == 550
        assert data["entry"]["media"]["title"] == "Fight Club"

    def test_add_to_watchlist_via_media_id(self, client):
        """Rétro-compatibilité : on peut toujours utiliser media_id."""
        user = User.register("wllegacy", "wllegacy@example.com", "password123")
        media = Media.create(title="Legacy Film", media_type="movie", year=2020)
        headers = auth_header(user)
        resp = client.post("/api/v1/watchlist", headers=headers, json={
            "media_id": media.id,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["entry"]["media"]["title"] == "Legacy Film"

    def test_watchlist_tmdb_ids(self, client):
        user = User.register("tmdbids", "tmdbids@example.com", "password123")
        media = Media.create(title="TMDB Film", media_type="movie", year=2020, tmdb_id=12345)
        Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.get("/api/v1/watchlist/tmdb-ids", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert 12345 in data["tmdb_ids"]


# ===================================================================
# Ownership (tests de contrôle d'accès sur la watchlist)
# ===================================================================

class TestOwnership:
    """Tests de vérification d'ownership des entrées watchlist."""

    def _create_user_with_entry(self, username, email):
        """Crée un utilisateur et une entrée watchlist, retourne (user, entry, headers)."""
        user = User.register(username, email, "password123")
        media = Media.create(title=f"Media {username}", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        return user, entry, headers

    def test_update_status_autre_utilisateur(self, client):
        """Un utilisateur ne peut pas modifier l'entrée watchlist d'un autre."""
        user1, entry1, _ = self._create_user_with_entry("owner_status", "owner_s@example.com")
        user2 = User.register("intruder_status", "intruder_s@example.com", "password123")
        headers2 = auth_header(user2)
        resp = client.patch(f"/api/v1/watchlist/{entry1.id}/status", headers=headers2, json={
            "status": "watching",
        })
        assert resp.status_code == 403

    def test_update_rating_autre_utilisateur(self, client):
        """Un utilisateur ne peut pas noter l'entrée watchlist d'un autre."""
        user1, entry1, _ = self._create_user_with_entry("owner_rating", "owner_r@example.com")
        user2 = User.register("intruder_rating", "intruder_r@example.com", "password123")
        headers2 = auth_header(user2)
        resp = client.patch(f"/api/v1/watchlist/{entry1.id}/rating", headers=headers2, json={
            "rating": 8,
        })
        assert resp.status_code == 403

    def test_remove_from_watchlist_autre_utilisateur(self, client):
        """Un utilisateur ne peut pas supprimer l'entrée watchlist d'un autre."""
        user1, entry1, _ = self._create_user_with_entry("owner_delete", "owner_d@example.com")
        user2 = User.register("intruder_delete", "intruder_d@example.com", "password123")
        headers2 = auth_header(user2)
        resp = client.delete(f"/api/v1/watchlist/{entry1.id}", headers=headers2)
        assert resp.status_code == 403


# ===================================================================
# Activity (tests d'authentification sur les endpoints d'activité)
# ===================================================================

class TestActivity:
    """Tests des endpoints d'activité."""

    def test_get_activity_authenticated(self, client):
        """L'endpoint GET /api/v1/activity/me nécessite une authentification."""
        # Sans auth → 401
        resp = client.get("/api/v1/activity/me")
        assert resp.status_code == 401

        # Avec auth → 200 avec structure attendue
        user = User.register("act_user", "act@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/activity/me", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "activities" in data
        assert "pagination" in data
        assert "total" in data["pagination"]
        assert "page" in data["pagination"]
        assert "per_page" in data["pagination"]

    def test_get_friends_activity_authenticated(self, client):
        """L'endpoint GET /api/v1/activity/friends nécessite une authentification."""
        # Sans auth → 401
        resp = client.get("/api/v1/activity/friends")
        assert resp.status_code == 401

        # Avec auth → 200
        user = User.register("act_friends_user", "act_friends@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/activity/friends", headers=headers)
        assert resp.status_code == 200


# ===================================================================
# HTTP Friends
# ===================================================================

class TestHTTPFriends:
    """Tests HTTP pour les endpoints de gestion des amis."""

    def test_list_friends_requires_auth(self, client):
        """GET /api/v1/friends sans token → 401."""
        resp = client.get("/api/v1/friends")
        assert resp.status_code == 401

    def test_list_friends_empty(self, client):
        """GET /api/v1/friends retourne une liste vide par défaut."""
        user = User.register("friendlist_user", "fl@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/friends", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "friends" in data
        assert "count" in data
        assert data["count"] == 0
        assert data["friends"] == []

    def test_add_friend_success(self, client):
        """POST /api/v1/friends avec un code valide → 201 et ami ajouté."""
        user = User.register("addfriend_user", "af@example.com", "password123")
        other = User.register("addfriend_other", "afo@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/friends", headers=headers, json={
            "friend_code": other.friend_code,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "friend" in data
        assert data["friend"]["username"] == "addfriend_other"

    def test_add_friend_invalid_code(self, client):
        """POST /api/v1/friends avec un code inexistant → 400."""
        user = User.register("inv_code_user", "ic@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/friends", headers=headers, json={
            "friend_code": "ZZZZ-ZZZZ",
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_add_friend_missing_code(self, client):
        """POST /api/v1/friends sans friend_code → 400."""
        user = User.register("nocode_user", "nc@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/friends", headers=headers, json={})
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_add_friend_already_friend(self, client):
        """POST /api/v1/friends avec un utilisateur déjà ami → 400."""
        user = User.register("already_user", "au@example.com", "password123")
        other = User.register("already_other", "oth@example.com", "password123")
        user.add_friend(other.friend_code)
        headers = auth_header(user)
        resp = client.post("/api/v1/friends", headers=headers, json={
            "friend_code": other.friend_code,
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_remove_friend_success(self, client):
        """DELETE /api/v1/friends/<id> supprime l'amitié."""
        user = User.register("rmfriend_user", "rfu@example.com", "password123")
        other = User.register("rmfriend_other", "rfo@example.com", "password123")
        user.add_friend(other.friend_code)
        headers = auth_header(user)
        resp = client.delete(f"/api/v1/friends/{other.id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "message" in data
        # Vérification que l'amitié est bien supprimée
        assert len(list(user.get_friends())) == 0

    def test_remove_friend_not_found(self, client):
        """DELETE /api/v1/friends/<id> avec un id inexistant → 404."""
        user = User.register("rmnotfound_user", "rnf@example.com", "password123")
        headers = auth_header(user)
        resp = client.delete("/api/v1/friends/99999", headers=headers)
        assert resp.status_code == 404

    def test_list_friends_after_add(self, client):
        """GET /api/v1/friends retourne bien les amis ajoutés."""
        user = User.register("listafter_user", "la@example.com", "password123")
        other = User.register("listafter_other", "lao@example.com", "password123")
        user.add_friend(other.friend_code)
        headers = auth_header(user)
        resp = client.get("/api/v1/friends", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["count"] == 1
        assert data["friends"][0]["username"] == "listafter_other"


# ===================================================================
# HTTP Profile
# ===================================================================

class TestHTTPProfile:
    """Tests HTTP pour les endpoints de profil utilisateur."""

    def test_get_profile_requires_auth(self, client):
        """GET /api/v1/profile sans token → 401."""
        resp = client.get("/api/v1/profile")
        assert resp.status_code == 401

    def test_get_profile_success(self, client):
        """GET /api/v1/profile retourne le profil de l'utilisateur connecté."""
        user = User.register("profile_user", "pu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/profile", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "user" in data
        assert "friends_count" in data
        assert "media_count" in data
        assert data["user"]["username"] == "profile_user"

    def test_change_password_success(self, client):
        """PATCH /api/v1/profile/password change le mot de passe et retourne un nouveau token."""
        user = User.register("pwchange_user", "pwc@example.com", "password123")
        old_version = user.token_version
        headers = auth_header(user)
        resp = client.patch("/api/v1/profile/password", headers=headers, json={
            "current_password": "password123",
            "new_password": "newpassword456",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "token" in data
        assert "message" in data
        # Vérification que le token_version a bien été incrémenté
        user_reloaded = User.get_by_id(user.id)
        assert user_reloaded.token_version == old_version + 1

    def test_change_password_wrong_current(self, client):
        """PATCH /api/v1/profile/password avec mauvais mot de passe actuel → 401."""
        user = User.register("pwwrong_user", "pww@example.com", "password123")
        headers = auth_header(user)
        resp = client.patch("/api/v1/profile/password", headers=headers, json={
            "current_password": "mauvais_mdp",
            "new_password": "newpassword456",
        })
        assert resp.status_code == 401
        data = resp.get_json()
        assert "error" in data

    def test_change_password_invalidates_old_token(self, client):
        """Après changement de mot de passe, l'ancien token est invalide."""
        user = User.register("pwold_user", "pwo@example.com", "password123")
        old_headers = auth_header(user)
        # Changement de mot de passe
        client.patch("/api/v1/profile/password", headers=old_headers, json={
            "current_password": "password123",
            "new_password": "newpassword456",
        })
        # L'ancien token ne doit plus fonctionner
        resp = client.get("/api/v1/profile", headers=old_headers)
        assert resp.status_code == 401

    def test_change_password_missing_fields(self, client):
        """PATCH /api/v1/profile/password sans champs requis → 400."""
        user = User.register("pwmissing_user", "pwm@example.com", "password123")
        headers = auth_header(user)
        resp = client.patch("/api/v1/profile/password", headers=headers, json={
            "current_password": "password123",
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data


# ===================================================================
# HTTP Recommendations
# ===================================================================

class TestHTTPRecommendations:
    """Tests HTTP pour les endpoints de recommandations."""

    def test_get_recommendations_requires_auth(self, client):
        """GET /api/v1/recommendations sans token → 401."""
        resp = client.get("/api/v1/recommendations")
        assert resp.status_code == 401

    def test_get_recommendations_empty(self, client):
        """GET /api/v1/recommendations retourne une liste vide par défaut."""
        user = User.register("reco_list_user", "rlu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/recommendations", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "recommendations" in data
        assert "pagination" in data
        assert data["pagination"]["total"] == 0

    def test_get_recommendations_structure(self, client):
        """GET /api/v1/recommendations vérifie la structure de pagination."""
        user = User.register("reco_struct_user", "rsu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/recommendations", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        pagination = data["pagination"]
        assert "page" in pagination
        assert "per_page" in pagination
        assert "total" in pagination
        assert "total_pages" in pagination

    def test_send_recommendation_success(self, client):
        """POST /api/v1/recommendations envoie une reco entre amis → 201."""
        sender = User.register("reco_sender", "rs@example.com", "password123")
        receiver = User.register("reco_receiver", "rr@example.com", "password123")
        sender.add_friend(receiver.friend_code)
        media = Media.create(title="Reco Film", media_type="movie", year=2020)
        headers = auth_header(sender)
        resp = client.post("/api/v1/recommendations", headers=headers, json={
            "friend_id": receiver.id,
            "media_id": media.id,
            "message": "Super film !",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "recommendation" in data

    def test_send_recommendation_not_friend(self, client):
        """POST /api/v1/recommendations vers un non-ami → 403."""
        sender = User.register("reco_nofriend_s", "rnfs@example.com", "password123")
        stranger = User.register("reco_nofriend_r", "rnfr@example.com", "password123")
        media = Media.create(title="Reco Film NF", media_type="movie", year=2020)
        headers = auth_header(sender)
        resp = client.post("/api/v1/recommendations", headers=headers, json={
            "friend_id": stranger.id,
            "media_id": media.id,
        })
        assert resp.status_code == 403
        data = resp.get_json()
        assert "error" in data

    def test_send_recommendation_duplicate(self, client):
        """POST /api/v1/recommendations en doublon → 400."""
        sender = User.register("reco_dup_s", "rds@example.com", "password123")
        receiver = User.register("reco_dup_r", "rdr@example.com", "password123")
        sender.add_friend(receiver.friend_code)
        media = Media.create(title="Reco Dup Film", media_type="movie", year=2020)
        sender.recommend_to(receiver, media)
        headers = auth_header(sender)
        resp = client.post("/api/v1/recommendations", headers=headers, json={
            "friend_id": receiver.id,
            "media_id": media.id,
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_send_recommendation_missing_friend_id(self, client):
        """POST /api/v1/recommendations sans friend_id → 400."""
        user = User.register("reco_nofid_user", "rnfu@example.com", "password123")
        media = Media.create(title="Reco No FID", media_type="movie", year=2020)
        headers = auth_header(user)
        resp = client.post("/api/v1/recommendations", headers=headers, json={
            "media_id": media.id,
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data


# ===================================================================
# HTTP Stats
# ===================================================================

class TestHTTPStats:
    """Tests HTTP pour l'endpoint de statistiques."""

    def test_get_stats_requires_auth(self, client):
        """GET /api/v1/stats sans token → 401."""
        resp = client.get("/api/v1/stats")
        assert resp.status_code == 401

    def test_get_stats_success(self, client):
        """GET /api/v1/stats retourne les stats de l'utilisateur connecté."""
        user = User.register("stats_http_user", "shu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/stats", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "stats" in data

    def test_get_stats_structure(self, client):
        """GET /api/v1/stats vérifie la structure de la réponse."""
        user = User.register("stats_struct_user", "ssu@example.com", "password123")
        m1 = Media.create(title="Stats Film", media_type="movie", year=2020)
        Watchlist.create(user=user, media=m1, status="completed", rating=8, progress=1)
        headers = auth_header(user)
        resp = client.get("/api/v1/stats", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        stats = data["stats"]
        assert "total_movies" in stats
        assert "total_series" in stats
        assert "total_animes" in stats
        assert "total_episodes" in stats
        assert "avg_rating" in stats
        assert "status_distribution" in stats
        assert stats["total_movies"] == 1


# ===================================================================
# HTTP Genres
# ===================================================================

class TestHTTPGenres:
    """Tests HTTP pour les endpoints de gestion des genres."""

    def test_list_genres_requires_auth(self, client):
        """GET /api/v1/genres sans token → 401."""
        resp = client.get("/api/v1/genres")
        assert resp.status_code == 401

    def test_list_genres_success(self, client):
        """GET /api/v1/genres retourne la liste des genres."""
        user = User.register("genre_list_user", "glu@example.com", "password123")
        Genre.create(name="Action")
        Genre.create(name="Comédie")
        headers = auth_header(user)
        resp = client.get("/api/v1/genres", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "genres" in data
        assert len(data["genres"]) == 2

    def test_create_genre_admin_only(self, client):
        """POST /api/v1/genres par un utilisateur normal → 403."""
        user = User.register("genre_user_403", "gu403@example.com", "password123")
        headers = auth_header(user)
        resp = client.post("/api/v1/genres", headers=headers, json={"name": "Horreur"})
        assert resp.status_code == 403
        data = resp.get_json()
        assert "error" in data

    def test_create_genre_as_admin(self, client):
        """POST /api/v1/genres par un admin → 201."""
        admin = User.register("genre_admin", "gadm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        headers = auth_header(admin)
        resp = client.post("/api/v1/genres", headers=headers, json={"name": "Science-Fiction"})
        assert resp.status_code == 201
        data = resp.get_json()
        assert "genre" in data
        assert data["genre"]["name"] == "Science-Fiction"

    def test_create_genre_duplicate(self, client):
        """POST /api/v1/genres avec un nom déjà existant → 409."""
        admin = User.register("genre_dup_admin", "gda@example.com", "password123")
        admin.role = "admin"
        admin.save()
        Genre.create(name="Drame")
        headers = auth_header(admin)
        resp = client.post("/api/v1/genres", headers=headers, json={"name": "Drame"})
        assert resp.status_code == 409
        data = resp.get_json()
        assert "error" in data

    def test_delete_genre_admin_only(self, client):
        """DELETE /api/v1/genres/<id> par un utilisateur normal → 403."""
        user = User.register("genre_del_user", "gdu@example.com", "password123")
        genre = Genre.create(name="Western")
        headers = auth_header(user)
        resp = client.delete(f"/api/v1/genres/{genre.id}", headers=headers)
        assert resp.status_code == 403

    def test_delete_genre_as_admin(self, client):
        """DELETE /api/v1/genres/<id> par un admin → 200."""
        admin = User.register("genre_del_admin", "gdadm@example.com", "password123")
        admin.role = "admin"
        admin.save()
        genre = Genre.create(name="Thriller")
        headers = auth_header(admin)
        resp = client.delete(f"/api/v1/genres/{genre.id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "message" in data
        # Vérification du soft-delete
        assert Genre.get_by_id(genre.id).is_deleted is True

    def test_delete_genre_not_found(self, client):
        """DELETE /api/v1/genres/<id> avec un id inexistant → 404."""
        admin = User.register("genre_404_admin", "g404@example.com", "password123")
        admin.role = "admin"
        admin.save()
        headers = auth_header(admin)
        resp = client.delete("/api/v1/genres/99999", headers=headers)
        assert resp.status_code == 404


# ===================================================================
# HTTP Watchlist Extra
# ===================================================================

class TestHTTPWatchlistExtra:
    """Tests HTTP supplémentaires pour la watchlist."""

    def test_list_watchlist_requires_auth(self, client):
        """GET /api/v1/watchlist sans token → 401."""
        resp = client.get("/api/v1/watchlist")
        assert resp.status_code == 401

    def test_list_watchlist_pagination_structure(self, client):
        """GET /api/v1/watchlist retourne une structure paginée."""
        user = User.register("wl_page_user", "wlp@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/watchlist", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "entries" in data
        assert "pagination" in data
        pagination = data["pagination"]
        assert "page" in pagination
        assert "per_page" in pagination
        assert "total" in pagination
        assert "total_pages" in pagination

    def test_update_progress_success(self, client):
        """PATCH /api/v1/watchlist/<id>/progress met à jour la progression."""
        user = User.register("wl_prog_user", "wlpr@example.com", "password123")
        media = Media.create(title="Anime Prog", media_type="anime", year=2020, episodes=24)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.patch(f"/api/v1/watchlist/{entry.id}/progress", headers=headers, json={
            "progress": 10,
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "entry" in data
        assert data["entry"]["progress"] == 10

    def test_update_progress_no_episodes_limit(self, client):
        """PATCH /api/v1/watchlist/<id>/progress : episodes=0 autorise progression libre."""
        user = User.register("wl_nolimit_user", "wlnl@example.com", "password123")
        # episodes=0 : pas de limite stricte côté route (max_ep est falsy)
        media = Media.create(title="Media Sans Ep", media_type="movie", year=2020, episodes=0)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.patch(f"/api/v1/watchlist/{entry.id}/progress", headers=headers, json={
            "progress": 999,
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["entry"]["progress"] == 999

    def test_update_progress_exceeds_max(self, client):
        """PATCH /api/v1/watchlist/<id>/progress dépassant le max d'épisodes → 400."""
        user = User.register("wl_max_user", "wlmax@example.com", "password123")
        media = Media.create(title="Anime Max", media_type="anime", year=2020, episodes=12)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.patch(f"/api/v1/watchlist/{entry.id}/progress", headers=headers, json={
            "progress": 100,
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_delete_watchlist_entry_success(self, client):
        """DELETE /api/v1/watchlist/<id> supprime l'entrée en soft-delete."""
        user = User.register("wl_del_user", "wld@example.com", "password123")
        media = Media.create(title="Film à Supprimer", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.delete(f"/api/v1/watchlist/{entry.id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "message" in data
        # Vérification du soft-delete
        assert Watchlist.get_by_id(entry.id).is_deleted is True

    def test_delete_watchlist_entry_not_owner(self, client):
        """DELETE /api/v1/watchlist/<id> par un autre utilisateur → 403."""
        owner = User.register("wl_owner2", "wlo2@example.com", "password123")
        intruder = User.register("wl_intruder2", "wli2@example.com", "password123")
        media = Media.create(title="Film Owned", media_type="movie", year=2020)
        entry = Watchlist.create(user=owner, media=media)
        headers = auth_header(intruder)
        resp = client.delete(f"/api/v1/watchlist/{entry.id}", headers=headers)
        assert resp.status_code == 403


# ===================================================================
# HTTP Tops
# ===================================================================

class TestHTTPTops:
    """Tests HTTP pour les endpoints de classements."""

    def test_get_global_top_requires_auth(self, client):
        """GET /api/v1/tops/global sans token → 401."""
        resp = client.get("/api/v1/tops/global")
        assert resp.status_code == 401

    def test_get_global_top_empty(self, client):
        """GET /api/v1/tops/global retourne une liste vide par défaut."""
        user = User.register("tops_empty_user", "teu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/tops/global", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "entries" in data
        assert data["entries"] == []

    def test_set_global_rank_success(self, client):
        """PUT /api/v1/tops/global/<id> assigne un rang global."""
        user = User.register("tops_rank_user", "tru@example.com", "password123")
        media = Media.create(title="Top Film", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.put(f"/api/v1/tops/global/{entry.id}", headers=headers, json={
            "position": 1,
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "entry" in data
        # Vérification que le rang est bien assigné
        reloaded = Watchlist.get_by_id(entry.id)
        assert reloaded.global_rank == 1

    def test_set_global_rank_invalid_position(self, client):
        """PUT /api/v1/tops/global/<id> avec position hors limite → 400."""
        user = User.register("tops_inv_user", "tiu@example.com", "password123")
        media = Media.create(title="Top Film Inv", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media)
        headers = auth_header(user)
        resp = client.put(f"/api/v1/tops/global/{entry.id}", headers=headers, json={
            "position": 20,
        })
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_get_global_top_with_entries(self, client):
        """GET /api/v1/tops/global retourne les entrées classées."""
        user = User.register("tops_full_user", "tfu@example.com", "password123")
        media = Media.create(title="Top Film Full", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media)
        entry.set_global_rank(1)
        headers = auth_header(user)
        resp = client.get("/api/v1/tops/global", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert len(data["entries"]) == 1
        assert data["entries"][0]["global_rank"] == 1


# ===================================================================
# HTTP Media
# ===================================================================

class TestHTTPMedia:
    """Tests HTTP pour le catalogue de médias."""

    def test_list_media_requires_auth(self, client):
        """GET /api/v1/media sans token → 401."""
        resp = client.get("/api/v1/media")
        assert resp.status_code == 401

    def test_list_media_empty(self, client):
        """GET /api/v1/media retourne une liste vide si aucun média."""
        user = User.register("media_empty_user", "meu@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/media", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "results" in data
        assert "pagination" in data
        assert data["pagination"]["total"] == 0

    def test_list_media_with_results(self, client):
        """GET /api/v1/media retourne les médias existants."""
        user = User.register("media_list_user", "mlu@example.com", "password123")
        Media.create(title="Inception", media_type="movie", year=2010)
        Media.create(title="Naruto", media_type="anime", year=2002)
        headers = auth_header(user)
        resp = client.get("/api/v1/media", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["pagination"]["total"] == 2

    def test_search_media_by_title(self, client):
        """GET /api/v1/media?title=... filtre par titre."""
        user = User.register("media_search_user", "msu@example.com", "password123")
        Media.create(title="Inception", media_type="movie", year=2010)
        Media.create(title="Interstellar", media_type="movie", year=2014)
        Media.create(title="Naruto", media_type="anime", year=2002)
        headers = auth_header(user)
        resp = client.get("/api/v1/media?title=inter", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["pagination"]["total"] == 1
        assert data["results"][0]["title"] == "Interstellar"

    def test_get_media_detail_success(self, client):
        """GET /api/v1/media/<id> retourne le détail d'un média."""
        user = User.register("media_detail_user", "mdu@example.com", "password123")
        media = Media.create(title="Fight Club", media_type="movie", year=1999)
        headers = auth_header(user)
        resp = client.get(f"/api/v1/media/{media.id}", headers=headers)
        assert resp.status_code == 200
        data = resp.get_json()
        assert "media" in data
        assert data["media"]["title"] == "Fight Club"
        assert data["media"]["id"] == media.id

    def test_get_media_detail_not_found(self, client):
        """GET /api/v1/media/<id> avec un id inexistant → 404."""
        user = User.register("media_404_user", "m404@example.com", "password123")
        headers = auth_header(user)
        resp = client.get("/api/v1/media/99999", headers=headers)
        assert resp.status_code == 404
        data = resp.get_json()
        assert "error" in data

    def test_get_media_detail_requires_auth(self, client):
        """GET /api/v1/media/<id> sans token → 401."""
        media = Media.create(title="Auth Film", media_type="movie", year=2020)
        resp = client.get(f"/api/v1/media/{media.id}")
        assert resp.status_code == 401
