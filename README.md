# Tic-Tac-Toe

A full-stack Tic-Tac-Toe game for two players on one screen. Every game and every move is saved in a database.

## Features

- Play in the browser, with your own names and letters
- Refresh the page without losing the game
- See past games and their moves, and continue unfinished games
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

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/` | Check that the server is running |
| POST | `/games` | Create a game |
| GET | `/games` | List all games |
| GET | `/games/{game_id}` | Show one game |
| POST | `/games/{game_id}/moves` | Play a move |
| GET | `/games/{game_id}/moves` | List the moves of a game |

## Files

| File | Purpose |
|---|---|
| `game_logic.py` | Game rules, used by both the API and the terminal game |
| `api.py` | API endpoints, and serves the web page |
| `database.py` | Saves and loads games |
| `schema.sql` | Database tables |
| `frontend/` | The web page |
| `tic_tac_toe.py` | The terminal game |

## Note

The database password in this project is for local use only. Change it before you put the app on a public server.
