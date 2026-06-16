// ============================================================
//  FLAPPY — Mouse + Swipe Version (No Camera)
// ============================================================

// -------- CONSTANTS --------
const W = 800;
const H = 600;
const BALL_RADIUS = 20;
const GRAVITY = 0.6;
const JUMP_STRENGTH = -11;
const OBSTACLE_WIDTH = 70;
const OBSTACLE_GAP = 250;
const GAME_SPEED_INIT = 5;

// -------- DOM REFS --------
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

const nameScreen = document.getElementById('nameScreen');
const nameInput = document.getElementById('nameInput');
const nameHint = document.getElementById('nameHint');

const countdownScreen = document.getElementById('countdownScreen');
const countdownNum = document.getElementById('countdownNumber');

const gameoverScreen = document.getElementById('gameoverScreen');
const finalScore = document.getElementById('finalScore');
const finalHighScore = document.getElementById('finalHighScore');

const scoreDisplay = document.getElementById('scoreDisplay');
const playerNameDisplay = document.getElementById('playerNameDisplay');
const modeIndicator = document.getElementById('modeIndicator');
const startHint = document.getElementById('startHint');

// -------- AUDIO --------
let bgMusic = null;

function playSound(filename, loop = false) {
    try {
        if (bgMusic && !loop) {
            bgMusic.pause();
            bgMusic.currentTime = 0;
            bgMusic = null;
        }
        const audio = new Audio(filename);
        audio.loop = loop;
        audio.volume = loop ? 0.2 : 0.4;
        audio.play().catch(() => {});
        if (loop) bgMusic = audio;
        return audio;
    } catch (e) {
        return null;
    }
}

function stopMusic() {
    if (bgMusic) {
        bgMusic.pause();
        bgMusic.currentTime = 0;
        bgMusic = null;
    }
}

// -------- GAME STATE --------
let playerName = '';
let score = 0;
let highScore = parseInt(localStorage.getItem('flappyHighScore')) || 0;
let gameRunning = false;
let gameOver = false;
let gameStarted = false;
let isMobile = false;

let ballX = 150;
let ballY = H / 2;
let ballSpeed = 0;

let obstacles = [];
let gameSpeed = GAME_SPEED_INIT;
let spawnInterval = 1600;
let lastSpawnTime = 0;

let animationId = null;

// -------- OBSTACLE TYPES --------
const OBSTACLE_TYPES = {
    normal: { gap: 250, width: 70, speedMult: 1.0 },
    narrow: { gap: 200, width: 65, speedMult: 1.2 },
    wide: { gap: 280, width: 90, speedMult: 0.9 },
    moving: { gap: 230, width: 70, speedMult: 1.1 },
    double: { gap: 220, width: 75, speedMult: 1.3 },
    zigzag: { gap: 240, width: 70, speedMult: 1.15 },
    gapChange: { gap: 260, width: 80, speedMult: 1.05 }
};

const OBSTACLE_COLORS = [
    '#505050', '#646464', '#787878', '#5a5a5a', '#6e6e6e'
];

function getObstacleWeights(score) {
    if (score < 3) {
        return { normal: 6, narrow: 2, wide: 4, moving: 3, double: 1, zigzag: 2, gapChange: 2 };
    } else if (score < 8) {
        return { normal: 4, narrow: 4, wide: 3, moving: 5, double: 2, zigzag: 3, gapChange: 3 };
    } else if (score < 15) {
        return { normal: 2, narrow: 5, wide: 2, moving: 6, double: 3, zigzag: 4, gapChange: 4 };
    } else if (score < 25) {
        return { normal: 1, narrow: 5, wide: 1, moving: 7, double: 4, zigzag: 5, gapChange: 5 };
    } else {
        return { normal: 0, narrow: 4, wide: 0, moving: 8, double: 4, zigzag: 6, gapChange: 6 };
    }
}

function createObstacle(type, config) {
    const gapReduction = Math.min(60, score * 0.8);
    const widthIncrease = Math.min(10, Math.floor(score / 3));
    
    const currentGap = Math.max(180, config.gap - gapReduction);
    const currentWidth = config.width + widthIncrease;
    const currentSpeedMult = config.speedMult;
    
    const gapY = 200 + Math.random() * (H - 400);
    
    const obs = {
        x: W + currentWidth,
        topHeight: gapY - currentGap / 2,
        bottomY: gapY + currentGap / 2,
        passed: false,
        width: currentWidth,
        gap: currentGap,
        type: type,
        color: OBSTACLE_COLORS[Math.floor(Math.random() * OBSTACLE_COLORS.length)],
        speedMult: currentSpeedMult,
        moveDirection: (type === 'moving' || type === 'zigzag') ? (Math.random() > 0.5 ? 1 : -1) : 0,
        moveSpeed: (type === 'moving' || type === 'zigzag') ? 1.5 + Math.random() * 0.7 : 0,
        moveRange: (type === 'moving' || type === 'zigzag') ? 50 + Math.random() * 40 : 0,
        originalY: (type === 'moving' || type === 'zigzag') ? gapY : 0,
        gapChangeSpeed: type === 'gapChange' ? 0.5 + Math.random() * 0.5 : 0,
        currentGap: type === 'gapChange' ? currentGap : 0,
        minGap: type === 'gapChange' ? Math.max(160, currentGap - 40) : 0,
        maxGap: type === 'gapChange' ? Math.min(300, currentGap + 40) : 0,
        gapDirection: type === 'gapChange' ? 1 : 0,
        zigzagCounter: type === 'zigzag' ? 0 : 0,
        hasSecond: type === 'double',
        secondX: type === 'double' ? W + currentWidth + 220 : 0,
        secondGapY: type === 'double' ? 200 + Math.random() * (H - 400) : 0
    };
    
    return obs;
}

function canPlaceObstacle() {
    if (obstacles.length === 0) return true;
    const last = obstacles[obstacles.length - 1];
    return (W - last.x) > 180;
}

function addObstacle() {
    if (!canPlaceObstacle()) return;
    
    const weights = getObstacleWeights(score);
    const types = Object.keys(weights);
    const weightValues = types.map(t => weights[t]);
    const totalWeight = weightValues.reduce((a, b) => a + b, 0);
    
    let random = Math.random() * totalWeight;
    let selectedType = types[0];
    for (let i = 0; i < types.length; i++) {
        random -= weightValues[i];
        if (random <= 0) {
            selectedType = types[i];
            break;
        }
    }
    
    const config = OBSTACLE_TYPES[selectedType];
    const obs = createObstacle(selectedType, config);
    obstacles.push(obs);
}

// -------- RESET --------
function resetGame() {
    ballY = H / 2;
    ballSpeed = 0;
    obstacles = [];
    score = 0;
    gameOver = false;
    gameRunning = true;
    gameStarted = false;
    gameSpeed = GAME_SPEED_INIT;
    lastSpawnTime = performance.now();
    startHint.classList.add('visible');
    updateUI();
}

// -------- DRAWING --------
function drawBackground() {
    const grad = ctx.createLinearGradient(0, 0, 0, H);
    grad.addColorStop(0, '#1a1a2e');
    grad.addColorStop(0.4, '#16213e');
    grad.addColorStop(0.7, '#1a1a2e');
    grad.addColorStop(1, '#0f0f1a');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);
    
    ctx.strokeStyle = 'rgba(255,255,255,0.02)';
    ctx.lineWidth = 1;
    for (let y = 0; y < H; y += 50) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(W, y);
        ctx.stroke();
    }
}

function drawBall() {
    ctx.shadowColor = 'rgba(0,0,0,0.3)';
    ctx.shadowBlur = 20;
    
    const grad = ctx.createRadialGradient(
        ballX - 6, ballY - 8, 0,
        ballX, ballY, BALL_RADIUS
    );
    grad.addColorStop(0, '#eeeeee');
    grad.addColorStop(0.5, '#cccccc');
    grad.addColorStop(1, '#888888');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(ballX, ballY, BALL_RADIUS, 0, 2 * Math.PI);
    ctx.fill();
    
    ctx.shadowBlur = 0;
    ctx.fillStyle = 'rgba(255,255,255,0.4)';
    ctx.beginPath();
    ctx.arc(ballX - 6, ballY - 8, 6, 0, 2 * Math.PI);
    ctx.fill();
    
    ctx.fillStyle = '#222';
    ctx.beginPath();
    ctx.arc(ballX + 4, ballY - 2, 4, 0, 2 * Math.PI);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(ballX + 6, ballY - 4, 1.5, 0, 2 * Math.PI);
    ctx.fill();
    
    ctx.shadowBlur = 0;
}

function drawObstacles() {
    for (const obs of obstacles) {
        ctx.shadowColor = 'rgba(0,0,0,0.4)';
        ctx.shadowBlur = 15;
        
        ctx.fillStyle = obs.color;
        ctx.fillRect(obs.x, 0, obs.width, obs.topHeight);
        ctx.fillRect(obs.x, obs.bottomY, obs.width, H - obs.bottomY);
        
        if (obs.hasSecond) {
            ctx.fillRect(obs.secondX, 0, obs.width, obs.secondGapY - obs.gap / 2);
            ctx.fillRect(obs.secondX, obs.secondGapY + obs.gap / 2, obs.width, H);
        }
        
        ctx.shadowBlur = 0;
    }
}

function drawGame() {
    drawBackground();
    drawObstacles();
    drawBall();
}

// -------- UPDATE --------
function updateGame(timestamp) {
    if (!gameRunning || gameOver || !gameStarted) return;
    
    const spawnFreq = Math.max(1000, spawnInterval - Math.min(400, score * 20));
    if (timestamp - lastSpawnTime > spawnFreq) {
        addObstacle();
        lastSpawnTime = timestamp;
    }
    
    // Ball physics
    ballSpeed += GRAVITY;
    ballY += ballSpeed;
    
    // Update obstacles
    const toRemove = [];
    for (let i = 0; i < obstacles.length; i++) {
        const obs = obstacles[i];
        const speed = gameSpeed * obs.speedMult;
        obs.x -= speed;
        
        if (obs.type === 'moving' || obs.type === 'zigzag') {
            obs.topHeight += obs.moveDirection * obs.moveSpeed;
            obs.bottomY += obs.moveDirection * obs.moveSpeed;
            
            const range = obs.moveRange;
            const center = obs.originalY;
            if (Math.abs(obs.topHeight - (center - obs.gap / 2)) > range) {
                obs.moveDirection *= -1;
            }
        }
        
        if (obs.type === 'zigzag') {
            obs.zigzagCounter++;
            if (obs.zigzagCounter % 30 === 0) {
                obs.moveDirection *= -1;
            }
        }
        
        if (obs.type === 'gapChange') {
            obs.currentGap += obs.gapDirection * obs.gapChangeSpeed;
            if (obs.currentGap >= obs.maxGap || obs.currentGap <= obs.minGap) {
                obs.gapDirection *= -1;
            }
            const center = (obs.topHeight + obs.bottomY) / 2;
            obs.topHeight = center - obs.currentGap / 2;
            obs.bottomY = center + obs.currentGap / 2;
            obs.gap = obs.currentGap;
        }
        
        if (obs.hasSecond) {
            obs.secondX -= speed;
        }
        
        if (!obs.passed && obs.x + obs.width < ballX) {
            obs.passed = true;
            score++;
            gameSpeed += 0.02;
            updateUI();
        }
        
        // Collision
        const bx = ballX;
        const by = ballY;
        const r = BALL_RADIUS - 4;
        
        if (bx + r > obs.x + 4 && bx - r < obs.x + obs.width - 4) {
            if (by - r < obs.topHeight || by + r > obs.bottomY) {
                gameOver = true;
                gameRunning = false;
                stopMusic();
                playSound('gameover.mp3');
                showGameOver();
                return;
            }
        }
        
        if (obs.hasSecond) {
            if (bx + r > obs.secondX + 4 && bx - r < obs.secondX + obs.width - 4) {
                const gapCenter = obs.secondGapY;
                if (by - r < gapCenter - obs.gap / 2 || by + r > gapCenter + obs.gap / 2) {
                    gameOver = true;
                    gameRunning = false;
                    stopMusic();
                    playSound('gameover.mp3');
                    showGameOver();
                    return;
                }
            }
        }
        
        if (obs.x < -obs.width * 2) {
            toRemove.push(i);
        }
    }
    
    for (const i of toRemove.sort((a, b) => b - a)) {
        obstacles.splice(i, 1);
    }
    
    if (ballY < BALL_RADIUS || ballY > H - BALL_RADIUS) {
        gameOver = true;
        gameRunning = false;
        stopMusic();
        playSound('gameover.mp3');
        showGameOver();
        return;
    }
    
    updateUI();
}

// -------- JUMP --------
function jump() {
    if (!gameRunning || gameOver) return;
    if (!gameStarted) {
        // First jump = start game!
        gameStarted = true;
        startHint.classList.remove('visible');
        playSound('mangea.mp3', true);
    }
    ballSpeed = JUMP_STRENGTH;
}

// -------- UI UPDATE --------
function updateUI() {
    scoreDisplay.textContent = `⭐ ${score}`;
    playerNameDisplay.textContent = playerName || 'Player';
}

// -------- COUNTDOWN --------
function startCountdown() {
    showOverlay('countdownScreen');
    let count = 3;
    countdownNum.textContent = count;
    countdownNum.style.animation = 'none';
    void countdownNum.offsetHeight;
    countdownNum.style.animation = 'countPop 0.5s ease';
    
    const interval = setInterval(() => {
        count--;
        if (count <= 0) {
            clearInterval(interval);
            hideAllOverlays();
            resetGame();
            // Show start hint
            startHint.classList.add('visible');
            if (animationId) {
                cancelAnimationFrame(animationId);
            }
            gameLoop(performance.now());
            return;
        }
        countdownNum.textContent = count;
        countdownNum.style.animation = 'none';
        void countdownNum.offsetHeight;
        countdownNum.style.animation = 'countPop 0.5s ease';
    }, 1000);
}

// -------- GAME LOOP --------
function gameLoop(timestamp) {
    if (!gameRunning && !gameOver) {
        animationId = requestAnimationFrame(gameLoop);
        return;
    }
    
    if (gameRunning && !gameOver) {
        updateGame(timestamp);
    }
    
    drawGame();
    updateUI();
    animationId = requestAnimationFrame(gameLoop);
}

// -------- GAME OVER --------
function showGameOver() {
    finalScore.textContent = `Score: ${score}`;
    
    if (score > highScore) {
        highScore = score;
        localStorage.setItem('flappyHighScore', highScore);
    }
    finalHighScore.textContent = `Best: ${highScore}`;
    gameoverScreen.classList.add('active');
    if (animationId) {
        cancelAnimationFrame(animationId);
        animationId = null;
    }
}

// -------- OVERLAY --------
function showOverlay(id) {
    document.querySelectorAll('.overlay').forEach(el => el.classList.remove('active'));
    if (id) document.getElementById(id).classList.add('active');
}

function hideAllOverlays() {
    document.querySelectorAll('.overlay').forEach(el => el.classList.remove('active'));
}

// -------- NAME INPUT --------
nameInput.addEventListener('input', () => {
    nameHint.textContent = nameInput.value.trim() ? 'Tekan ENTER buat mulai' : 'Ketik nama...';
    nameHint.classList.toggle('active', !!nameInput.value.trim());
});

nameInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && nameInput.value.trim()) {
        playerName = nameInput.value.trim();
        nameScreen.classList.remove('active');
        isMobile = 'ontouchstart' in window || navigator.maxTouchPoints > 0;
        modeIndicator.textContent = isMobile ? '👆 SWIPE' : '🖱️ MOUSE';
        startCountdown();
    }
});

// -------- KEYBOARD --------
document.addEventListener('keydown', (e) => {
    if (e.key === ' ' || e.key === 'ArrowUp') {
        e.preventDefault();
        jump();
    }
    if (e.key === 'r' && gameOver) {
        gameoverScreen.classList.remove('active');
        startCountdown();
    }
    if (e.key === 'q' && gameOver) {
        gameoverScreen.classList.remove('active');
        showOverlay('nameScreen');
        nameInput.value = '';
        nameInput.focus();
        stopMusic();
        if (animationId) {
            cancelAnimationFrame(animationId);
            animationId = null;
        }
    }
});

// -------- MOUSE CLICK --------
canvas.addEventListener('click', (e) => {
    jump();
});

canvas.addEventListener('touchstart', (e) => {
    e.preventDefault();
    jump();
});

// -------- SWIPE AREA --------
const swipeArea = document.getElementById('swipeArea');
let swipeStartY = 0;

swipeArea.addEventListener('touchstart', (e) => {
    e.preventDefault();
    swipeStartY = e.touches[0].clientY;
    jump(); // Tap langsung jump juga
});

swipeArea.addEventListener('touchmove', (e) => {
    e.preventDefault();
    const deltaY = e.touches[0].clientY - swipeStartY;
    if (deltaY < -30) {
        jump();
        swipeStartY = e.touches[0].clientY;
    }
});

// -------- BUTTONS --------
document.querySelector('.restart-btn').addEventListener('click', () => {
    gameoverScreen.classList.remove('active');
    startCountdown();
});

document.querySelector('.quit-btn').addEventListener('click', () => {
    gameoverScreen.classList.remove('active');
    showOverlay('nameScreen');
    nameInput.value = '';
    nameInput.focus();
    stopMusic();
    if (animationId) {
        cancelAnimationFrame(animationId);
        animationId = null;
    }
});

// -------- INIT --------
window.addEventListener('load', () => {
    showOverlay('nameScreen');
    nameInput.focus();
    drawGame();
    updateUI();
    // Preload audio
    playSound('mangea.mp3', true);
    setTimeout(stopMusic, 100);
});

console.log('🦅 FLAPPY READY!');