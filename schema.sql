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

-- One row for each player account.
CREATE TABLE IF NOT EXISTS players (
    id             SERIAL PRIMARY KEY,                   -- account number, made by the database
    username       VARCHAR(50) NOT NULL,                 -- the name the player chose
    password_hash  TEXT        NOT NULL,                 -- NOT the password: a long text made from it
    created_at     TIMESTAMP   NOT NULL DEFAULT NOW()    -- when the account was made
);

-- Two accounts cannot have the same username.
-- LOWER changes "Ali" to "ali", so "Ali", "ali" and "ALI" count as the same username.
CREATE UNIQUE INDEX IF NOT EXISTS players_username_unique ON players (LOWER(username));

-- One row for each sign-in. When a player signs in, the server gives a secret key (token).
CREATE TABLE IF NOT EXISTS sessions (
    token_hash  TEXT PRIMARY KEY,                        -- NOT the key: a long text made from it
    player_id   INT       NOT NULL REFERENCES players(id) ON DELETE CASCADE, -- who signed in
    created_at  TIMESTAMP NOT NULL DEFAULT NOW(),        -- when the player signed in
    expires_at  TIMESTAMP NOT NULL                       -- when the key stops working
);

-- Two new columns in "games": which accounts played. Empty (NULL) means: a guest.
-- ALTER TABLE changes a table that already exists. The old games stay, as guest games.
-- ON DELETE SET NULL means: if an account is deleted, its games stay, as guest games.
ALTER TABLE games ADD COLUMN IF NOT EXISTS player1_id INT
    REFERENCES players(id) ON DELETE SET NULL;
ALTER TABLE games ADD COLUMN IF NOT EXISTS player2_id INT
    REFERENCES players(id) ON DELETE SET NULL
    CHECK (player2_id <> player1_id);                    -- an account cannot play against itself
