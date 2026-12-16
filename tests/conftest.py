"""Things that the API tests need. pytest reads this file by itself.

IMPORTANT: the tests use their own database, "tictactoe_test".
Your real games are in the database "tictactoe". The tests never touch them.
"""
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

import database
from api import app

TEST_DATABASE = "tictactoe_test"
SCHEMA_FILE = Path(__file__).parent.parent / "schema.sql"

# A "fixture" prepares something that a test needs.
# A test asks for it by writing its name between the ( ), for example:
#     def test_something(client):


# scope="session" means: do this only one time, before the first test that needs it.
@pytest.fixture(scope="session")
def test_database():
    """Makes the test database and its tables, if they do not exist."""
    real_settings = dict(database.DB_SETTINGS)
    try:
        conn = psycopg.connect(**real_settings, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as error:
        pytest.fail(
            "Cannot connect to the database. Start Docker Desktop and the database, "
            f"then run the tests again.\n{error}",
            pytrace=False,
        )

    with conn:
        found = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DATABASE,)
        ).fetchone()
        if not found:
            conn.execute(f"CREATE DATABASE {TEST_DATABASE}")

    # From here, the API also uses the test database.
    database.DB_SETTINGS["dbname"] = TEST_DATABASE
    with psycopg.connect(**database.DB_SETTINGS, autocommit=True) as conn:
        conn.execute(SCHEMA_FILE.read_text(encoding="utf-8"))

    yield   # the tests run here

    database.DB_SETTINGS["dbname"] = real_settings["dbname"]


@pytest.fixture
def db(test_database):
    """An open connection to the test database. The tables are empty before each test."""
    with psycopg.connect(**database.DB_SETTINGS, autocommit=True) as conn:
        # RESTART IDENTITY means: the first game gets the number 1 again.
        conn.execute("TRUNCATE moves, games, sessions, players RESTART IDENTITY")
        yield conn


@pytest.fixture
def client(db):
    """Sends requests to the API. You do not need to start the server."""
    return TestClient(app)
