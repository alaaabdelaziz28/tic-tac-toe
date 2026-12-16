"""The backend API for the Tic-Tac-Toe game.

Start the server (in the VS Code terminal):
    .venv\\Scripts\\fastapi dev api.py

Then open in your browser:
    http://localhost:8000        -> endpoint 1
    http://localhost:8000/docs   -> the test page
"""
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field, field_validator

from database import Database
from game_logic import GameError, Player, TicTacToeGame, is_valid_name, is_valid_symbol

# Make the application. "app" is the server. Every endpoint is added to it.
# title and description are shown at the top of the /docs page.
app = FastAPI(
    title="Tic-Tac-Toe API",
    description="Create games, play moves, and read the history of every game.",
)


# =====================================================================
# Pydantic models: they describe the FORM of the JSON data.
# =====================================================================

class NewGameRequest(BaseModel):
    """The body of POST /games: what the client must send to create a game."""

    player1_name: str
    player1_symbol: str
    player2_name: str
    player2_symbol: str

    # A validator is a check that Pydantic runs on a field.
    # If it raises ValueError, FastAPI answers with code 422 and the message.
    # We use the SAME rules as the console game (from game_logic.py).
    @field_validator("player1_name", "player2_name")
    @classmethod
    def check_name(cls, name):
        if not is_valid_name(name):
            raise ValueError("a name must have letters only (no numbers, no spaces)")
        if len(name) > 50:
            raise ValueError("a name can have at most 50 letters")
        return name

    @field_validator("player1_symbol", "player2_symbol")
    @classmethod
    def check_symbol(cls, symbol):
        if not is_valid_symbol(symbol):
            raise ValueError("a symbol must be exactly one letter")
        return symbol.upper()


class GameResponse(BaseModel):
    """The form of one game in a response. It has the same fields as the "games" table."""

    id: int
    player1_name: str
    player1_symbol: str
    player2_name: str
    player2_symbol: str
    board: str
    current_player: int
    status: str
    winner: str | None   # "str | None" means: a text, or no value (null in JSON)
    created_at: datetime


class MoveRequest(BaseModel):
    """The body of POST /games/{game_id}/moves: which cell to play."""

    # Field(ge=1, le=9) means: "greater than or equal to 1" and "less than or equal to 9".
    # Pydantic refuses every other number with code 422. No extra code is needed.
    cell: int = Field(ge=1, le=9, description="The cell to play, from 1 to 9")


class MoveResponse(BaseModel):
    """The form of one move in the history. It has the same fields as the "moves" table."""

    move_number: int
    player: int
    cell: int
    created_at: datetime


# =====================================================================
# Database connection for each request
# =====================================================================

def get_db():
    """Opens a database connection for one request, and closes it after the response.

    FastAPI calls this function by itself for every endpoint that has
    "db: Database = Depends(get_db)" in its parameters. This is called a "dependency".
    """
    db = Database()
    try:
        yield db      # the endpoint runs here, with this db
    finally:
        db.close()    # this always runs at the end, even if there was an error


def get_game_or_404(db, game_id):
    """Loads one game. If it does not exist, stops the request with code 404."""
    game = db.get_game(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
    return game


# =====================================================================
# Endpoints
# =====================================================================

# Endpoint 1: GET /
# @app.get("/") is a "decorator". It connects the function under it to an endpoint:
# "when a GET request comes to the path /, run this function".
@app.get("/")
def check_server():
    """Check that the server is running."""
    return {"message": "Tic-Tac-Toe API is running"}


# Endpoint 2: POST /games
# - "request: NewGameRequest" means: read the body, and check it with NewGameRequest.
# - response_model=GameResponse: the answer has the form of GameResponse.
# - status_code=201: "Created", because this endpoint creates something new.
@app.post("/games", response_model=GameResponse, status_code=201)
def create_game(request: NewGameRequest, db: Database = Depends(get_db)):
    """Create a new game for two players."""
    player1 = Player(request.player1_name, request.player1_symbol)
    player2 = Player(request.player2_name, request.player2_symbol)

    # TicTacToeGame checks the rule "the two symbols must be different".
    # If the rule is broken, we answer with code 400 and the rule's message.
    try:
        TicTacToeGame(player1, player2)
    except GameError as error:
        raise HTTPException(status_code=400, detail=str(error))

    game_id = db.create_game(player1, player2)
    return db.get_game(game_id)


# Endpoint 3: GET /games
# list[GameResponse] means: the answer is a list, and each item has the form of GameResponse.
@app.get("/games", response_model=list[GameResponse])
def list_games(db: Database = Depends(get_db)):
    """List all games. The newest game is first."""
    return db.list_games()


# Endpoint 4: GET /games/{game_id}
# {game_id} is a path parameter. "game_id: int" means: it must be a whole number.
# If the client sends /games/abc, FastAPI answers with code 422 by itself.
@app.get("/games/{game_id}", response_model=GameResponse)
def get_game(game_id: int, db: Database = Depends(get_db)):
    """Show one game: the board, whose turn it is, the status and the winner."""
    return get_game_or_404(db, game_id)


# Endpoint 5: POST /games/{game_id}/moves
# The client sends only the cell. The server already knows whose turn it is,
# because "current_player" is saved in the database.
@app.post("/games/{game_id}/moves", response_model=GameResponse)
def play_move(game_id: int, request: MoveRequest, db: Database = Depends(get_db)):
    """Play one move for the player whose turn it is. Returns the updated game."""
    # 1. Load the saved game from the database (404 if it does not exist).
    row = get_game_or_404(db, game_id)

    # 2. Build the game object again from the saved data.
    #    In the database, current_player is 1 or 2. In the game object, the index is 0 or 1.
    player1 = Player(row["player1_name"], row["player1_symbol"])
    player2 = Player(row["player2_name"], row["player2_symbol"])
    game = TicTacToeGame(player1, player2, row["board"], row["current_player"] - 1)

    # 3. Play the move with the game rules. A broken rule -> code 400 with the rule's message.
    player_number = game.current_player_index + 1   # who is playing now: 1 or 2
    try:
        game.make_move(request.cell)
    except GameError as error:
        raise HTTPException(status_code=400, detail=str(error))

    # 4. Save the move and the new state of the game, together.
    try:
        db.save_move(
            game_id,
            game.move_count,
            player_number,
            request.cell,
            game.board.to_text(),
            game.current_player_index + 1,
            game.status,
            game.winner.name if game.winner else None,
        )
    except UniqueViolation:
        # This happens only if two requests for the same game come at the same moment:
        # the first one saved its move, so this one is based on an old board.
        raise HTTPException(
            status_code=409,
            detail="Another move was saved at the same time. Load the game again and retry.",
        )

    # 5. Send back the updated game, as it is now in the database.
    return db.get_game(game_id)


# Endpoint 6: GET /games/{game_id}/moves
@app.get("/games/{game_id}/moves", response_model=list[MoveResponse])
def list_moves(game_id: int, db: Database = Depends(get_db)):
    """Show all the moves of one game, in the order they were played."""
    get_game_or_404(db, game_id)   # 404 if the game does not exist
    return db.get_moves(game_id)


# =====================================================================
# The web page (frontend)
# =====================================================================

# Send the files in the "frontend" folder at the address /play/.
# - Path(__file__).parent is the folder of this file (oop), so the server finds
#   the "frontend" folder even if you start it from another folder.
# - html=True means: for the address /play/, send the file index.html.
# This line is at the END of the file, after all the API endpoints.
FRONTEND_FOLDER = Path(__file__).parent / "frontend"
app.mount("/play", StaticFiles(directory=FRONTEND_FOLDER, html=True), name="frontend")
