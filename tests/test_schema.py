"""Automatic tests for the rules inside the database (schema.sql).

The database must refuse wrong data, even if the Python code has a mistake.
These tests need the database, so Docker must be running.
"""
import pytest
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation


# ---------- Helpers ----------

def add_player(db, username):
    """Saves an account and returns its number."""
    return db.execute(
        "INSERT INTO players (username, password_hash) VALUES (%s, 'test') RETURNING id",
        (username,),
    ).fetchone()[0]


def add_game(db, player1_id=None, player2_id=None):
    """Saves a game and returns its number. None means: a guest."""
    return db.execute(
        """
        INSERT INTO games (player1_name, player1_symbol, player2_name, player2_symbol,
                           player1_id, player2_id)
        VALUES ('Ali', 'X', 'Sara', 'O', %s, %s)
        RETURNING id
        """,
        (player1_id, player2_id),
    ).fetchone()[0]


def add_session(db, player_id):
    db.execute(
        """
        INSERT INTO sessions (token_hash, player_id, expires_at)
        VALUES ('test', %s, NOW() + INTERVAL '1 day')
        """,
        (player_id,),
    )


def count(db, table):
    return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# ---------- Accounts ----------

@pytest.mark.parametrize("username", ["Ali", "ali", "ALI"])
def test_same_username_is_refused(db, username):
    add_player(db, "Ali")
    with pytest.raises(UniqueViolation):
        add_player(db, username)


# ---------- Games ----------

def test_guests_can_play(db):
    add_game(db)
    assert count(db, "games") == 1


def test_account_can_play_against_a_guest(db):
    add_game(db, player1_id=add_player(db, "Ali"))
    add_game(db, player2_id=add_player(db, "Sara"))
    assert count(db, "games") == 2


def test_account_cannot_play_against_itself(db):
    ali = add_player(db, "Ali")
    with pytest.raises(CheckViolation):
        add_game(db, ali, ali)


def test_account_must_exist(db):
    with pytest.raises(ForeignKeyViolation):
        add_game(db, player1_id=999)


# ---------- Deleting an account ----------

def test_deleted_account_keeps_the_game(db):
    ali = add_player(db, "Ali")
    sara = add_player(db, "Sara")
    game_id = add_game(db, ali, sara)
    db.execute("DELETE FROM players WHERE id = %s", (ali,))
    row = db.execute(
        "SELECT player1_name, player1_id, player2_id FROM games WHERE id = %s", (game_id,)
    ).fetchone()
    assert row == ("Ali", None, sara)   # the game is still there, and Ali is a guest now


def test_deleted_account_is_signed_out(db):
    ali = add_player(db, "Ali")
    add_session(db, ali)
    db.execute("DELETE FROM players WHERE id = %s", (ali,))
    assert count(db, "sessions") == 0
