"""Automatic tests for player accounts: sign up, sign in, sign out, and games of an account.

These tests need the database, so Docker must be running.
"""
import pytest

ALI = {"username": "Ali", "password": "test-password"}
SARA = {"username": "Sara", "password": "other-password"}

# The names that guests type. They are different from the usernames on purpose.
NEW_GAME = {
    "player1_name": "GuestOne",
    "player1_symbol": "X",
    "player2_name": "GuestTwo",
    "player2_symbol": "O",
}


# ---------- Helpers ----------

def sign_up_and_log_in(client, account=ALI):
    """Makes an account, signs in, and returns the key."""
    client.post("/players", json=account)
    return client.post("/login", json=account).json()["token"]


def with_key(token):
    """The part of the request that carries the key."""
    return {"Authorization": f"Bearer {token}"}


# ---------- Sign up ----------

def test_sign_up(client):
    response = client.post("/players", json=ALI)
    assert response.status_code == 201
    assert response.json()["username"] == "Ali"
    assert "password" not in response.text   # no password and no hash in the answer


def test_real_password_is_not_saved(client, db):
    client.post("/players", json=ALI)
    saved = db.execute("SELECT password_hash FROM players").fetchone()[0]
    assert ALI["password"] not in saved


@pytest.mark.parametrize("username", ["Ali", "ali", "ALI"])
def test_taken_username_gives_409(client, username):
    client.post("/players", json=ALI)
    response = client.post("/players", json={**ALI, "username": username})
    assert response.status_code == 409
    assert "already taken" in response.json()["detail"]


@pytest.mark.parametrize("field, value", [
    ("username", ""),
    ("username", "Ali 2"),
    ("username", "a" * 51),
    ("password", "short"),
    ("password", "a" * 129),
])
def test_bad_sign_up_data_gives_422(client, field, value):
    response = client.post("/players", json={**ALI, field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


# ---------- Sign in ----------

def test_log_in_gives_a_key_that_works(client):
    token = sign_up_and_log_in(client)
    response = client.get("/me", headers=with_key(token))
    assert response.status_code == 200
    assert response.json()["username"] == "Ali"


def test_username_can_have_small_letters(client):
    client.post("/players", json=ALI)
    response = client.post("/login", json={**ALI, "username": "ali"})
    assert response.status_code == 200


def test_wrong_password_and_wrong_username_give_the_same_error(client):
    client.post("/players", json=ALI)
    wrong_password = client.post("/login", json={**ALI, "password": "wrong-password"})
    wrong_username = client.post("/login", json={**ALI, "username": "Sara"})
    assert wrong_password.status_code == 401
    assert wrong_username.status_code == 401
    assert wrong_password.json() == wrong_username.json()


def test_real_key_is_not_saved(client, db):
    token = sign_up_and_log_in(client)
    saved = db.execute("SELECT token_hash FROM sessions").fetchone()[0]
    assert token != saved


# ---------- The key ----------

def test_request_without_a_key_gives_401(client):
    assert client.get("/me").status_code == 401


def test_wrong_key_gives_401(client):
    assert client.get("/me", headers=with_key("wrong")).status_code == 401


def test_old_key_gives_401(client, db):
    token = sign_up_and_log_in(client)
    db.execute("UPDATE sessions SET expires_at = NOW() - INTERVAL '1 second'")
    assert client.get("/me", headers=with_key(token)).status_code == 401


def test_two_players_can_be_signed_in_together(client):
    ali = sign_up_and_log_in(client)
    sara = sign_up_and_log_in(client, SARA)
    assert client.get("/me", headers=with_key(ali)).json()["username"] == "Ali"
    assert client.get("/me", headers=with_key(sara)).json()["username"] == "Sara"


# ---------- Sign out ----------

def test_key_does_not_work_after_log_out(client):
    token = sign_up_and_log_in(client)
    assert client.post("/logout", headers=with_key(token)).status_code == 200
    assert client.get("/me", headers=with_key(token)).status_code == 401


def test_log_out_stops_only_one_key(client):
    first = sign_up_and_log_in(client)
    second = client.post("/login", json=ALI).json()["token"]   # for example, another browser
    client.post("/logout", headers=with_key(first))
    assert client.get("/me", headers=with_key(second)).status_code == 200


# ---------- Games of an account ----------

def get_players(game):
    """The names and account numbers of a game, in one short form."""
    return game["player1_name"], game["player1_id"], game["player2_name"], game["player2_id"]


def test_two_guests_have_no_accounts(client):
    response = client.post("/games", json=NEW_GAME)
    assert response.status_code == 201
    assert get_players(response.json()) == ("GuestOne", None, "GuestTwo", None)


def test_two_accounts_in_one_game(client):
    ali = sign_up_and_log_in(client)           # account 1
    sara = sign_up_and_log_in(client, SARA)    # account 2
    # Sara is player 1 here, so this test also finds mixed-up players.
    response = client.post("/games", json={**NEW_GAME, "player1_token": sara, "player2_token": ali})
    assert response.status_code == 201
    assert get_players(response.json()) == ("Sara", 2, "Ali", 1)


@pytest.mark.parametrize("field, expected", [
    ("player1_token", ("Ali", 1, "GuestTwo", None)),
    ("player2_token", ("GuestOne", None, "Ali", 1)),
])
def test_account_against_a_guest(client, field, expected):
    token = sign_up_and_log_in(client)
    response = client.post("/games", json={**NEW_GAME, field: token})
    assert response.status_code == 201
    assert get_players(response.json()) == expected


def test_same_account_for_both_players_gives_400(client):
    first = sign_up_and_log_in(client)
    second = client.post("/login", json=ALI).json()["token"]   # another key, the same account
    response = client.post("/games", json={**NEW_GAME, "player1_token": first, "player2_token": second})
    assert response.status_code == 400
    assert "different accounts" in response.json()["detail"]
    assert client.get("/games").json() == []   # no game was saved


@pytest.mark.parametrize("number", [1, 2])
def test_wrong_key_in_a_new_game_gives_401(client, number):
    response = client.post("/games", json={**NEW_GAME, f"player{number}_token": "wrong"})
    assert response.status_code == 401
    assert f"Player {number}" in response.json()["detail"]
    assert client.get("/games").json() == []


def test_key_does_not_start_a_game_after_log_out(client):
    token = sign_up_and_log_in(client)
    client.post("/logout", headers=with_key(token))
    response = client.post("/games", json={**NEW_GAME, "player1_token": token})
    assert response.status_code == 401


def test_game_keeps_its_accounts_after_a_win(client):
    token = sign_up_and_log_in(client)
    game = client.post("/games", json={**NEW_GAME, "player1_token": token}).json()
    for cell in [1, 4, 2, 5, 3]:   # player 1 fills the first row
        game = client.post(f"/games/{game['id']}/moves", json={"cell": cell}).json()
    assert game["winner"] == "Ali"
    assert game["player1_id"] == 1
    assert "token" not in client.get("/games").text   # keys are never sent in the list
