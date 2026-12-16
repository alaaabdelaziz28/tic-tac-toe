"""Automatic tests for the list of the best players: GET /leaderboard.

These tests need the database, so Docker must be running.
"""

PLAYER1_WINS = [1, 4, 2, 5, 3]
PLAYER2_WINS = [1, 4, 2, 5, 9, 6]
DRAW = [1, 2, 3, 5, 4, 6, 8, 7, 9]
NOT_FINISHED = [1, 4]


# ---------- Helpers ----------

def make_account(client, username):
    """Makes an account, signs in, and returns the key."""
    account = {"username": username, "password": "test-password"}
    client.post("/players", json=account)
    return client.post("/login", json=account).json()["token"]


def play_game(client, token1, token2, cells, status):
    """Plays one game. A token that is None means: a guest."""
    game = client.post("/games", json={
        "player1_name": "Guest", "player1_symbol": "X", "player1_token": token1,
        "player2_name": "Guest", "player2_symbol": "O", "player2_token": token2,
    }).json()
    for cell in cells:
        game = client.post(f"/games/{game['id']}/moves", json={"cell": cell}).json()
    assert game["status"] == status   # the test itself played the game it wanted


def get_rows(client):
    """The list in a short form: (username, wins, losses, draws)."""
    response = client.get("/leaderboard")
    assert response.status_code == 200
    return [(row["username"], row["wins"], row["losses"], row["draws"]) for row in response.json()]


# ---------- Counting ----------

def test_no_games_gives_an_empty_list(client):
    make_account(client, "Ali")   # an account with no finished game is not in the list
    assert get_rows(client) == []


def test_player1_wins(client):
    ali, sara = make_account(client, "Ali"), make_account(client, "Sara")
    play_game(client, ali, sara, PLAYER1_WINS, "won")
    assert get_rows(client) == [("Ali", 1, 0, 0), ("Sara", 0, 1, 0)]


def test_player2_wins(client):
    ali, sara = make_account(client, "Ali"), make_account(client, "Sara")
    play_game(client, ali, sara, PLAYER2_WINS, "won")
    assert get_rows(client) == [("Sara", 1, 0, 0), ("Ali", 0, 1, 0)]


def test_draw_counts_for_both(client):
    ali, sara = make_account(client, "Ali"), make_account(client, "Sara")
    play_game(client, ali, sara, DRAW, "draw")
    assert get_rows(client) == [("Ali", 0, 0, 1), ("Sara", 0, 0, 1)]


def test_many_games_are_added_together(client):
    ali, sara = make_account(client, "Ali"), make_account(client, "Sara")
    play_game(client, ali, sara, PLAYER1_WINS, "won")    # Ali wins
    play_game(client, sara, ali, PLAYER2_WINS, "won")    # Ali wins as player 2
    play_game(client, sara, ali, PLAYER1_WINS, "won")    # Sara wins
    play_game(client, ali, sara, DRAW, "draw")
    assert get_rows(client) == [("Ali", 2, 1, 1), ("Sara", 1, 2, 1)]


def test_game_that_is_not_finished_does_not_count(client):
    play_game(client, make_account(client, "Ali"), None, NOT_FINISHED, "playing")
    assert get_rows(client) == []


# ---------- Guests ----------

def test_two_guests_are_not_in_the_list(client):
    play_game(client, None, None, PLAYER1_WINS, "won")
    assert get_rows(client) == []


def test_game_against_a_guest_counts_for_the_account(client):
    ali = make_account(client, "Ali")
    play_game(client, ali, None, PLAYER1_WINS, "won")    # Ali wins
    play_game(client, ali, None, PLAYER2_WINS, "won")    # the guest wins
    assert get_rows(client) == [("Ali", 1, 1, 0)]


# ---------- The order ----------

def test_same_wins_then_fewer_losses_is_first(client):
    ali, sara = make_account(client, "Ali"), make_account(client, "Sara")
    play_game(client, ali, None, PLAYER1_WINS, "won")
    play_game(client, ali, None, PLAYER2_WINS, "won")
    play_game(client, sara, None, PLAYER1_WINS, "won")
    assert get_rows(client) == [("Sara", 1, 0, 0), ("Ali", 1, 1, 0)]


def test_only_10_players_are_shown(client, db):
    # Save the rows directly in the database. It is faster than 11 sign-ups.
    for letter in "ABCDEFGHIJK":
        db.execute("INSERT INTO players (username, password_hash) VALUES (%s, 'test')", (letter,))
    db.execute(
        """
        INSERT INTO games (player1_name, player1_symbol, player2_name, player2_symbol,
                           player1_id, status)
        SELECT username, 'X', 'Guest', 'O', id, 'won' FROM players
        """
    )
    assert [row[0] for row in get_rows(client)] == list("ABCDEFGHIJ")
