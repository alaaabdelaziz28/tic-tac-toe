"""Automatic tests for the game rules (game_logic.py).

Run them (in the VS Code terminal):
    .venv\\Scripts\\python -m pytest

These tests do not need Docker or the database.

How a test works:
- It is a function, and its name starts with "test_". pytest finds it and runs it.
- "assert" means: this must be true. If it is not true, the test fails.
"""
import pytest

from game_logic import GameError, Player, TicTacToeGame


# ---------- Helpers: code that many tests use ----------

def new_game():
    return TicTacToeGame(Player("Ali", "X"), Player("Sara", "O"))


def play(game, cells):
    """Plays many moves, one after the other."""
    for cell in cells:
        game.make_move(cell)


# ---------- Turns ----------

def test_first_player_starts():
    game = new_game()
    assert game.current_player.name == "Ali"
    assert game.status == "playing"


def test_players_take_turns():
    game = new_game()
    game.make_move(1)
    assert game.current_player.name == "Sara"
    game.make_move(2)
    assert game.current_player.name == "Ali"


def test_move_puts_the_symbol_on_the_board():
    game = new_game()
    play(game, [5, 1])
    assert game.board.to_text() == "O234X6789"
    assert game.move_count == 2


# ---------- Win and draw ----------

# "parametrize" runs the same test many times, each time with different values.
# Here it runs 8 times: one time for each winning line.
@pytest.mark.parametrize("line", [
    [1, 2, 3], [4, 5, 6], [7, 8, 9],   # rows
    [1, 4, 7], [2, 5, 8], [3, 6, 9],   # columns
    [1, 5, 9], [3, 5, 7],              # diagonals
])
def test_every_line_wins(line):
    other_cells = [cell for cell in range(1, 10) if cell not in line]
    game = new_game()
    # Ali plays the line. Sara plays 2 other cells, between Ali's moves.
    play(game, [line[0], other_cells[0], line[1], other_cells[1], line[2]])
    assert game.status == "won"
    assert game.winner.name == "Ali"


def test_second_player_can_win():
    game = new_game()
    play(game, [1, 4, 2, 5, 9, 6])
    assert game.status == "won"
    assert game.winner.name == "Sara"


def test_full_board_without_a_line_is_a_draw():
    game = new_game()
    play(game, [5, 1, 2, 3, 6, 4, 7, 8, 9])
    assert game.status == "draw"
    assert game.winner is None


def test_win_with_the_last_cell_is_not_a_draw():
    game = new_game()
    play(game, [1, 2, 5, 3, 6, 4, 8, 7, 9])   # the board is full AND Ali has 1, 5, 9
    assert game.status == "won"
    assert game.winner.name == "Ali"


# ---------- Moves that are not allowed ----------

# "with pytest.raises(GameError)" means: the code inside MUST give a GameError.
# If there is no error, the test fails. "match" checks the words in the error.

def test_taken_cell_is_refused():
    game = new_game()
    game.make_move(5)
    with pytest.raises(GameError, match="already taken"):
        game.make_move(5)
    # The bad move changed nothing: it is still Sara's turn.
    assert game.board.to_text() == "1234X6789"
    assert game.current_player.name == "Sara"


@pytest.mark.parametrize("cell", [0, 10, -1])
def test_cell_outside_the_board_is_refused(cell):
    game = new_game()
    with pytest.raises(GameError, match="from 1 to 9"):
        game.make_move(cell)


def test_move_after_the_end_is_refused():
    game = new_game()
    play(game, [1, 4, 2, 5, 3])
    with pytest.raises(GameError, match="already finished"):
        game.make_move(9)


# ---------- Players ----------

@pytest.mark.parametrize("name", ["", "Ali2", "Ali Ahmed"])
def test_bad_name_is_refused(name):
    with pytest.raises(GameError, match="Invalid name"):
        Player(name, "X")


@pytest.mark.parametrize("symbol", ["", "5", "XY"])
def test_bad_symbol_is_refused(symbol):
    with pytest.raises(GameError, match="Invalid symbol"):
        Player("Ali", symbol)


def test_arabic_name_is_allowed():
    assert Player("علي", "X").name == "علي"


def test_small_letter_becomes_a_big_letter():
    assert Player("Ali", "x").symbol == "X"


def test_same_symbol_is_refused():
    with pytest.raises(GameError, match="different symbols"):
        TicTacToeGame(Player("Ali", "X"), Player("Sara", "x"))


# ---------- Saved games and restart ----------

def test_saved_game_can_continue():
    # This is how the API loads a game from the database.
    game = TicTacToeGame(Player("Ali", "X"), Player("Sara", "O"), "X2O456789", 0)
    assert game.status == "playing"
    game.make_move(5)
    assert game.board.to_text() == "X2O4X6789"


def test_saved_finished_game_is_still_finished():
    game = TicTacToeGame(Player("Ali", "X"), Player("Sara", "O"), "XXXOO6789", 0)
    assert game.status == "won"
    assert game.winner.name == "Ali"


def test_restart_gives_an_empty_board():
    game = new_game()
    play(game, [1, 4, 2, 5, 3])
    game.restart()
    assert game.board.to_text() == "123456789"
    assert game.status == "playing"
    assert game.winner is None
    assert game.current_player.name == "Ali"
