"""The console version of the game: it uses the keyboard (input) and the screen (print).

All the game rules are in game_logic.py. This file only asks questions,
shows the board, and saves the game in the database.
"""
import os

from database import Database
from game_logic import GameError, Player, TicTacToeGame, is_valid_name, is_valid_symbol


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def ask_name():
    while True:
        name = input('Enter your name (letters only): ')
        if is_valid_name(name):
            return name
        print('Invalid name. Please use letters only.')


def ask_symbol(name, taken_symbol=""):
    while True:
        symbol = input(f'{name}, choose your symbol (a single letter): ')
        if not is_valid_symbol(symbol):
            print('Invalid symbol. Please choose a single letter.')
        elif symbol.upper() == taken_symbol:
            print('This symbol is already taken. Please choose another one.')
        else:
            return symbol.upper()


def display_board(board):
    cells = board.board
    for i in range(0, 9, 3):
        print("|".join(cells[i:i + 3]))
        if i < 6:
            print('-' * 5)


class Menu:
    def display_main_menu(self):
        print('Welcome to my X-O game')
        print('1. Start game')
        print('2. Quit game')
        choice = input('Enter your choice (1 or 2): ')
        return choice

    def display_endgame_menu(self):
        menu_text = """
Game over!
1. Restart game
2. Quit game
Enter your choice (1 or 2): """
        choice = input(menu_text)
        return choice


class ConsoleGame:
    def __init__(self):
        self.menu = Menu()
        self.db = Database()
        self.game = None      # a TicTacToeGame (the rules); made after we know the players
        self.game_id = None   # the game's number in the database

    def start_game(self):
        choice = self.menu.display_main_menu()
        if choice == '1':
            self.setup_players()
            self.play_game()
        else:
            self.quit_game()

    def setup_players(self):
        players = []
        taken_symbol = ""
        for number in (1, 2):
            print(f'Player {number}, enter your details')
            name = ask_name()
            symbol = ask_symbol(name, taken_symbol)
            taken_symbol = symbol
            players.append(Player(name, symbol))
            print('-' * 20)
        self.game = TicTacToeGame(players[0], players[1])

    def save_new_game(self):
        self.game_id = self.db.create_game(self.game.players[0], self.game.players[1])
        print(f'(Game {self.game_id} is saved in the database.)')

    def play_game(self):
        self.save_new_game()
        while True:
            self.play_turn()

            if self.game.status != "playing":
                display_board(self.game.board)
                if self.game.status == "won":
                    winner = self.game.winner
                    print(f'{winner.name} ({winner.symbol}) wins!')
                else:
                    print("It's a draw!")

                choice = self.menu.display_endgame_menu()
                if choice == '1':
                    self.restart_game()
                else:
                    self.quit_game()
                    break

    def play_turn(self):
        player = self.game.current_player
        player_number = self.game.current_player_index + 1   # 1 or 2, as in the database
        display_board(self.game.board)
        print(f"{player.name}'s turn ({player.symbol})")
        while True:
            try:
                cell = int(input('Choose a cell (1-9): '))
                self.game.make_move(cell)
                break
            except ValueError:
                print('Please enter a number between 1 and 9.')
            except GameError as error:
                print(f'Invalid move: {error} Try again.')

        # Save this move, and the new state of the game, in the database
        self.db.save_move(
            self.game_id,
            self.game.move_count,
            player_number,
            cell,
            self.game.board.to_text(),
            self.game.current_player_index + 1,
            self.game.status,
            self.game.winner.name if self.game.winner else None,
        )

    def restart_game(self):
        self.game.restart()
        self.save_new_game()

    def quit_game(self):
        print('Thank you for playing!')
        self.db.close()


if __name__ == "__main__":
    console_game = ConsoleGame()
    console_game.start_game()
