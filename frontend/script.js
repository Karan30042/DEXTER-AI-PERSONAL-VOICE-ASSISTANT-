// --- DEXTER SYSTEM WEBSOCKET CONNECTION MODULE ---
let socket;
const wsUrl = `ws://${window.location.host}/ws`;

function connectWebSocket() {
    socket = new WebSocket(wsUrl);

    socket.onopen = () => {
        console.log("[DEXTER OS] WebSocket synchronization complete.");
        addConsoleLog("WEBSOCKET CONNECTION ONLINE", "cyan");
    };

    socket.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            
            if (data.status === "METRICS_UPDATE") {
                updateSystemTelemetry(data);
                return;
            }
            
            handleSystemEvent(data);
        } catch (err) {
            console.error("[DEXTER OS] Signal decode error:", err);
        }
    };

    socket.onclose = () => {
        console.warn("[DEXTER OS] Link dropped. Attempting reconnect in 3s...");
        addConsoleLog("WEBSOCKET RECONNECTING", "yellow");
        setTimeout(connectWebSocket, 3000);
    };
}

// --- DYNAMIC TELEMETRY DISPLAY UPDATE ---
function updateSystemTelemetry(data) {
    const { cpu, ram, disk, battery, charging } = data;

    // CPU Metrics
    document.getElementById("cpu-value").textContent = `${Math.round(cpu)}%`;
    document.getElementById("cpu-bar").style.width = `${cpu}%`;
    document.getElementById("cpu-subtext").textContent = `${cpu > 40 ? 'High load processing' : 'Normal load execution'}`;

    // RAM Metrics
    document.getElementById("ram-value").textContent = `${Math.round(ram)}%`;
    document.getElementById("ram-bar").style.width = `${ram}%`;
    const usedRamGb = ((ram / 100) * 4.0).toFixed(1); 
    document.getElementById("ram-subtext").textContent = `Utilization: ${usedRamGb} GB / 4.0 GB`;

    // Storage Metrics
    document.getElementById("storage-value").textContent = `${Math.round(disk)}%`;
    document.getElementById("storage-bar").style.width = `${disk}%`;
    const usedStorage = Math.round((disk / 100) * 512);
    document.getElementById("storage-subtext").textContent = `Disk usage: ${usedStorage} GB / 512 GB`;

    // Battery Metrics
    const batteryText = charging ? `${Math.round(battery)}%` : `${Math.round(battery)}%`;
    document.getElementById("battery-value").textContent = batteryText;
    document.getElementById("battery-bar").style.width = `${battery}%`;
    document.getElementById("battery-subtext").textContent = charging ? "Status: Charging (Nominal)" : "Status: Discharging (Nominal)";
}

// --- CORE SYSTEM EVENT MANAGER ---
function handleSystemEvent(payload) {
    const { status, text, message } = payload;
    
    if (status === "HEARD" && text) {
        animateHologramCore("THINKING");
        appendDialogItem("user", text);
    } 
    else if (status === "PROCESSING") {
        animateHologramCore("THINKING");
    } 
    else if (status === "SPEAKING" && message) {
        animateHologramCore("SPEAKING");
        appendDialogItem("assistant", message);
    } 
    else if (status === "LISTEN_STANDBY") {
        animateHologramCore("IDLE");
    }
}

// --- HOLOGRAM ORB STATE & SOUND ANIMATIONS ---
const voiceOrb = document.getElementById("hologram-voice-orb");
const statusTextMsg = document.getElementById("status-text-msg");
const statusDot = document.getElementById("status-dot");
const assistantSpeakingBadge = document.getElementById("assistant-speaking-badge");

function animateHologramCore(state) {
    if (!voiceOrb) return;

    // Reset classes
    voiceOrb.classList.remove("state-idle", "state-listening", "state-thinking", "state-speaking");
    statusDot.classList.remove("pill-listening", "pill-thinking", "pill-speaking");

    if (state === "LISTENING" || state === "HEARD") {
        voiceOrb.classList.add("state-listening");
        statusTextMsg.textContent = "Listening...";
        statusDot.classList.add("pill-listening");
        if (assistantSpeakingBadge) assistantSpeakingBadge.style.display = "none";
        triggerBottomEqualizer(true, "cyan");
        pulsateInnerWaves(2.2);
    } 
    else if (state === "THINKING" || state === "PROCESSING") {
        voiceOrb.classList.add("state-thinking");
        statusTextMsg.textContent = "Processing...";
        statusDot.classList.add("pill-thinking");
        if (assistantSpeakingBadge) assistantSpeakingBadge.style.display = "none";
        triggerBottomEqualizer(true, "yellow");
        pulsateInnerWaves(0.5);
    } 
    else if (state === "SPEAKING") {
        voiceOrb.classList.add("state-speaking");
        statusTextMsg.textContent = "Speaking";
        statusDot.classList.add("pill-speaking");
        if (assistantSpeakingBadge) assistantSpeakingBadge.style.display = "block";
        triggerBottomEqualizer(true, "green");
        pulsateInnerWaves(3.5);
    } 
    else {
        voiceOrb.classList.add("state-idle");
        statusTextMsg.textContent = "Ready";
        if (assistantSpeakingBadge) assistantSpeakingBadge.style.display = "none";
        triggerBottomEqualizer(false, "dim");
        pulsateInnerWaves(1.0);
    }
}

// Control internal wave bars within the core circle face (Matches the 7 spans perfectly)
function pulsateInnerWaves(multiplier) {
    const waves = document.querySelectorAll(".audio-waves-icon span");
    const heights = [12, 22, 35, 42, 26, 16, 10]; // Synchronized with index.html heights
    
    waves.forEach((w, idx) => {
        if (!heights[idx]) return;
        if (multiplier > 1.0) {
            const randomVariance = Math.random() * 10 + 2;
            w.style.height = `${Math.min(heights[idx] * multiplier + randomVariance, 45)}px`;
        } else {
            w.style.height = `${heights[idx]}px`;
        }
    });
}

// --- CONVERSATION STREAM LAYOUT APPENDS ---
const chatContainer = document.getElementById("chat-conversation-log");

function appendDialogItem(role, message) {
    const timeString = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    let headingHTML = "";
    if (role === "assistant") {
        headingHTML = `<span class="actor-title"><i class="fa-solid fa-robot"></i> DEXTER</span>`;
    } else {
        headingHTML = `<span class="actor-title"><i class="fa-solid fa-user-check"></i> YOU</span>`;
    }

    const itemHTML = `
        <div class="item-header-meta">
            ${headingHTML} &bull; <span class="timestamp">${timeString}</span>
        </div>
        <div class="item-bubble-box">
            ${message}
            ${parseToolExecutionMarkup(message)}
        </div>
    `;

    const itemDiv = document.createElement("div");
    itemDiv.classList.add("convo-log-item", role);
    itemDiv.innerHTML = itemHTML;
    
    chatContainer.appendChild(itemDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Helper to append dynamic tool execution cards inside bubbles (for high-fidelity OS look)
function parseToolExecutionMarkup(msg) {
    const lower = msg.toLowerCase();
    if (lower.includes("battery percentage") || lower.includes("battery level")) {
        return `
            <div class="execution-card">
                <div class="exec-header"><i class="fa-solid fa-check"></i> Read Battery Status</div>
                <div class="exec-desc">Retrieved battery percentage and charging state safely from device.</div>
            </div>
        `;
    }
    if (lower.includes("cpu usage") || lower.includes("processor status")) {
        return `
            <div class="execution-card">
                <div class="exec-header"><i class="fa-solid fa-check"></i> Read CPU Usage</div>
                <div class="exec-desc">Checked current CPU core operations and processor performance index.</div>
            </div>
        `;
    }
    if (lower.includes("opening") || lower.includes("open downloads")) {
        return `
            <div class="execution-card">
                <div class="exec-header"><i class="fa-solid fa-circle-arrow-right"></i> Open Directory</div>
                <div class="exec-desc">Executed local task: Opening user directory.</div>
            </div>
        `;
    }
    return "";
}

// --- SYSTEM CLOCK COUNTER ---
function startSystemClock() {
    const amDays = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
    const amMonths = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
    
    function update() {
        const now = new Date();
        let h = now.getHours();
        let m = now.getMinutes();
        let s = now.getSeconds();
        
        h = h < 10 ? '0' + h : h;
        m = m < 10 ? '0' + m : m;
        s = s < 10 ? '0' + s : s;
        
        const timeStr = `${h}:${m}:${s}`;
        const dateStr = `${amDays[now.getDay()]} ${now.getDate()} ${amMonths[now.getMonth()]}`;
        
        document.getElementById("top-bar-time").textContent = timeStr;
        document.getElementById("top-bar-date").textContent = dateStr;
    }
    setInterval(update, 1000);
    update();
}

// Set initial boot timestamp
const bootTime = new Date();
let bh = bootTime.getHours();
let bm = bootTime.getMinutes();
bh = bh < 10 ? '0' + bh : bh;
bm = bm < 10 ? '0' + bm : bm;
document.getElementById("init-time").textContent = `${bh}:${bm}`;

// --- BOTTOM SCREEN EQUALIZER BARS GRAPHIC ---
const bottomEqRow = document.getElementById("equalizer-bars-row");
const totalEqBars = 65;
const eqBarElements = [];

function drawBottomEqualizer() {
    bottomEqRow.innerHTML = "";
    for (let i = 0; i < totalEqBars; i++) {
        const bar = document.createElement("div");
        bar.classList.add("eq-bar");
        bottomEqRow.appendChild(bar);
        eqBarElements.push(bar);
    }
}
drawBottomEqualizer();

let eqInterval;
function triggerBottomEqualizer(active, colorTheme) {
    clearInterval(eqInterval);
    
    let colorHex = "rgba(0, 188, 212, 0.05)";
    if (colorTheme === "cyan") colorHex = "rgba(0, 188, 212, 0.4)";
    if (colorTheme === "yellow") colorHex = "rgba(255, 179, 0, 0.35)";
    if (colorTheme === "green") colorHex = "rgba(0, 230, 118, 0.4)";

    if (!active) {
        eqBarElements.forEach(bar => {
            bar.style.height = "4px";
            bar.style.backgroundColor = "rgba(0, 188, 212, 0.05)";
        });
        return;
    }

    eqInterval = setInterval(() => {
        eqBarElements.forEach(bar => {
            const h = Math.floor(Math.random() * 21) + 4;
            bar.style.height = `${h}px`;
            bar.style.backgroundColor = colorHex;
        });
    }, 100);
}

// --- PANEL COMMANDS SHORTCUTS ---
function sendShortcut(actionName) {
    addConsoleLog(`Launching: ${actionName}`, "cyan");
    if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ "command": `open ${actionName.toLowerCase()}` }));
    }
}

// --- MINI CONSOLE UTILITY LOG ---
function addConsoleLog(actionText, color) {
    console.log(`[DEXTER SYSTEM LOG] ${actionText}`);
}

// Boot up sequence
startSystemClock();
connectWebSocket();