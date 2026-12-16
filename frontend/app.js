// What happens when the user does something on the page.
//
// This file does NOT know the game rules. It only:
//   1. sends what the user did to the API, and
//   2. shows what the API answers.

// ---------- Find the elements we need (by their id in index.html) ----------
// "const" makes a variable that always keeps the same value.

const setupForm = document.getElementById("setup-form");
const setupError = document.getElementById("setup-error");
const startButton = document.getElementById("start-button");

const accountForm = document.getElementById("account-form");
const accountTitle = document.getElementById("account-title");
const accountUsername = document.getElementById("account-username");
const accountPassword = document.getElementById("account-password");
const accountError = document.getElementById("account-error");
const logInButton = document.getElementById("log-in-button");
const signUpButton = document.getElementById("sign-up-button");
const cancelButton = document.getElementById("cancel-button");

const gameArea = document.getElementById("game-area");
const gameTitle = document.getElementById("game-title");
const gameMessage = document.getElementById("game-message");
const gameError = document.getElementById("game-error");
const cells = document.querySelectorAll(".cell");   // all 9 cells, as a list
const restartButton = document.getElementById("restart-button");
const newPlayersButton = document.getElementById("new-players-button");

const listsArea = document.getElementById("lists-area");   // both lists: best players and past games
const leaderboardMessage = document.getElementById("leaderboard-message");
const leaderboardTable = document.getElementById("leaderboard-table");
const leaderboardRows = document.getElementById("leaderboard-rows");
const leaderboardError = document.getElementById("leaderboard-error");
const historyMessage = document.getElementById("history-message");
const historyList = document.getElementById("history-list");
const historyError = document.getElementById("history-error");

// The game that is on the screen now: the last answer of the API.
// "let" makes a variable that can change. "null" is like None in Python.
let currentGame = null;

// The signed-in players. accounts[1] is player 1 and accounts[2] is player 2.
// Each one is {token: "the key", player: {id: 1, username: "Ali", ...}}, or null for a guest.
const accounts = { 1: loadAccount(1), 2: loadAccount(2) };

// Who is using the account boxes now: player 1 or player 2.
let accountPlayerNumber = 1;

// ---------- Talk to the API ----------

// Sends one request and waits for the answer.
// - path: for example "/games"
// - body: the data to send. With a body we send POST, without a body we send GET.
// - errorElement: where to write the error, if there is one.
// - token: the key of a signed-in player. Only /logout needs it here.
// Returns the data from the answer (a game or a list), or null if something went wrong.
async function sendRequest(path, body, errorElement, token = null) {
    errorElement.textContent = "";   // remove the old error

    const options = { headers: {} };   // without more options, this is a GET request
    if (body) {
        options.method = "POST";
        options.headers["Content-Type"] = "application/json";   // "I am sending JSON"
        options.body = JSON.stringify(body);                    // change the object to JSON text
    }
    if (token) {
        options.headers["Authorization"] = `Bearer ${token}`;
    }

    try {
        const response = await fetch(path, options);
        if (response.ok) {
            // "ok" means the code is 200 to 299: the request worked.
            return await response.json();
        }
        errorElement.textContent = await readError(response);
    } catch (error) {
        // We come here when there is no answer at all.
        console.log("Request failed:", error);
        errorElement.textContent = "Cannot reach the server. Is it running?";
    }
    return null;
}

// ---------- Player accounts ----------

// localStorage is a small place in the browser where a page can save text.
// The text stays there after F5, and after you close the browser.
// We save the key there, but NEVER the password.
function loadAccount(playerNumber) {
    return JSON.parse(localStorage.getItem(`player${playerNumber}`));   // null if nothing is saved
}

// Signs a player in on this page. With null, the player becomes a guest.
function setAccount(playerNumber, account) {
    accounts[playerNumber] = account;
    if (account) {
        localStorage.setItem(`player${playerNumber}`, JSON.stringify(account));
    } else {
        localStorage.removeItem(`player${playerNumber}`);
    }
    showAccount(playerNumber);
}

// In the form: shows the username of a signed-in player, or the name box of a guest.
function showAccount(playerNumber) {
    const account = accounts[playerNumber];
    document.getElementById(`player${playerNumber}-guest`).hidden = account !== null;
    document.getElementById(`player${playerNumber}-account`).hidden = account === null;
    document.getElementById(`player${playerNumber}-username`).textContent =
        account ? account.player.username : "";
}

// Asks the API if the saved key still works. A key stops working after 7 days.
async function checkAccount(playerNumber) {
    const account = accounts[playerNumber];
    if (!account) {
        return;
    }
    try {
        const response = await fetch("/me", { headers: { Authorization: `Bearer ${account.token}` } });
        // 401 means: the key does not work. The second check is for a player who
        // signed in again while we were waiting: we must not remove the new key.
        if (response.status === 401 && accounts[playerNumber] === account) {
            setAccount(playerNumber, null);
        }
    } catch (error) {
        // No answer from the server. We do not know if the key is good, so we keep it.
        console.log("Could not check the key:", error);
    }
}

// Shows the account boxes for one player.
function openAccountForm(playerNumber) {
    accountPlayerNumber = playerNumber;
    accountTitle.textContent = `Player ${playerNumber}: sign in or sign up`;
    accountForm.reset();
    accountError.textContent = "";

    setupForm.hidden = true;
    listsArea.hidden = true;
    accountForm.hidden = false;
    accountUsername.focus();         // put the typing line in the first box
}

// Goes back to the form. The names and symbols that were typed are still there.
function closeAccountForm() {
    accountForm.reset();             // do not keep the password on the page
    setupError.textContent = "";
    accountForm.hidden = true;
    setupForm.hidden = false;
    listsArea.hidden = false;
}

// Signs in. If isNew is true, it makes the account first.
async function signIn(isNew) {
    const data = {
        username: accountUsername.value.trim(),
        password: accountPassword.value,     // no trim(): a space can be part of a password
    };

    turnAccountButtons(false);
    let account = null;
    // For a new account: sign up first. If that gives an error, do not sign in.
    if (!isNew || await sendRequest("/players", data, accountError)) {
        account = await sendRequest("/login", data, accountError);
    }

    if (account) {
        const otherNumber = accountPlayerNumber === 1 ? 2 : 1;
        const other = accounts[otherNumber];
        if (other && other.player.id === account.player.id) {
            // One account cannot be both players. We do not need this new key, so we stop it.
            await sendRequest("/logout", {}, accountError, account.token);
            accountError.textContent = `${account.player.username} is already signed in as Player ${otherNumber}.`;
        } else {
            setAccount(accountPlayerNumber, account);
            closeAccountForm();
        }
    }
    turnAccountButtons(true);
}

async function signOut(playerNumber) {
    const answer = await sendRequest("/logout", {}, setupError, accounts[playerNumber].token);
    if (answer) {
        setAccount(playerNumber, null);
    } else {
        await checkAccount(playerNumber);    // maybe the key was already too old
    }
}

// true: the buttons can be clicked. false: they cannot, while we wait for the API.
function turnAccountButtons(on) {
    logInButton.disabled = !on;
    signUpButton.disabled = !on;
    cancelButton.disabled = !on;
}

// ---------- Start a game ----------

async function startGame(event) {
    // Normally, the browser loads the page again when a form is sent. We stop that.
    event.preventDefault();

    // Read the 4 boxes. ".value" is the text inside a box.
    // ".trim()" removes spaces at the start and at the end.
    const players = {
        player1_name: document.getElementById("player1-name").value.trim(),
        player1_symbol: document.getElementById("player1-symbol").value.trim(),
        player2_name: document.getElementById("player2-name").value.trim(),
        player2_symbol: document.getElementById("player2-symbol").value.trim(),
    };

    // A signed-in player: use the username, and send the key.
    // players["player1_name"] is the same as players.player1_name.
    for (const number of [1, 2]) {
        if (accounts[number]) {
            players[`player${number}_name`] = accounts[number].player.username;
            players[`player${number}_token`] = accounts[number].token;
        }
    }

    startButton.disabled = true;     // no second click while we wait for the answer
    const game = await sendRequest("/games", players, setupError);
    startButton.disabled = false;

    if (game) {                      // null means there was an error
        showGame(game);
    } else {
        // Maybe a key is too old. Then that player becomes a guest, and can sign in again.
        await Promise.all([checkAccount(1), checkAccount(2)]);
    }
}

// ---------- Play a move ----------

async function playMove(cellNumber) {
    turnOffGameButtons();

    // Send only the cell number. The server knows whose turn it is.
    const game = await sendRequest(`/games/${currentGame.id}/moves`, { cell: cellNumber }, gameError);

    // "game || currentGame" means: the new game, or the old one if there was an error.
    // showGame also turns the buttons on again.
    showGame(game || currentGame);
}

// ---------- Restart: a new game with the same players ----------

async function restartGame() {
    const samePlayers = {
        player1_name: currentGame.player1_name,
        player1_symbol: currentGame.player1_symbol,
        player2_name: currentGame.player2_name,
        player2_symbol: currentGame.player2_symbol,
    };

    // If an account played this game, that player must still be signed in.
    // If not, the new game would not count for them, so we stop and tell them.
    for (const number of [1, 2]) {
        const accountId = currentGame[`player${number}_id`];
        if (accountId === null) {
            continue;                // a guest: go to the next player
        }
        const account = [accounts[1], accounts[2]].find((item) => item && item.player.id === accountId);
        if (!account) {
            const name = currentGame[`player${number}_name`];
            gameError.textContent = `${name} is not signed in. Click New Players to sign in.`;
            return;
        }
        samePlayers[`player${number}_token`] = account.token;
    }

    turnOffGameButtons();
    const game = await sendRequest("/games", samePlayers, gameError);
    showGame(game || currentGame);
    if (!game) {
        await Promise.all([checkAccount(1), checkAccount(2)]);   // maybe a key is too old
    }
}

// ---------- New Players: go back to the form ----------
// Players who are signed in stay signed in.

function showForm() {
    currentGame = null;
    setupForm.reset();               // empty names, and the symbols X and O again
    setupError.textContent = "";
    gameError.textContent = "";
    saveGameInAddress(null);

    gameArea.hidden = true;
    setupForm.hidden = false;
    showLists();
}

// ---------- The two lists under the form ----------

function showLists() {
    listsArea.hidden = false;
    showLeaderboard();
    showHistory();
}

// ---------- Best players ----------

// Gets the best players from the API, and makes one row for each player.
// The API counts and sorts. The page only shows the answer.
async function showLeaderboard() {
    const players = await sendRequest("/leaderboard", null, leaderboardError);
    if (!players) {
        return;                      // there was an error, and it is on the page now
    }

    leaderboardMessage.textContent = players.length === 0
        ? "Nobody is here yet. Sign in and finish a game!"
        : "Only games of signed-in players count.";
    leaderboardTable.hidden = players.length === 0;

    leaderboardRows.replaceChildren(...players.map((player) => {
        const row = document.createElement("tr");
        for (const value of [player.username, player.wins, player.losses, player.draws]) {
            const box = document.createElement("td");   // <td> is one cell of the table
            box.textContent = value;
            row.append(box);
        }
        return row;
    }));
}

// ---------- Past games ----------

// Gets all games from the API and shows them in a list. The newest game is first.
async function showHistory() {
    const games = await sendRequest("/games", null, historyError);
    if (!games) {
        return;                      // there was an error, and it is on the page now
    }

    historyMessage.textContent = games.length === 0
        ? "No games yet. Start your first game!"
        : "Click a game to see its moves.";

    // map() makes one element for each game. replaceChildren() puts them in the list
    // and removes the old ones.
    historyList.replaceChildren(...games.map(makeHistoryItem));
}

// Makes the HTML of one game in the list:
// <details>
//     <summary>Game 3: Ali (X) vs Sara (O) <span>Ali (X) won - 16/12/2026, 14:30</span></summary>
//     <div> the moves are added here when the user opens it </div>
// </details>
function makeHistoryItem(game) {
    const details = document.createElement("details");   // createElement makes a new element
    const summary = document.createElement("summary");
    const result = document.createElement("span");
    const content = document.createElement("div");

    let resultText = "Not finished";
    if (game.status === "won") {
        resultText = `${playerText(game, game.current_player)} won`;
    } else if (game.status === "draw") {
        resultText = "Draw";
    }

    // The database saves the time in UTC (the world's standard time).
    // "Z" means UTC. With it, the browser changes the time to your local time.
    const date = new Date(game.created_at + "Z");
    const dateText = date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

    summary.textContent = gameText(game);
    result.className = "game-result";
    result.textContent = `${resultText} - ${dateText}`;
    summary.append(result);          // append() puts an element inside another element
    details.append(summary, content);

    // "toggle" happens when the user opens or closes this game.
    details.addEventListener("toggle", () => {
        if (details.open) {
            showMoves(game, content);
        }
    });
    return details;
}

// Gets the moves of one game, and shows them in order.
async function showMoves(game, content) {
    const moves = await sendRequest(`/games/${game.id}/moves`, null, historyError);
    if (!moves) {
        return;
    }

    // <ol> is a list with numbers: 1, 2, 3, ... Each line in it is an <li>.
    const list = document.createElement("ol");
    moves.forEach((move) => {
        const line = document.createElement("li");
        line.textContent = `${playerText(game, move.player)}: cell ${move.cell}`;
        list.append(line);
    });

    const openButton = document.createElement("button");
    openButton.type = "button";
    openButton.className = "second-button";
    openButton.textContent = game.status === "playing" ? "Continue this game" : "Show the board";
    openButton.addEventListener("click", () => openOldGame(game.id));

    content.replaceChildren(list, openButton);
}

// Shows an old game on the board.
async function openOldGame(gameId) {
    const game = await sendRequest(`/games/${gameId}`, null, historyError);
    if (game) {
        showGame(game);
    }
}

// ---------- Keep the game after F5 ----------

// Puts the game's number in the address: /play/?game=3
// With null, it removes the number: /play/
// replaceState changes the address WITHOUT loading the page again.
function saveGameInAddress(gameId) {
    const address = gameId === null ? "/play/" : `/play/?game=${gameId}`;
    history.replaceState(null, "", address);
}

// Runs one time, when the page opens.
async function openPage() {
    for (const number of [1, 2]) {
        showAccount(number);
        checkAccount(number);        // no "await": the page does not wait for this answer
    }

    // Read the number after "?game=" in the address. It is null if there is none.
    const gameId = new URLSearchParams(location.search).get("game");
    if (gameId === null) {
        showLists();                 // no number: show the form and the two lists
        return;
    }

    setupForm.hidden = true;         // do not show the form while we wait
    const game = await sendRequest(`/games/${encodeURIComponent(gameId)}`, null, setupError);
    if (game) {
        showGame(game);
    } else {
        setupForm.hidden = false;    // show the form, with the error under it
        showLists();
    }
}

// ---------- Small helpers: text that we need in more than one place ----------

// For example "Ali (X)". playerNumber is 1 or 2.
function playerText(game, playerNumber) {
    return playerNumber === 1
        ? `${game.player1_name} (${game.player1_symbol})`
        : `${game.player2_name} (${game.player2_symbol})`;
}

// For example "Game 3: Ali (X) vs Sara (O)".
function gameText(game) {
    return `Game ${game.id}: ${playerText(game, 1)} vs ${playerText(game, 2)}`;
}

// ---------- Show a game ----------

// "game" is the answer of the API, for example:
// {id: 1, player1_name: "Ali", ..., board: "123456789", current_player: 1, status: "playing"}
function showGame(game) {
    currentGame = game;              // remember it, because playMove needs the game's id
    saveGameInAddress(game.id);

    gameTitle.textContent = gameText(game);

    // Draw the 9 cells. index goes from 0 to 8.
    cells.forEach((cell, index) => {
        const value = game.board[index];
        const isEmpty = value >= "1" && value <= "9";   // a number means: empty cell

        cell.textContent = isEmpty ? "" : value;        // like Python: "" if isEmpty else value
        // The color: add the class if the second value is true, remove it if false.
        cell.classList.toggle("player1", value === game.player1_symbol);
        cell.classList.toggle("player2", value === game.player2_symbol);
        // A cell can be clicked only if it is empty AND the game is not finished.
        cell.disabled = !isEmpty || game.status !== "playing";
    });
    restartButton.disabled = false;
    newPlayersButton.disabled = false;

    // The current player, for example "Ali (X)".
    // When a game is won, the API does not change the turn. So this is also the winner.
    const player = playerText(game, game.current_player);

    // The API tells us the status. The page does not check for a winner.
    if (game.status === "won") {
        gameMessage.textContent = `${player} wins!`;
    } else if (game.status === "draw") {
        gameMessage.textContent = "It's a draw!";
    } else {
        gameMessage.textContent = `Turn: ${player}`;
    }

    // Hide the form and the two lists, and show the game.
    setupForm.hidden = true;
    listsArea.hidden = true;
    gameArea.hidden = false;
}

// Turns off the cells and the 2 buttons while we wait for the API.
// So a fast second click does nothing.
function turnOffGameButtons() {
    cells.forEach((cell) => { cell.disabled = true; });
    restartButton.disabled = true;
    newPlayersButton.disabled = true;
}

// ---------- Errors ----------

// Names that are easy to read, for the fields in a 422 error.
const FIELD_NAMES = {
    player1_name: "Player 1 name",
    player1_symbol: "Player 1 symbol",
    player2_name: "Player 2 name",
    player2_symbol: "Player 2 symbol",
    game_id: "Game number",
    username: "Username",
    password: "Password",
};

// Changes an error answer of the API into text that we can show.
async function readError(response) {
    if (response.status >= 500) {
        // 500 or more: something is broken on the server side.
        return "The server has a problem. Is the database running?";
    }

    const data = await response.json();

    if (typeof data.detail === "string") {
        // Codes 400, 401, 404 and 409: detail is one text.
        return data.detail;
    }

    // Code 422: detail is a list, with one item for each wrong field.
    const messages = data.detail.map((item) => {
        const field = item.loc[item.loc.length - 1];          // the last item, for example "player1_name"
        const text = item.msg
            .replace("Value error, ", "")        // remove the words that Pydantic adds
            .replace("String should", "must");   // "String" is a word for programmers
        return `${FIELD_NAMES[field] || field}: ${text}.`;
    });
    return messages.join("\n");   // one error on each line
}

// ---------- Connect the events to the functions ----------

// "submit" happens when the user clicks Start Game, or presses Enter in a box.
setupForm.addEventListener("submit", startGame);

// The account buttons of each player.
for (const number of [1, 2]) {
    document.getElementById(`player${number}-sign-in`).addEventListener("click", () => openAccountForm(number));
    document.getElementById(`player${number}-sign-out`).addEventListener("click", () => signOut(number));
}
accountForm.addEventListener("submit", (event) => {
    event.preventDefault();
    signIn(false);
});
signUpButton.addEventListener("click", () => signIn(true));
cancelButton.addEventListener("click", closeAccountForm);

// For each cell: when it is clicked, play its number.
// cell.dataset.cell reads data-cell="5" from the HTML. It is text, so Number() makes it a number.
cells.forEach((cell) => {
    cell.addEventListener("click", () => playMove(Number(cell.dataset.cell)));
});

restartButton.addEventListener("click", restartGame);
newPlayersButton.addEventListener("click", showForm);

// The page is open now: if the address has a game number, load that game.
openPage();
