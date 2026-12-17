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
const backButton = document.getElementById("back-button");
const soundButton = document.getElementById("sound-button");
const winLines = document.getElementById("win-lines");

const winBanner = document.getElementById("win-banner");
const winText = document.getElementById("win-text");
const nextRoundButton = document.getElementById("next-round-button");
const viewBoardButton = document.getElementById("view-board-button");
const bannerNewPlayersButton = document.getElementById("banner-new-players-button");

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

// The timer that opens the winner message a moment after the win.
let bannerTimer = null;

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
    playSound("click");

    // Send only the cell number. The server knows whose turn it is.
    const game = await sendRequest(`/games/${currentGame.id}/moves`, { cell: cellNumber }, gameError);

    // "game || currentGame" means: the new game, or the old one if there was an error.
    // showGame also turns the buttons on again.
    if (game && game.status === "won") {
        addWin(game);                // before showGame, so it shows the new number of wins
    }
    showGame(game || currentGame);

    // This is only here, and not in showGame. So an old game that you open has no confetti.
    if (game && game.status === "won") {
        celebrate(game);
    } else if (game && game.status === "draw") {
        playSound("draw");
    }
}

// ---------- Restart: a new game with the same players ----------

async function restartGame() {
    closeBanner();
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

// ---------- Go back to the form ----------
// Players who are signed in stay signed in.

// The New Players button: an empty form.
function startWithNewPlayers() {
    setupForm.reset();               // empty names, and the symbols X and O again
    showForm();
}

// Shows the form. The Back button uses only this, so the typed names are still there.
function showForm() {
    closeBanner();
    currentGame = null;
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

// For example "Game 3: Ali (X) vs Sara (O)". The list of past games uses it.
function gameText(game) {
    return `Game ${game.id}: ${playerText(game, 1)} vs ${playerText(game, 2)}`;
}

// ---------- Draw X and O ----------

// SVG is a way to draw with shapes, so X and O are sharp at every size.
// This helper makes one SVG element, for example <circle cx="50" cy="50" r="27">.
function makeSvg(tag, attributes) {
    const element = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
    }
    return element;
}

// Makes the picture of one symbol. The color comes from style.css.
function makeMark(symbol) {
    const svg = makeSvg("svg", { viewBox: "0 0 100 100", class: "mark", "aria-hidden": "true" });
    if (symbol === "X") {
        svg.append(makeSvg("path", { d: "M26 26 L74 74 M74 26 L26 74" }));   // two lines
    } else if (symbol === "O") {
        svg.append(makeSvg("circle", { cx: 50, cy: 50, r: 27 }));
    } else {
        // Players can choose other letters too, for example A. Then we draw the letter.
        const letter = makeSvg("text", { x: 50, y: 53 });
        letter.textContent = symbol;
        svg.append(letter);
    }
    return svg;
}

// Draws one cell. index goes from 0 to 8.
function showCell(game, cell, index) {
    const value = game.board[index];
    const isEmpty = value >= "1" && value <= "9";   // a number means: empty cell
    const isPlaying = game.status === "playing";

    // A cell can be clicked only if it is empty AND the game is not finished.
    cell.disabled = !isEmpty || !isPlaying;
    cell.setAttribute("aria-label", `Cell ${index + 1}: ${isEmpty ? "empty" : value}`);

    // If this cell already shows the same X or O, do not draw it again.
    // If we did, every old X and O would do its "pop" animation after each move.
    const mark = isEmpty ? "" : `${game.id} ${value}`;
    if (mark !== "" && cell.dataset.mark === mark) {
        return;
    }
    cell.dataset.mark = mark;

    // In an empty cell we draw a "ghost": the symbol of the player whose turn it is.
    // It is invisible until the mouse is over the cell.
    const symbol = isEmpty ? game[`player${game.current_player}_symbol`] : value;

    // The color: add the class if the second value is true, remove it if false.
    cell.classList.toggle("player1", symbol === game.player1_symbol);
    cell.classList.toggle("player2", symbol === game.player2_symbol);
    cell.classList.toggle("ghost", isEmpty);
    cell.replaceChildren(makeMark(symbol));   // remove the old drawing, and add the new one
}

// ---------- The winning line ----------

// The 8 ways to have 3 cells in a line. The numbers are the places in the board text: 0 to 8.
// The server decides who wins. The page uses this list only to know WHERE to draw the line.
const LINES = [
    [0, 1, 2], [3, 4, 5], [6, 7, 8],     // rows
    [0, 3, 6], [1, 4, 7], [2, 5, 8],     // columns
    [0, 4, 8], [2, 4, 6],                // from corner to corner
];

function showWinLines(game) {
    winLines.replaceChildren();          // remove the old line
    cells.forEach((cell) => cell.classList.remove("winner"));
    if (game.status !== "won") {
        return;
    }

    const symbol = game[`player${game.current_player}_symbol`];
    for (const line of LINES) {
        if (!line.every((index) => game.board[index] === symbol)) {
            continue;                    // not this line: try the next one
        }
        // One move can finish two lines. Then we draw both.
        line.forEach((index) => cells[index].classList.add("winner"));

        // The middle of the first and the last cell. The drawing is 300 wide and 300 high.
        const middles = [48, 150, 252];
        const x1 = middles[line[0] % 3];
        const y1 = middles[Math.floor(line[0] / 3)];
        const x2 = middles[line[2] % 3];
        const y2 = middles[Math.floor(line[2] / 3)];

        // Make the line a little longer on both sides.
        const extraX = Math.sign(x2 - x1) * 30;
        const extraY = Math.sign(y2 - y1) * 30;

        // pathLength: count the line as 1 long. style.css uses it for the animation.
        winLines.append(makeSvg("line", {
            x1: x1 - extraX, y1: y1 - extraY, x2: x2 + extraX, y2: y2 + extraY, pathLength: 1,
        }));
    }
}

// ---------- The wins of these two players ----------

// sessionStorage is like localStorage, but the browser empties it when you close the tab.
// So these are the wins since you opened the page. All the wins are in Best Players.
function loadScore(game) {
    // Who plays: the account number, or the name of a guest.
    const players = JSON.stringify([
        game.player1_id ?? game.player1_name,     // "??" means: if the first is null, use the second
        game.player2_id ?? game.player2_name,
    ]);
    const saved = JSON.parse(sessionStorage.getItem("score"));
    if (saved && saved.players === players) {
        return saved;
    }
    return { players: players, wins: { 1: 0, 2: 0 } };   // other players: start from 0
}

function addWin(game) {
    const score = loadScore(game);
    score.wins[game.current_player] += 1;
    sessionStorage.setItem("score", JSON.stringify(score));
}

// Shows the two player cards: symbol, name, wins, and whose turn it is.
function showPlayers(game) {
    const score = loadScore(game);
    for (const number of [1, 2]) {
        const isCurrent = game.current_player === number;
        const card = document.getElementById(`player${number}-card`);
        const name = document.getElementById(`player${number}-card-name`);

        card.classList.toggle("active", isCurrent && game.status === "playing");
        card.classList.toggle("winner", isCurrent && game.status === "won");
        name.textContent = game[`player${number}_name`];
        name.title = name.textContent;   // a long name is cut, so show all of it under the mouse
        document.getElementById(`player${number}-mark`).replaceChildren(makeMark(game[`player${number}_symbol`]));
        document.getElementById(`player${number}-wins`).textContent = score.wins[number];
    }
}

// ---------- Celebrate a win ----------

function celebrate(game) {
    playSound("win");
    startConfetti();
    winText.textContent = `${playerText(game, game.current_player)} Wins!`;

    // Wait 1.2 seconds, so the players see the winning line first.
    bannerTimer = setTimeout(() => {
        winBanner.hidden = false;
        gameArea.inert = true;       // "inert": nothing behind the message can be clicked
        nextRoundButton.focus();
    }, 1200);
}

// Closes the winner message. It also stops a message that is not open yet.
function closeBanner() {
    clearTimeout(bannerTimer);
    winBanner.hidden = true;
    gameArea.inert = false;
    stopConfetti();
}

function viewBoard() {
    closeBanner();
    restartButton.focus();
}

// ---------- Sound button ----------

function showSoundButton() {
    soundButton.textContent = isMuted ? "\u{1F507}" : "\u{1F50A}";   // the two speaker pictures
    soundButton.title = isMuted ? "Turn sound on" : "Turn sound off";
    soundButton.setAttribute("aria-label", soundButton.title);
}

function changeSound() {
    setMuted(!isMuted);
    showSoundButton();
    playSound("click");              // you hear it only if the sound is on now
}

// ---------- Show a game ----------

// "game" is the answer of the API, for example:
// {id: 1, player1_name: "Ali", ..., board: "123456789", current_player: 1, status: "playing"}
function showGame(game) {
    currentGame = game;              // remember it, because playMove needs the game's id
    saveGameInAddress(game.id);

    gameTitle.textContent = `Game ${game.id}`;
    showPlayers(game);
    cells.forEach((cell, index) => showCell(game, cell, index));
    showWinLines(game);

    restartButton.disabled = false;
    newPlayersButton.disabled = false;
    backButton.disabled = false;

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

// Turns off the cells and the buttons while we wait for the API.
// So a fast second click does nothing.
function turnOffGameButtons() {
    cells.forEach((cell) => { cell.disabled = true; });
    restartButton.disabled = true;
    newPlayersButton.disabled = true;
    backButton.disabled = true;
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
newPlayersButton.addEventListener("click", startWithNewPlayers);
backButton.addEventListener("click", showForm);
soundButton.addEventListener("click", changeSound);
showSoundButton();

// The buttons in the winner message. The Escape key also closes it.
nextRoundButton.addEventListener("click", restartGame);
viewBoardButton.addEventListener("click", viewBoard);
bannerNewPlayersButton.addEventListener("click", startWithNewPlayers);
winBanner.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
        viewBoard();
    }
});

// The page is open now: if the address has a game number, load that game.
openPage();
