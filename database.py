import os

import psycopg
from psycopg.rows import dict_row

# Connection details. They must be the same as in docker-compose.yml.
#
# "host" is the computer where the database is:
# - On your computer (no Docker): 127.0.0.1, which means "this computer".
# - Inside Docker: docker-compose.yml sets DB_HOST to "db", the name of the database there.
# os.environ.get("DB_HOST", "127.0.0.1") means: use DB_HOST if it is set. If not, use 127.0.0.1.
DB_SETTINGS = {
    "host": os.environ.get("DB_HOST", "127.0.0.1"),
    "port": 5432,
    "dbname": "tictactoe",
    "user": "tictactoe_user",
    "password": "tictactoe_pass",
}


class Database:
    """Saves and loads games and moves in PostgreSQL."""

    def __init__(self):
        # autocommit=True means: every change is saved right away.
        # row_factory=dict_row means: each row comes back as a dictionary,
        # for example {"id": 1, "board": "123456789", ...}, not as a tuple.
        self.conn = psycopg.connect(**DB_SETTINGS, autocommit=True, row_factory=dict_row)

    # ---------- Save (write) ----------

    def create_game(self, player1, player2):
        """Saves a new game and returns its id (the game number)."""
        row = self.conn.execute(
            """
            INSERT INTO games (player1_name, player1_symbol, player2_name, player2_symbol)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (player1.name, player1.symbol, player2.name, player2.symbol),
        ).fetchone()
        return row["id"]

    def save_move(self, game_id, move_number, player_number, cell,
                  board_text, current_player, status="playing", winner_name=None):
        """Saves one move, and saves the new state of the game:
        the board, whose turn it is, the status ('playing', 'won' or 'draw') and the winner.
        """
        # A transaction means: save all changes together, or save nothing.
        # So the database never has the new move without the new board and status.
        with self.conn.transaction():
            self.conn.execute(
                """
                INSERT INTO moves (game_id, move_number, player, cell)
                VALUES (%s, %s, %s, %s)
                """,
                (game_id, move_number, player_number, cell),
            )
            self.conn.execute(
                """
                UPDATE games
                SET board = %s, current_player = %s, status = %s, winner = %s
                WHERE id = %s
                """,
                (board_text, current_player, status, winner_name, game_id),
            )

    # ---------- Load (read) ----------

    def get_game(self, game_id):
        """Returns one game as a dictionary, or None if there is no game with this id."""
        return self.conn.execute(
            "SELECT * FROM games WHERE id = %s",
            (game_id,),
        ).fetchone()

    def list_games(self):
        """Returns all games as a list of dictionaries. The newest game is first."""
        return self.conn.execute(
            "SELECT * FROM games ORDER BY id DESC"
        ).fetchall()

    def get_moves(self, game_id):
        """Returns all moves of one game, in the order they were played."""
        return self.conn.execute(
            """
            SELECT move_number, player, cell, created_at
            FROM moves
            WHERE game_id = %s
            ORDER BY move_number
            """,
            (game_id,),
        ).fetchall()

    def close(self):
        self.conn.close()
