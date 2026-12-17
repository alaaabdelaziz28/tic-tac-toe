# Tic-Tac-Toe

A full-stack Tic-Tac-Toe game for two players on one screen. Every game and every move is saved in a database.

<p>
  <img src="images/game.png" width="360" alt="A game in progress. It is Sara's turn.">
  <img src="images/win.png" width="360" alt="Ali wins, with a gold line across the three cells and confetti.">
</p>

## Features

- Play in the browser, with your own names and letters
- Refresh the page without losing the game
- Sign up and sign in, or play as a guest
- See the best players, with their wins, losses and draws
- See past games and their moves, and continue unfinished games
- Animations, sounds and confetti, with a button to turn the sound off
- Play in the terminal with the same game rules

## Built with

- **Backend:** Python, FastAPI
- **Database:** PostgreSQL
- **Frontend:** HTML, CSS, JavaScript
- **Docker Compose** to run everything together

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```
docker compose up --build
```

Then open:

- Game: http://localhost:8000/play/
- API test page: http://localhost:8000/docs

Press `Ctrl + C` to stop. Saved games are kept.

## Run the tests

The tests check the game rules and the API. The API tests need the database, and they use a separate test database, so saved games are not changed.

On Windows, with Python 3.13 and Docker Desktop running:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
docker compose up -d db
.venv\Scripts\python -m pytest
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/` | Check that the server is running |
| POST | `/games` | Create a game, for signed-in players or guests |
| GET | `/games` | List all games |
| GET | `/games/{game_id}` | Show one game |
| POST | `/games/{game_id}/moves` | Play a move |
| GET | `/games/{game_id}/moves` | List the moves of a game |
| POST | `/players` | Sign up |
| POST | `/login` | Sign in and get a token |
| GET | `/me` | Show the signed-in player |
| POST | `/logout` | Sign out |
| GET | `/leaderboard` | Show the 10 best players |

## Files

| File | Purpose |
|---|---|
| `game_logic.py` | Game rules, used by both the API and the terminal game |
| `api.py` | API endpoints, and serves the web page |
| `database.py` | Saves and loads games and player accounts |
| `security.py` | Password hashes and sign-in tokens |
| `schema.sql` | Database tables |
| `frontend/` | The web page |
| `tic_tac_toe.py` | The terminal game |
| `tests/` | Automatic tests for the game rules and the API |

## Note

The database password in this project is for local use only. Change it before you put the app on a public server.
