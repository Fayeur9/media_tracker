"""Fixtures partagées entre test_app.py et test_api.py."""

from unittest.mock import patch

import pytest
from peewee import SqliteDatabase

from models import ALL_MODELS

test_db = SqliteDatabase(":memory:")


@pytest.fixture(autouse=True)
def setup_db():
    """Bind tous les modèles à la db SQLite, crée les tables, yield, puis drop."""
    test_db.bind(ALL_MODELS)
    test_db.connect()
    test_db.create_tables(ALL_MODELS)
    yield
    test_db.drop_tables(ALL_MODELS)
    test_db.close()


@pytest.fixture
def app(setup_db):
    """Crée une instance Flask de test avec la base SQLite en mémoire."""
    from api import create_app
    from models.database import db as production_db

    # Patcher les connexions DB pour que create_app() n'essaie pas de se connecter à MySQL
    with patch.object(production_db, "connect", return_value=None), \
         patch.object(production_db, "close", return_value=None), \
         patch.object(production_db, "is_closed", return_value=False), \
         patch("api.create_tables", return_value=None):
        application = create_app()

    application.config["TESTING"] = True
    application.config["RATELIMIT_ENABLED"] = False

    # Supprimer les hooks before_request / teardown_request qui touchent la DB MySQL
    application.before_request_funcs = {None: []}
    application.teardown_request_funcs = {None: []}

    return application


@pytest.fixture
def client(app):
    """Client HTTP de test Flask."""
    return app.test_client()
