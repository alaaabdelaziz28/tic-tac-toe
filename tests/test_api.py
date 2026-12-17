"""Automatic tests for the 6 APIs (api.py) and the web page.

These tests need the database, so Docker must be running.
They use a separate test database (see conftest.py).
"""
import pytest

PLAYERS = {
    "player1_name": "Ali",
    "player1_symbol": "X",
    "player2_name": "Sara",
    "player2_symbol": "O",
}


# ---------- Helpers ----------

def create_game(client):
    """Makes a new game and returns its number."""
    return client.post("/games", json=PLAYERS).json()["id"]


def play(client, game_id, cells):
    """Plays many moves and returns the last answer."""
    for cell in cells:
        response = client.post(f"/games/{game_id}/moves", json={"cell": cell})
        assert response.status_code == 200
    return response.json()


# ---------- 1. GET / ----------

def test_server_is_running(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tic-Tac-Toe API is running"}


# ---------- 2. POST /games ----------

def test_create_game(client):
    response = client.post("/games", json=PLAYERS)
    assert response.status_code == 201
    game = response.json()
    assert game["id"] == 1
    assert game["player1_name"] == "Ali"
    assert game["player2_name"] == "Sara"
    assert game["board"] == "123456789"
    assert game["current_player"] == 1
    assert game["status"] == "playing"
    assert game["winner"] is None


def test_small_letters_are_saved_as_big_letters(client):
    # {**PLAYERS, "player1_symbol": "x"} means: copy PLAYERS, but change this one value.
    response = client.post("/games", json={**PLAYERS, "player1_symbol": "x"})
    assert response.json()["player1_symbol"] == "X"


def test_same_symbol_gives_400(client):
    response = client.post("/games", json={**PLAYERS, "player2_symbol": "X"})
    assert response.status_code == 400
    assert "different symbols" in response.json()["detail"]
    assert client.get("/games").json() == []   # nothing was saved


@pytest.mark.parametrize("field, value", [
    ("player1_name", "Ali 2"),
    ("player1_name", ""),
    ("player2_name", "a" * 51),      # 51 letters: too long
    ("player1_symbol", "XY"),
    ("player2_symbol", "5"),
])
def test_bad_player_data_gives_422(client, field, value):
    response = client.post("/games", json={**PLAYERS, field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


def test_missing_data_gives_422(client):
    response = client.post("/games", json={"player1_name": "Ali"})
    assert response.status_code == 422


# ---------- 3. GET /games ----------

def test_no_games_gives_an_empty_list(client):
    response = client.get("/games")
    assert response.status_code == 200
    assert response.json() == []


def test_newest_game_is_first(client):
    create_game(client)
    create_game(client)
    ids = [game["id"] for game in client.get("/games").json()]
    assert ids == [2, 1]


# ---------- 4. GET /games/{game_id} ----------

def test_show_one_game(client):
    game_id = create_game(client)
    play(client, game_id, [5])
    response = client.get(f"/games/{game_id}")
    assert response.status_code == 200
    assert response.json()["board"] == "1234X6789"


def test_game_number_must_be_a_number(client):
    assert client.get("/games/abc").status_code == 422


# ---------- 5. POST /games/{game_id}/moves ----------

def test_move_changes_the_turn(client):
    game = play(client, create_game(client), [1])
    assert game["board"] == "X23456789"
    assert game["current_player"] == 2


def test_win_is_saved(client):
    game_id = create_game(client)
    play(client, game_id, [1, 4, 2, 5, 3])
    game = client.get(f"/games/{game_id}").json()   # read it again from the database
    assert game["status"] == "won"
    assert game["winner"] == "Ali"
    assert game["current_player"] == 1   # the web page uses this to show the winner


def test_draw_is_saved(client):
    game_id = create_game(client)
    play(client, game_id, [5, 1, 2, 3, 6, 4, 7, 8, 9])
    game = client.get(f"/games/{game_id}").json()
    assert game["status"] == "draw"
    assert game["winner"] is None


def test_taken_cell_gives_400(client):
    game_id = create_game(client)
    play(client, game_id, [5])
    response = client.post(f"/games/{game_id}/moves", json={"cell": 5})
    assert response.status_code == 400
    assert "already taken" in response.json()["detail"]


def test_move_after_the_end_gives_400(client):
    game_id = create_game(client)
    play(client, game_id, [1, 4, 2, 5, 3])
    response = client.post(f"/games/{game_id}/moves", json={"cell": 9})
    assert response.status_code == 400
    assert "already finished" in response.json()["detail"]


@pytest.mark.parametrize("body", [{"cell": 0}, {"cell": 10}, {"cell": "abc"}, {}])
def test_bad_cell_gives_422(client, body):
    game_id = create_game(client)
    response = client.post(f"/games/{game_id}/moves", json=body)
    assert response.status_code == 422


def test_two_moves_at_the_same_time_give_409(client, db):
    game_id = create_game(client)
    # We act as if another request saved move number 1 a moment ago,
    # but the board is still the old one.
    db.execute(
        "INSERT INTO moves (game_id, move_number, player, cell) VALUES (%s, 1, 1, 9)",
        (game_id,),
    )
    response = client.post(f"/games/{game_id}/moves", json={"cell": 5})
    assert response.status_code == 409
    assert client.get(f"/games/{game_id}").json()["board"] == "123456789"   # nothing changed


# ---------- 6. GET /games/{game_id}/moves ----------

def test_moves_are_in_order(client):
    game_id = create_game(client)
    play(client, game_id, [5, 1, 9])
    response = client.get(f"/games/{game_id}/moves")
    assert response.status_code == 200
    moves = [(move["move_number"], move["player"], move["cell"]) for move in response.json()]
    assert moves == [(1, 1, 5), (2, 2, 1), (3, 1, 9)]


def test_moves_of_two_games_are_separate(client):
    first = create_game(client)
    second = create_game(client)
    play(client, first, [1, 2])
    play(client, second, [9])
    assert len(client.get(f"/games/{first}/moves").json()) == 2
    assert len(client.get(f"/games/{second}/moves").json()) == 1


# ---------- A game that does not exist ----------

def test_game_999_gives_404(client):
    responses = [
        client.get("/games/999"),
        client.get("/games/999/moves"),
        client.post("/games/999/moves", json={"cell": 1}),
    ]
    for response in responses:
        assert response.status_code == 404
        assert response.json()["detail"] == "Game 999 not found"


# ---------- The web page ----------

@pytest.mark.parametrize("path", ["/play/", "/play/style.css", "/play/app.js", "/play/effects.js"])
def test_web_page_files_are_sent(client, path):
    assert client.get(path).status_code == 200
