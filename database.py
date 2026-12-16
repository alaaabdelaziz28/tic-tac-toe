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
    """Saves and loads games, moves and player accounts in PostgreSQL."""

    def __init__(self):
        # autocommit=True means: every change is saved right away.
        # row_factory=dict_row means: each row comes back as a dictionary,
        # for example {"id": 1, "board": "123456789", ...}, not as a tuple.
        self.conn = psycopg.connect(**DB_SETTINGS, autocommit=True, row_factory=dict_row)

    # ---------- Save (write) ----------

    def create_game(self, player1, player2, player1_id=None, player2_id=None):
        """Saves a new game and returns its id (the game number).

        player1_id and player2_id are the account numbers. None means: a guest.
        """
        row = self.conn.execute(
            """
            INSERT INTO games (player1_name, player1_symbol, player2_name, player2_symbol,
                               player1_id, player2_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (player1.name, player1.symbol, player2.name, player2.symbol,
             player1_id, player2_id),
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

    # ---------- Player accounts ----------

    def create_player(self, username, password_hash):
        """Saves a new account and returns it. Gives UniqueViolation if the username is taken."""
        return self.conn.execute(
            """
            INSERT INTO players (username, password_hash)
            VALUES (%s, %s)
            RETURNING id, username, created_at
            """,
            (username, password_hash),
        ).fetchone()

    def get_player_by_username(self, username):
        """Returns one account, or None. "Ali" and "ali" find the same account."""
        return self.conn.execute(
            "SELECT * FROM players WHERE LOWER(username) = LOWER(%s)",
            (username,),
        ).fetchone()

    def get_leaderboard(self):
        """Returns the 10 best accounts, with their wins, losses and draws.

        We count from the saved games every time, so the numbers are always correct.
        Guests are not in the list, because they have no account.
        """
        # How to read this:
        # - JOIN puts each account next to each game it played, as player 1 or player 2.
        # - "my_number" is the account's number in that game: 1 or 2.
        # - When a game is won, current_player is the number of the winner.
        # - COUNT(*) FILTER (WHERE ...) counts only the games that match.
        # - GROUP BY makes one row for each account.
        return self.conn.execute(
            """
            SELECT username,
                   COUNT(*) FILTER (WHERE status = 'won' AND current_player = my_number) AS wins,
                   COUNT(*) FILTER (WHERE status = 'won' AND current_player <> my_number) AS losses,
                   COUNT(*) FILTER (WHERE status = 'draw') AS draws
            FROM (
                SELECT players.id, players.username, games.status, games.current_player,
                       CASE WHEN games.player1_id = players.id THEN 1 ELSE 2 END AS my_number
                FROM players
                JOIN games ON players.id IN (games.player1_id, games.player2_id)
                WHERE games.status <> 'playing'
            ) AS finished_games
            GROUP BY id, username
            ORDER BY wins DESC, losses, draws DESC, username
            LIMIT 10
            """
        ).fetchall()

    # ---------- Sessions (who is signed in) ----------

    def create_session(self, token_hash, player_id):
        """Saves a sign-in. The key works for 7 days."""
        # Clean up: delete the keys that stopped working.
        self.conn.execute("DELETE FROM sessions WHERE expires_at <= NOW()")
        self.conn.execute(
            """
            INSERT INTO sessions (token_hash, player_id, expires_at)
            VALUES (%s, %s, NOW() + INTERVAL '7 days')
            """,
            (token_hash, player_id),
        )

    def get_player_by_token(self, token_hash):
        """Returns the account that has this key, or None if the key is wrong or too old."""
        return self.conn.execute(
            """
            SELECT players.id, players.username, players.created_at
            FROM sessions
            JOIN players ON players.id = sessions.player_id
            WHERE sessions.token_hash = %s AND sessions.expires_at > NOW()
            """,
            (token_hash,),
        ).fetchone()

    def delete_session(self, token_hash):
        """Deletes one sign-in. After this, the key does not work."""
        self.conn.execute("DELETE FROM sessions WHERE token_hash = %s", (token_hash,))

    def close(self):
        self.conn.close()
