-- Tables for the Tic-Tac-Toe game.
-- Run this file again any time: "IF NOT EXISTS" means it will not break tables that already exist.

-- One row for each game.
CREATE TABLE IF NOT EXISTS games (
    id              SERIAL PRIMARY KEY,                      -- game number (1, 2, 3, ...), made by the database
    player1_name    VARCHAR(50) NOT NULL,                    -- first player's name
    player1_symbol  CHAR(1)     NOT NULL,                    -- first player's letter, for example 'X'
    player2_name    VARCHAR(50) NOT NULL,                    -- second player's name
    player2_symbol  CHAR(1)     NOT NULL,                    -- second player's letter, for example 'O'
    board           VARCHAR(9)  NOT NULL DEFAULT '123456789', -- the 9 cells; a number means the cell is empty
    current_player  INT         NOT NULL DEFAULT 1,          -- whose turn it is: 1 or 2
    winner          VARCHAR(50),                             -- winner's name; empty while nobody has won
    status          VARCHAR(20) NOT NULL DEFAULT 'playing',  -- 'playing', 'won' or 'draw'
    created_at      TIMESTAMP   NOT NULL DEFAULT NOW(),      -- when the game started

    CHECK (player1_symbol <> player2_symbol),                -- the two players cannot use the same letter
    CHECK (current_player IN (1, 2)),
    CHECK (status IN ('playing', 'won', 'draw'))
);

-- One row for each move. This keeps the history of every game.
CREATE TABLE IF NOT EXISTS moves (
    id           SERIAL PRIMARY KEY,                               -- move number in the whole table
    game_id      INT NOT NULL REFERENCES games(id) ON DELETE CASCADE, -- which game this move belongs to
    move_number  INT NOT NULL,                                     -- 1st move, 2nd move, ... in this game
    player       INT NOT NULL,                                     -- who played: 1 or 2
    cell         INT NOT NULL,                                     -- which cell: 1 to 9
    created_at   TIMESTAMP NOT NULL DEFAULT NOW(),                 -- when the move was made

    CHECK (player IN (1, 2)),
    CHECK (cell BETWEEN 1 AND 9),
    UNIQUE (game_id, move_number),                                 -- a game cannot have two "move 3"s
    UNIQUE (game_id, cell)                                         -- a cell can be used only one time in a game
);
