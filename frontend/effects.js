// The "fun" parts of the page: sounds and confetti.
// Nothing here knows about the game. app.js only says "play this sound" or "start the confetti".

// ---------- Sounds ----------

// We have no sound files. The browser makes the sounds itself, with the "Web Audio API".
// Each sound is a list of notes: [when it starts, how high it is, how long it is].
// Times are in seconds. The height of a note is in Hz: a bigger number is a higher sound.
const SOUNDS = {
    click: { shape: "triangle", volume: 0.15, notes: [[0, 520, 0.08]] },
    win: { shape: "triangle", volume: 0.2, notes: [[0, 523, 0.15], [0.13, 659, 0.15], [0.26, 784, 0.15], [0.39, 1047, 0.5]] },
    draw: { shape: "sine", volume: 0.2, notes: [[0, 587, 0.35], [0.22, 440, 0.55]] },
};

let audio = null;   // the sound machine of the browser. We make it at the first sound.

// localStorage keeps the choice after you close the browser.
let isMuted = localStorage.getItem("muted") === "yes";

function setMuted(muted) {
    isMuted = muted;
    localStorage.setItem("muted", muted ? "yes" : "no");
}

// name is "click", "win" or "draw".
function playSound(name) {
    if (isMuted) {
        return;
    }
    try {
        audio = audio || new AudioContext();
        audio.resume();              // the browser can pause the sound machine

        const sound = SOUNDS[name];
        for (const [start, height, length] of sound.notes) {
            const startTime = audio.currentTime + start;
            const note = audio.createOscillator();   // makes the tone
            const volume = audio.createGain();       // makes it loud or quiet

            note.type = sound.shape;
            note.frequency.value = height;
            // Start at the normal volume, then go down to almost nothing. It sounds like a bell.
            volume.gain.setValueAtTime(sound.volume, startTime);
            volume.gain.exponentialRampToValueAtTime(0.001, startTime + length);

            note.connect(volume).connect(audio.destination);   // tone -> volume -> speakers
            note.start(startTime);
            note.stop(startTime + length);
        }
    } catch (error) {
        console.log("No sound:", error);   // the game must work without sound too
    }
}

// ---------- Confetti ----------

const CONFETTI_COLORS = ["#2563EB", "#EA580C", "#F59E0B", "#10B981", "#EC4899", "#8B5CF6"];
const confettiCanvas = document.getElementById("confetti");   // <canvas>: a place to draw
let confettiFrame = null;   // the number of the next picture, or null if there is no confetti

function startConfetti() {
    stopConfetti();

    // Some people choose "less movement" on their computer. Then we show no confetti.
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
        return;
    }

    const width = window.innerWidth;
    const height = window.innerHeight;
    confettiCanvas.width = width;
    confettiCanvas.height = height;
    const pen = confettiCanvas.getContext("2d");

    // Make 180 pieces. Half start at the left side, and half at the right side.
    const pieces = [];
    for (let i = 0; i < 180; i++) {
        const fromLeft = i % 2 === 0;
        const speed = 0.5 + Math.random();
        pieces.push({
            x: fromLeft ? 0 : width,
            y: height * 0.65,
            speedX: (fromLeft ? 1 : -1) * speed * width * 0.55,   // pixels in one second
            speedY: -(0.5 + Math.random()) * height * 0.85,       // minus means: up
            size: 6 + Math.random() * 7,
            angle: Math.random() * 6,
            spin: (Math.random() - 0.5) * 12,
            color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
        });
    }

    let lastTime = performance.now();

    // Draws one picture. The browser calls it about 60 times in one second.
    function draw(now) {
        const seconds = Math.min(Math.max(now - lastTime, 0) / 1000, 0.05);
        lastTime = now;
        pen.clearRect(0, 0, width, height);

        let isAnyVisible = false;
        for (const piece of pieces) {
            piece.speedY += height * 1.1 * seconds;       // pull it down
            piece.speedX *= 1 - 0.9 * seconds;            // the air makes it slower
            piece.x += piece.speedX * seconds;
            piece.y += piece.speedY * seconds;
            piece.angle += piece.spin * seconds;
            isAnyVisible = isAnyVisible || piece.y < height + 20;

            pen.save();
            pen.translate(piece.x, piece.y);
            pen.rotate(piece.angle);
            pen.fillStyle = piece.color;
            pen.fillRect(-piece.size / 2, -piece.size / 4, piece.size, piece.size / 2);
            pen.restore();
        }

        // Stop when all the pieces are under the screen.
        confettiFrame = isAnyVisible ? requestAnimationFrame(draw) : null;
    }
    confettiFrame = requestAnimationFrame(draw);
}

function stopConfetti() {
    cancelAnimationFrame(confettiFrame);
    confettiFrame = null;
    confettiCanvas.getContext("2d").clearRect(0, 0, confettiCanvas.width, confettiCanvas.height);
}
