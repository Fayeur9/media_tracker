"""Tests des endpoints API avec Flask test client et SQLite en mémoire."""

import json
from unittest.mock import patch

import pytest
from peewee import SqliteDatabase

from api import create_app
from api.auth import encode_token
from models import (
    ALL_MODELS,
    Friendship,
    Genre,
    Media,
    MediaGenre,
    Recommendation,
    User,
    Watchlist,
)


@pytest.fixture
def user():
    """Crée un utilisateur de test."""
    return User.register("testuser", "test@example.com", "password123")


@pytest.fixture
def auth_headers(user):
    """Headers d'auth JWT pour l'utilisateur de test."""
    token = encode_token(user.id, user.token_version)
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


@pytest.fixture
def admin_user():
    """Crée un utilisateur admin de test."""
    u = User.register("adminuser", "admin@example.com", "adminpass123")
    u.role = "admin"
    u.save()
    return u


@pytest.fixture
def admin_headers(admin_user):
    """Headers d'auth JWT pour l'admin de test."""
    token = encode_token(admin_user.id, admin_user.token_version)
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ===================================================================
# Auth
# ===================================================================


class TestAuthAPI:
    def test_register(self, client):
        res = client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email": "new@example.com",
            "password": "password123",
        })
        assert res.status_code == 201
        data = res.get_json()
        assert "token" in data
        assert data["user"]["username"] == "newuser"

    def test_register_missing_fields(self, client):
        res = client.post("/api/v1/auth/register", json={
            "username": "",
            "email": "a@b.com",
            "password": "password123",
        })
        assert res.status_code == 400

    def test_register_invalid_email(self, client):
        res = client.post("/api/v1/auth/register", json={
            "username": "user1",
            "email": "not-an-email",
            "password": "password123",
        })
        assert res.status_code == 400

    def test_register_short_password(self, client):
        res = client.post("/api/v1/auth/register", json={
            "username": "user2",
            "email": "u2@example.com",
            "password": "short",
        })
        assert res.status_code == 400

    def test_register_duplicate_username(self, client, user):
        res = client.post("/api/v1/auth/register", json={
            "username": "testuser",
            "email": "other@example.com",
            "password": "password123",
        })
        assert res.status_code == 409

    def test_register_duplicate_email(self, client, user):
        res = client.post("/api/v1/auth/register", json={
            "username": "otheruser",
            "email": "test@example.com",
            "password": "password123",
        })
        assert res.status_code == 409

    def test_login(self, client, user):
        res = client.post("/api/v1/auth/login", json={
            "username": "testuser",
            "password": "password123",
        })
        assert res.status_code == 200
        data = res.get_json()
        assert "token" in data
        assert data["user"]["username"] == "testuser"

    def test_login_wrong_password(self, client, user):
        res = client.post("/api/v1/auth/login", json={
            "username": "testuser",
            "password": "wrongpassword",
        })
        assert res.status_code == 401

    def test_login_nonexistent_user(self, client):
        res = client.post("/api/v1/auth/login", json={
            "username": "nobody",
            "password": "password123",
        })
        assert res.status_code == 401

    def test_login_missing_fields(self, client):
        res = client.post("/api/v1/auth/login", json={
            "username": "",
            "password": "",
        })
        assert res.status_code == 400

    def test_refresh_token(self, client, auth_headers):
        res = client.post("/api/v1/auth/refresh", headers=auth_headers)
        assert res.status_code == 200
        assert "token" in res.get_json()

    def test_protected_route_no_token(self, client):
        res = client.get("/api/v1/media")
        assert res.status_code == 401

    def test_protected_route_invalid_token(self, client):
        res = client.get("/api/v1/media", headers={
            "Authorization": "Bearer invalid.token.here",
        })
        assert res.status_code == 401


# ===================================================================
# Media
# ===================================================================


class TestMediaAPI:
    def test_get_media(self, client, auth_headers):
        media = Media.create(title="GetMe", media_type="movie", year=2020)
        res = client.get(f"/api/v1/media/{media.id}", headers=auth_headers)
        assert res.status_code == 200
        assert res.get_json()["media"]["title"] == "GetMe"

    def test_get_media_not_found(self, client, auth_headers):
        res = client.get("/api/v1/media/9999", headers=auth_headers)
        assert res.status_code == 404

    def test_search_media(self, client, auth_headers):
        Media.create(title="Inception", media_type="movie", year=2010)
        Media.create(title="Interstellar", media_type="movie", year=2014)
        res = client.get("/api/v1/media?title=incep", headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert len(data["results"]) == 1
        assert data["results"][0]["title"] == "Inception"

    def test_search_by_type(self, client, auth_headers):
        Media.create(title="Film", media_type="movie", year=2020)
        Media.create(title="Anime", media_type="anime", year=2020)
        res = client.get("/api/v1/media?type=anime", headers=auth_headers)
        assert len(res.get_json()["results"]) == 1

    def test_pagination(self, client, auth_headers):
        for i in range(25):
            Media.create(title=f"Media {i}", media_type="movie", year=2020 + i)
        res = client.get("/api/v1/media?per_page=10&page=1", headers=auth_headers)
        data = res.get_json()
        assert len(data["results"]) == 10
        assert data["pagination"]["total"] == 25
        assert data["pagination"]["total_pages"] == 3


# ===================================================================
# Watchlist
# ===================================================================


class TestWatchlistAPI:
    def _create_media(self):
        return Media.create(title="WL Test", media_type="anime", year=2020, episodes=24)

    def test_add_to_watchlist(self, client, auth_headers):
        media = self._create_media()
        res = client.post("/api/v1/watchlist", headers=auth_headers, json={
            "media_id": media.id,
        })
        assert res.status_code == 201
        assert res.get_json()["entry"]["status"] == "plan_to_watch"

    def test_add_duplicate(self, client, auth_headers, user):
        media = self._create_media()
        Watchlist.create(user=user, media=media)
        res = client.post("/api/v1/watchlist", headers=auth_headers, json={
            "media_id": media.id,
        })
        assert res.status_code == 409

    def test_update_status(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.patch(f"/api/v1/watchlist/{entry.id}/status", headers=auth_headers, json={
            "status": "watching",
        })
        assert res.status_code == 200
        assert res.get_json()["entry"]["status"] == "watching"

    def test_update_status_invalid(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.patch(f"/api/v1/watchlist/{entry.id}/status", headers=auth_headers, json={
            "status": "invalid",
        })
        assert res.status_code == 400

    def test_update_rating(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.patch(f"/api/v1/watchlist/{entry.id}/rating", headers=auth_headers, json={
            "rating": 8.5,
        })
        assert res.status_code == 200

    def test_update_rating_invalid(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.patch(f"/api/v1/watchlist/{entry.id}/rating", headers=auth_headers, json={
            "rating": 11,
        })
        assert res.status_code == 400

    def test_update_progress(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.patch(f"/api/v1/watchlist/{entry.id}/progress", headers=auth_headers, json={
            "progress": 12,
        })
        assert res.status_code == 200
        assert res.get_json()["entry"]["progress"] == 12

    def test_remove_from_watchlist(self, client, auth_headers, user):
        media = self._create_media()
        entry = Watchlist.create(user=user, media=media)
        res = client.delete(f"/api/v1/watchlist/{entry.id}", headers=auth_headers)
        assert res.status_code == 200

    def test_get_watchlist(self, client, auth_headers, user):
        m1 = Media.create(title="WL1", media_type="movie", year=2020)
        m2 = Media.create(title="WL2", media_type="anime", year=2021, episodes=12)
        Watchlist.create(user=user, media=m1, status="completed", rating=9)
        Watchlist.create(user=user, media=m2, status="watching")
        res = client.get("/api/v1/watchlist", headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert len(data["entries"]) == 2

    def test_watchlist_filter_status(self, client, auth_headers, user):
        m1 = Media.create(title="Done", media_type="movie", year=2020)
        m2 = Media.create(title="Started", media_type="movie", year=2021)
        Watchlist.create(user=user, media=m1, status="completed")
        Watchlist.create(user=user, media=m2, status="watching")
        res = client.get("/api/v1/watchlist?status=completed", headers=auth_headers)
        assert len(res.get_json()["entries"]) == 1


# ===================================================================
# Friends
# ===================================================================


class TestFriendsAPI:
    def test_get_friend_code(self, client, auth_headers, user):
        res = client.get("/api/v1/friends/code", headers=auth_headers)
        assert res.status_code == 200
        assert res.get_json()["friend_code"] == user.friend_code

    def test_add_friend(self, client, auth_headers):
        other = User.register("other", "other@example.com", "pass")
        res = client.post("/api/v1/friends", headers=auth_headers, json={
            "friend_code": other.friend_code,
        })
        assert res.status_code == 201
        assert res.get_json()["friend"]["username"] == "other"

    def test_add_friend_invalid_code(self, client, auth_headers):
        res = client.post("/api/v1/friends", headers=auth_headers, json={
            "friend_code": "ZZZZ-ZZZZ",
        })
        assert res.status_code == 400

    def test_list_friends(self, client, auth_headers, user):
        other = User.register("friend_list", "fl@example.com", "pass")
        user.add_friend(other.friend_code)
        res = client.get("/api/v1/friends", headers=auth_headers)
        assert res.status_code == 200
        assert res.get_json()["count"] == 1

    def test_remove_friend(self, client, auth_headers, user):
        other = User.register("removable", "rm@example.com", "pass")
        user.add_friend(other.friend_code)
        res = client.delete(f"/api/v1/friends/{other.id}", headers=auth_headers)
        assert res.status_code == 200

    def test_friend_profile(self, client, auth_headers, user):
        other = User.register("profiled", "pf@example.com", "pass")
        user.add_friend(other.friend_code)
        res = client.get(f"/api/v1/friends/{other.id}/profile", headers=auth_headers)
        assert res.status_code == 200
        assert res.get_json()["friend"]["username"] == "profiled"

    def test_friend_profile_not_friend(self, client, auth_headers):
        other = User.register("stranger", "st@example.com", "pass")
        res = client.get(f"/api/v1/friends/{other.id}/profile", headers=auth_headers)
        assert res.status_code == 403


# ===================================================================
# Genres
# ===================================================================


class TestGenreAPI:
    def test_list_genres(self, client, auth_headers):
        Genre.create(name="Action")
        Genre.create(name="Comédie")
        res = client.get("/api/v1/genres", headers=auth_headers)
        assert res.status_code == 200
        assert len(res.get_json()["genres"]) == 2

    def test_create_genre(self, client, admin_headers):
        res = client.post("/api/v1/genres", headers=admin_headers, json={
            "name": "Horreur",
        })
        assert res.status_code == 201

    def test_create_genre_requires_admin(self, client, auth_headers):
        res = client.post("/api/v1/genres", headers=auth_headers, json={
            "name": "Horreur",
        })
        assert res.status_code == 403

    def test_create_genre_duplicate(self, client, admin_headers):
        Genre.create(name="Drame")
        res = client.post("/api/v1/genres", headers=admin_headers, json={
            "name": "Drame",
        })
        assert res.status_code == 409


# ===================================================================
# Stats
# ===================================================================


class TestStatsAPI:
    def test_get_stats(self, client, auth_headers, user):
        m = Media.create(title="StatMedia", media_type="movie", year=2020)
        Watchlist.create(user=user, media=m, status="completed", rating=8)
        res = client.get("/api/v1/stats", headers=auth_headers)
        assert res.status_code == 200
        stats = res.get_json()["stats"]
        assert stats["total_movies"] == 1
        assert float(stats["avg_rating"]) == 8.0

    def test_stats_empty(self, client, auth_headers):
        res = client.get("/api/v1/stats", headers=auth_headers)
        assert res.status_code == 200
        assert res.get_json()["stats"]["total_movies"] == 0


# ===================================================================
# Health
# ===================================================================


class TestHealthAPI:
    def test_health_check(self, client):
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.get_json()["status"] == "ok"


# ===================================================================
# Profile
# ===================================================================


class TestProfileAPI:
    def test_get_profile(self, client, auth_headers, user):
        res = client.get("/api/v1/profile", headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert data["user"]["username"] == user.username
        assert "friends_count" in data
        assert "media_count" in data

    def test_change_password_ok(self, client, auth_headers, user):
        res = client.patch("/api/v1/profile/password", headers=auth_headers, json={
            "current_password": "password123",
            "new_password": "newpassword456",
        })
        assert res.status_code == 200
        data = res.get_json()
        assert "token" in data  # nouveau token après changement

    def test_change_password_wrong_current(self, client, auth_headers):
        res = client.patch("/api/v1/profile/password", headers=auth_headers, json={
            "current_password": "wrongpassword",
            "new_password": "newpassword456",
        })
        assert res.status_code == 401

    def test_change_password_invalidates_old_token(self, client, auth_headers, user):
        # Changer le mot de passe
        res = client.patch("/api/v1/profile/password", headers=auth_headers, json={
            "current_password": "password123",
            "new_password": "newpassword456",
        })
        assert res.status_code == 200
        # L'ancien token ne doit plus fonctionner
        res2 = client.get("/api/v1/profile", headers=auth_headers)
        assert res2.status_code == 401

    def test_change_email_ok(self, client, auth_headers):
        res = client.patch("/api/v1/profile/email", headers=auth_headers, json={
            "email": "newemail@example.com",
        })
        assert res.status_code == 200
        assert res.get_json()["user"]["email"] == "newemail@example.com"

    def test_change_email_duplicate(self, client, auth_headers):
        User.register("other", "taken@example.com", "password123")
        res = client.patch("/api/v1/profile/email", headers=auth_headers, json={
            "email": "taken@example.com",
        })
        assert res.status_code == 409

    def test_delete_account_ok(self, client, auth_headers, user):
        res = client.delete("/api/v1/profile", headers=auth_headers, json={
            "password": "password123",
        })
        assert res.status_code == 200
        # Le compte est soft-deleted
        reloaded = User.get_by_id(user.id)
        assert reloaded.is_deleted is True

    def test_delete_account_wrong_password(self, client, auth_headers):
        res = client.delete("/api/v1/profile", headers=auth_headers, json={
            "password": "wrongpassword",
        })
        assert res.status_code == 401


# ===================================================================
# Recommandations
# ===================================================================


class TestRecommendationsAPI:
    def test_send_recommendation_ok(self, client, auth_headers, user):
        friend = User.register("reco_friend", "rf@example.com", "password123")
        user.add_friend(friend.friend_code)
        media = Media.create(title="RecoMedia", media_type="movie", year=2020)
        res = client.post("/api/v1/recommendations", headers=auth_headers, json={
            "friend_id": friend.id,
            "media_id": media.id,
        })
        assert res.status_code == 201
        assert "recommendation" in res.get_json()

    def test_send_recommendation_not_friend(self, client, auth_headers):
        stranger = User.register("stranger_reco", "sr@example.com", "password123")
        media = Media.create(title="RecoMedia2", media_type="movie", year=2020)
        res = client.post("/api/v1/recommendations", headers=auth_headers, json={
            "friend_id": stranger.id,
            "media_id": media.id,
        })
        assert res.status_code == 403

    def test_send_recommendation_missing_friend_id(self, client, auth_headers):
        media = Media.create(title="RecoMedia3", media_type="movie", year=2020)
        res = client.post("/api/v1/recommendations", headers=auth_headers, json={
            "media_id": media.id,
        })
        assert res.status_code == 400

    def test_get_received_recommendations(self, client, auth_headers, user):
        sender = User.register("reco_sender", "rs@example.com", "password123")
        user.add_friend(sender.friend_code)
        media = Media.create(title="ReceivedMedia", media_type="movie", year=2020)
        sender.recommend_to(user, media, "Super film !")
        res = client.get("/api/v1/recommendations", headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert len(data["recommendations"]) == 1


# ===================================================================
# Tops
# ===================================================================


class TestTopsAPI:
    def _setup(self, user):
        media = Media.create(title="TopMedia", media_type="movie", year=2020)
        entry = Watchlist.create(user=user, media=media, status="completed", rating=9)
        return entry

    def test_set_global_rank_ok(self, client, auth_headers, user):
        entry = self._setup(user)
        res = client.put(f"/api/v1/tops/global/{entry.id}", headers=auth_headers, json={
            "position": 1,
        })
        assert res.status_code == 200
        assert res.get_json()["entry"]["global_rank"] == 1

    def test_set_global_rank_invalid_position(self, client, auth_headers, user):
        entry = self._setup(user)
        res = client.put(f"/api/v1/tops/global/{entry.id}", headers=auth_headers, json={
            "position": 20,
        })
        assert res.status_code == 400

    def test_set_global_rank_not_owner(self, client, auth_headers):
        other = User.register("tops_other", "to@example.com", "password123")
        media = Media.create(title="OtherTop", media_type="movie", year=2020)
        entry = Watchlist.create(user=other, media=media)
        res = client.put(f"/api/v1/tops/global/{entry.id}", headers=auth_headers, json={
            "position": 1,
        })
        assert res.status_code == 403

    def test_remove_global_rank(self, client, auth_headers, user):
        entry = self._setup(user)
        entry.set_global_rank(1)
        res = client.delete(f"/api/v1/tops/global/{entry.id}", headers=auth_headers)
        assert res.status_code == 200

    def test_get_unranked_global(self, client, auth_headers, user):
        entry = self._setup(user)
        res = client.get("/api/v1/tops/unranked-global", headers=auth_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert any(e["id"] == entry.id for e in data["entries"])


# ===================================================================
# Admin — cas limites
# ===================================================================


class TestAdminEdgeCases:
    def test_change_role_invalid(self, client, admin_headers):
        other = User.register("role_target", "rt@example.com", "password123")
        res = client.patch(f"/api/v1/admin/users/{other.id}/role", headers=admin_headers, json={
            "role": "superuser",
        })
        assert res.status_code == 400

    def test_change_role_user_not_found(self, client, admin_headers):
        res = client.patch("/api/v1/admin/users/99999/role", headers=admin_headers, json={
            "role": "user",
        })
        assert res.status_code == 404

    def test_self_demotion_forbidden(self, client, admin_headers, admin_user):
        res = client.patch(f"/api/v1/admin/users/{admin_user.id}/role", headers=admin_headers, json={
            "role": "user",
        })
        assert res.status_code == 403

    def test_restore_user(self, client, admin_headers):
        target = User.register("restore_me", "restore@example.com", "password123")
        target.soft_delete()
        res = client.patch(f"/api/v1/admin/users/{target.id}/restore", headers=admin_headers)
        assert res.status_code == 200
        reloaded = User.get_by_id(target.id)
        assert reloaded.is_deleted is False

    def test_admin_stats(self, client, admin_headers):
        res = client.get("/api/v1/admin/stats", headers=admin_headers)
        assert res.status_code == 200
        data = res.get_json()
        assert "total_users" in data
        assert "total_media" in data
        assert "total_watchlist" in data


# ===================================================================
# Legacy password (SHA-256 → bcrypt)
# ===================================================================


class TestLegacyPassword:
    def test_legacy_login_success(self, client):
        import hashlib
        # Créer un utilisateur avec un hash SHA-256 legacy
        sha_hash = hashlib.sha256("legacypass123".encode()).hexdigest()
        user = User.create(
            username="legacyuser",
            email="legacy@example.com",
            password=sha_hash,
        )
        res = client.post("/api/v1/auth/login", json={
            "username": "legacyuser",
            "password": "legacypass123",
        })
        assert res.status_code == 200
        assert "token" in res.get_json()

    def test_legacy_password_migrated_to_bcrypt(self, client):
        import hashlib
        sha_hash = hashlib.sha256("migratepass".encode()).hexdigest()
        user = User.create(
            username="migrateuser",
            email="migrate@example.com",
            password=sha_hash,
        )
        # Login déclenche la migration
        client.post("/api/v1/auth/login", json={
            "username": "migrateuser",
            "password": "migratepass",
        })
        # Le hash est maintenant bcrypt
        reloaded = User.get_by_id(user.id)
        assert reloaded.password.startswith("$2b$")
