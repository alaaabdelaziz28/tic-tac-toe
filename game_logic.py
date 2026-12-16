"""The rules of Tic-Tac-Toe.

This file has NO input() and NO print().
It only knows the rules. Other files decide how to talk to the user:
- tic_tac_toe.py uses the keyboard and the screen (console game).
- api.py (next steps) will use web requests.
Both use the SAME rules from this file.
"""


class GameError(Exception):
    """Raised when someone tries to break a game rule.

    Example: playing a cell that is already taken.
    The message tells what went wrong, for example "Cell 5 is already taken".
    """


def is_valid_name(name):
    """A name must have letters only (no numbers, no spaces)."""
    return name.isalpha()


def is_valid_symbol(symbol):
    """A symbol must be exactly one letter."""
    return symbol.isalpha() and len(symbol) == 1


class Player:
    def __init__(self, name, symbol):
        if not is_valid_name(name):
            raise GameError(f'Invalid name "{name}". Please use letters only.')
        if not is_valid_symbol(symbol):
            raise GameError(f'Invalid symbol "{symbol}". Please use a single letter.')
        self.name = name
        self.symbol = symbol.upper()


class Board:
    EMPTY_BOARD = "123456789"

    def __init__(self, board_text=EMPTY_BOARD):
        # The board is a list of 9 cells. A number means "this cell is empty".
        # board_text lets us rebuild a board that was saved in the database,
        # for example "X2O456789".
        self.board = list(board_text)

    def update_board(self, choice, symbol):
        if self.is_valid_move(choice):
            self.board[choice - 1] = symbol
            return True
        return False

    def is_valid_move(self, choice):
        return self.board[choice - 1].isdigit()

    def is_full(self):
        return all(not cell.isdigit() for cell in self.board)

    def reset_board(self):
        self.board = list(self.EMPTY_BOARD)

    def to_text(self):
        """The board as one text, ready to save in the database. Example: "X2O456789"."""
        return "".join(self.board)


class TicTacToeGame:
    WIN_COMBINATIONS = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],  # rows
        [0, 3, 6], [1, 4, 7], [2, 5, 8],  # columns
        [0, 4, 8], [2, 4, 6],             # diagonals
    ]

    def __init__(self, player1, player2, board_text=Board.EMPTY_BOARD, current_player_index=0):
        if player1.symbol == player2.symbol:
            raise GameError('The two players must use different symbols.')
        self.players = [player1, player2]
        self.board = Board(board_text)
        self.current_player_index = current_player_index
        # status is "playing", "won" or "draw". winner is a Player, or None.
        self.status = "playing"
        self.winner = None
        # If the board came from the database, it may already be finished.
        self.update_status()

    @property
    def current_player(self):
        """The player whose turn it is now."""
        return self.players[self.current_player_index]

    @property
    def move_count(self):
        """How many moves were played. Each cell that is not a number is one move."""
        return sum(1 for cell in self.board.board if not cell.isdigit())

    def make_move(self, cell):
        """Plays the current player's symbol in this cell (1 to 9).

        Raises GameError if the move breaks a rule.
        After a good move: checks for a win or a draw, then gives the turn
        to the other player (only if the game is still being played).
        """
        if self.status != "playing":
            raise GameError('This game is already finished.')
        if not 1 <= cell <= 9:
            raise GameError('The cell must be a number from 1 to 9.')
        if not self.board.update_board(cell, self.current_player.symbol):
            raise GameError(f'Cell {cell} is already taken.')

        self.update_status()
        if self.status == "playing":
            self.switch_player()

    def update_status(self):
        winning_symbol = self.check_win()
        if winning_symbol is not None:
            self.status = "won"
            self.winner = self.find_player_by_symbol(winning_symbol)
        elif self.board.is_full():
            self.status = "draw"
        else:
            self.status = "playing"

    def check_win(self):
        """Returns the winning symbol (for example "X"), or None if nobody has won."""
        cells = self.board.board
        for a, b, c in self.WIN_COMBINATIONS:
            if cells[a] == cells[b] == cells[c]:
                return cells[a]
        return None

    def find_player_by_symbol(self, symbol):
        for player in self.players:
            if player.symbol == symbol:
                return player
        return None

    def switch_player(self):
        self.current_player_index = 1 - self.current_player_index

    def restart(self):
        self.board.reset_board()
        self.current_player_index = 0
        self.status = "playing"
        self.winner = None
