// 1. Matrix Rain Background
const bgCanvas = document.getElementById('matrix-rain');
const bgCtx = bgCanvas.getContext('2d');
bgCanvas.width = window.innerWidth; bgCanvas.height = window.innerHeight;
const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@#$%^&*()_+'.split('');
const drops = Array(Math.floor(bgCanvas.width / 14)).fill(1);
setInterval(() => {
    bgCtx.fillStyle = 'rgba(0, 0, 0, 0.05)';
    bgCtx.fillRect(0, 0, bgCanvas.width, bgCanvas.height);
    bgCtx.fillStyle = '#0F0';
    bgCtx.font = '14px monospace';
    drops.forEach((y, i) => {
        bgCtx.fillText(chars[Math.floor(Math.random() * chars.length)], i * 14, y * 14);
        if(y * 14 > bgCanvas.height && Math.random() > 0.975) drops[i] = 0;
        drops[i]++;
    });
}, 33);

// 2. Dynamic IoT Circuit Simulator
const simCanvas = document.getElementById('simulation-canvas');
const simCtx = simCanvas.getContext('2d');
const resizeSim = () => { simCanvas.width = simCanvas.parentElement.clientWidth; simCanvas.height = simCanvas.parentElement.clientHeight; };
window.addEventListener('resize', resizeSim);
setTimeout(resizeSim, 100);

let isSimulating = false;
let dataPackets = [];

// Device-specific topologies
const deviceTopologies = {
    sensor: {
        core: "Sensor MCU",
        peripherals: [
            { label: "Temp Probe", sub: "ADC Ch.0", pos: "tl" },
            { label: "Humidity", sub: "I2C 0x44", pos: "bl" },
            { label: "BLE Radio", sub: "UART TX", pos: "r" }
        ]
    },
    wearable: {
        core: "ARM Cortex-M0",
        peripherals: [
            { label: "Heart Rate", sub: "PPG Sensor", pos: "tl" },
            { label: "Accel/Gyro", sub: "SPI IMU", pos: "bl" },
            { label: "BLE 5.0", sub: "HCI Stack", pos: "r" }
        ]
    },
    camera: {
        core: "Edge AI SoC",
        peripherals: [
            { label: "Camera Module", sub: "MIPI CSI-2", pos: "tl" },
            { label: "IR Sensor", sub: "GPIO IRQ", pos: "bl" },
            { label: "WiFi 6", sub: "TCP/TLS", pos: "r" },
            { label: "NPU Core", sub: "INT8 Quant", pos: "tr" }
        ]
    },
    mcu: {
        core: "Industrial PLC",
        peripherals: [
            { label: "Analog In", sub: "4-20mA Loop", pos: "tl" },
            { label: "Motor Driver", sub: "PWM Ch.1-4", pos: "bl" },
            { label: "Modbus RTU", sub: "RS-485", pos: "r" },
            { label: "Relay Bank", sub: "Digital OUT", pos: "tr" }
        ]
    },
    gateway: {
        core: "IoT Gateway",
        peripherals: [
            { label: "Sensor Hub", sub: "ZigBee Mesh", pos: "tl" },
            { label: "Edge Node A", sub: "LoRa 868MHz", pos: "bl" },
            { label: "Cloud MQTT", sub: "TLS 1.3", pos: "r" },
            { label: "Edge Node B", sub: "BLE Mesh", pos: "tr" }
        ]
    }
};

function drawCircuitNode(x, y, label, subtext, isCore, isActive) {
    const glow = isActive ? 0.3 : 0.15;
    simCtx.fillStyle = isCore ? `rgba(0, 255, 65, ${glow})` : 'rgba(0, 50, 0, 0.5)';
    simCtx.strokeStyle = isCore ? '#00ff41' : '#00aa22';
    simCtx.lineWidth = isCore ? 2 : 1;
    const w = isCore ? 220 : 130;
    const h = isCore ? 70 : 45;

    // Glow effect when active
    if (isActive && isCore) {
        simCtx.shadowColor = '#00ff41';
        simCtx.shadowBlur = 15;
    }
    simCtx.beginPath(); simCtx.rect(x - w/2, y - h/2, w, h); simCtx.fill(); simCtx.stroke();
    simCtx.shadowBlur = 0;

    // Connection pins
    simCtx.fillStyle = '#00ff41';
    simCtx.beginPath(); simCtx.arc(x - w/2, y, 4, 0, Math.PI*2); simCtx.fill();
    simCtx.beginPath(); simCtx.arc(x + w/2, y, 4, 0, Math.PI*2); simCtx.fill();

    simCtx.textAlign = "center"; simCtx.fillStyle = '#fff';
    simCtx.font = isCore ? "bold 13px monospace" : "11px monospace";
    simCtx.fillText(label, x, y - 5);
    simCtx.fillStyle = '#00ff41'; simCtx.font = isCore ? "11px monospace" : "9px monospace";
    simCtx.fillText(subtext, x, y + 14);
}

setInterval(() => {
    if(!simCanvas.width) return;
    simCtx.clearRect(0, 0, simCanvas.width, simCanvas.height);

    const devType = document.getElementById('device-category').value;
    const profile = document.getElementById('device-profile').value;
    const ram = document.getElementById('val-ram').innerText;
    const topo = deviceTopologies[devType] || deviceTopologies.sensor;

    const cx = simCanvas.width / 2;
    const cy = simCanvas.height / 2;

    // Calculate peripheral positions based on their role
    const positions = topo.peripherals.map((p, i) => {
        let x, y;
        if (p.pos === "tl") { x = cx - 280; y = cy - 100; }
        else if (p.pos === "bl") { x = cx - 280; y = cy + 100; }
        else if (p.pos === "r") { x = cx + 280; y = cy; }
        else if (p.pos === "tr") { x = cx + 280; y = cy - 100; }
        else { x = cx - 280; y = cy + i * 80; }
        return { ...p, x, y };
    });

    // Draw wires
    simCtx.strokeStyle = 'rgba(0, 255, 65, 0.35)';
    simCtx.lineWidth = 1.5;
    simCtx.setLineDash([6, 4]);
    positions.forEach(p => {
        simCtx.beginPath();
        simCtx.moveTo(p.x, p.y);
        // Route through intermediate point
        const midX = p.x < cx ? cx - 80 : cx + 80;
        simCtx.lineTo(midX, p.y);
        simCtx.lineTo(midX, cy);
        simCtx.lineTo(cx, cy);
        simCtx.stroke();
    });
    simCtx.setLineDash([]);

    // Spawn data packets
    if (isSimulating) {
        positions.forEach(p => {
            if (Math.random() > 0.93) {
                const midX = p.x < cx ? cx - 80 : cx + 80;
                dataPackets.push({
                    sx: p.x, sy: p.y,
                    mx: midX, my: p.y,
                    ex: cx, ey: cy,
                    progress: 0,
                    color: p.pos === "r" || p.pos === "tr" ? '#ffcc00' : '#00ffaa'
                });
            }
        });
    }

    // Animate packets
    for (let i = dataPackets.length - 1; i >= 0; i--) {
        let pk = dataPackets[i];
        pk.progress += 0.025;
        if (pk.progress >= 1) { dataPackets.splice(i, 1); continue; }

        let px, py;
        if (pk.progress < 0.4) {
            const t = pk.progress / 0.4;
            px = pk.sx + (pk.mx - pk.sx) * t;
            py = pk.sy;
        } else if (pk.progress < 0.7) {
            const t = (pk.progress - 0.4) / 0.3;
            px = pk.mx;
            py = pk.my + (pk.ey - pk.my) * t;
        } else {
            const t = (pk.progress - 0.7) / 0.3;
            px = pk.mx + (pk.ex - pk.mx) * t;
            py = pk.ey;
        }

        simCtx.fillStyle = pk.color;
        simCtx.shadowColor = pk.color;
        simCtx.shadowBlur = 8;
        simCtx.beginPath(); simCtx.arc(px, py, 3, 0, Math.PI*2); simCtx.fill();
        simCtx.shadowBlur = 0;
    }

    // Draw nodes
    positions.forEach(p => drawCircuitNode(p.x, p.y, p.label, p.sub, false, isSimulating));
    drawCircuitNode(cx, cy, `[${profile}] ${topo.core}`, `RAM: ${ram}`, true, isSimulating);

    // Status bar
    simCtx.textAlign = "left"; simCtx.fillStyle = isSimulating ? '#00ff41' : '#555'; simCtx.font = "bold 14px monospace";
    simCtx.fillText(`[SWARM_STATE]: ${isSimulating ? 'EXECUTING TARGET DIRECTIVE...' : 'IDLE / AWAITING DEPLOYMENT'}`, 20, 30);

    // Data throughput indicator
    if (isSimulating) {
        simCtx.fillStyle = '#00ff41'; simCtx.font = "11px monospace";
        simCtx.fillText(`Active Packets: ${dataPackets.length}  |  Topology: ${topo.core}`, 20, simCanvas.height - 15);
    }
}, 30);

// 3. UI Logic — Hardware Profiles
const hwProfiles = {
    'Nano':    { ram: '64 KB',  ramBytes: 65536,    cpu: '48 MHz',   flash: '512 KB', power: '50 mW' },
    'Micro':   { ram: '256 KB', ramBytes: 262144,   cpu: '120 MHz',  flash: '1 MB',   power: '140 mW' },
    'Edge':    { ram: '2 MB',   ramBytes: 2097152,  cpu: '400 MHz',  flash: '8 MB',   power: '310 mW' },
    'Gateway': { ram: '16 MB',  ramBytes: 16777216, cpu: '1000 MHz', flash: '64 MB',  power: '2500 mW' }
};

document.getElementById('device-profile').addEventListener('change', (e) => {
    const p = hwProfiles[e.target.value];
    document.getElementById('val-ram').innerText = p.ram;
    document.getElementById('val-cpu').innerText = p.cpu;
    document.getElementById('val-flash').innerText = p.flash;
    document.getElementById('val-power').innerText = p.power;
    document.getElementById('feasibility-bar').style.backgroundColor = e.target.value === 'Nano' ? '#ff3333' : e.target.value === 'Micro' ? '#ffcc00' : '#00ff41';
});

// Tab switching
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.style.display = 'none');
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab + '-view').style.display = 'block';
        if(btn.dataset.tab === 'canvas-env') resizeSim();
    });
});

// 4. Fleet Compatibility — Dynamic Analysis
function updateFleetTable(codeText) {
    const codeBytes = new Blob([codeText]).size;
    const lineCount = codeText.split('\n').length;
    // Estimate runtime RAM: base interpreter + code size * overhead
    const estimatedRAM = 8192 + codeBytes * 12 + lineCount * 256;
    const hasHeavyLibs = /numpy|pandas|sklearn|tensorflow|torch/.test(codeText);

    const fleetBody = document.getElementById('fleet-body');
    fleetBody.innerHTML = '';

    Object.entries(hwProfiles).forEach(([name, profile]) => {
        const ramAvail = profile.ramBytes;
        const ramNeeded = hasHeavyLibs ? estimatedRAM * 10 : estimatedRAM;
        const fits = ramNeeded < ramAvail * 0.85; // 85% headroom

        const latency = fits ? (ramAvail / ramNeeded * 2).toFixed(1) : '--';
        const peakRAM = fits ? (ramNeeded / 1024).toFixed(1) : '--';
        const power = fits ? (parseInt(profile.power) * (ramNeeded / ramAvail) * 0.8).toFixed(1) : '--';

        const statusClass = fits ? 'status-ok' : 'status-err';
        const statusText = fits ? 'COMPATIBLE' : 'OOM ERROR';
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${name.toUpperCase()}</td>
            <td><span class="${statusClass}">${statusText}</span></td>
            <td>${latency}</td>
            <td>${peakRAM}</td>
            <td>${power}</td>
        `;
        fleetBody.appendChild(tr);
    });

    // Update live graphs
    if (typeof updateLiveGraphs === 'function') {
        updateLiveGraphs(codeText, estimatedRAM, hasHeavyLibs);
    }
}

// 5. Polling & Task Execution
const term = document.getElementById('terminal-output');
const executeBtn = document.getElementById('execute-btn');
const input = document.getElementById('task-input');
const codeBlock = document.getElementById('code-output');
const thinkingBlock = document.getElementById('thinking-output');
const eventFeed = document.getElementById('event-feed');

let isCapturingThinking = false;
let isCapturingCode = false;
let capturedCode = "";

function addEvent(msg) {
    const div = document.createElement('div');
    div.textContent = msg;
    div.style.borderLeft = '3px solid #00ff41';
    div.style.paddingLeft = '8px';
    div.style.marginBottom = '5px';
    div.style.fontSize = '0.8rem';
    eventFeed.appendChild(div);
    eventFeed.scrollTop = eventFeed.scrollHeight;
}

setInterval(async () => {
    try {
        const res = await fetch('/api/logs');
        if(!res.ok) return;
        const text = await res.text();
        if(text.length === 0) return;

        // Terminal output
        term.textContent += text;
        term.scrollTop = term.scrollHeight;

        // ── THINKING EXTRACTION (live streaming) ──
        if(text.includes("[THINKING]")) {
            isCapturingThinking = true;
            thinkingBlock.textContent = "";
            thinkingBlock.style.color = "#00ff41";
            thinkingBlock.style.fontStyle = "normal";
        }
        if(isCapturingThinking) {
            let chunk = text.replace("[THINKING]", "").replace("[/THINKING]", "");
            thinkingBlock.textContent += chunk;
            thinkingBlock.scrollTop = thinkingBlock.scrollHeight;
        }
        if(text.includes("[/THINKING]")) {
            isCapturingThinking = false;
        }

        // ── CODE EXTRACTION ──
        if(text.includes("[CODE_START]")) {
            isCapturingCode = true;
            capturedCode = "";
        }
        if(isCapturingCode) {
            capturedCode += text;
        }
        if(text.includes("[CODE_END]")) {
            isCapturingCode = false;
            let code = capturedCode.split("[CODE_START]").pop().split("[CODE_END]")[0].trim();
            if(code.length > 5) {
                codeBlock.textContent = code;
                // Update fleet table with real code analysis
                updateFleetTable(code);
            }
            capturedCode = "";
        }

        // ── EVENT FEED ──
        const tags = ["Memory Check", "Planning", "Spawning", "Sandbox QA", "Red Team", "Self-Repair", "System", "WARNING", "ERROR"];
        tags.forEach(tag => {
            if(text.includes(`[${tag}]`)) {
                const line = text.split(`[${tag}]`).pop().split("\n")[0].trim();
                if(line) addEvent(`[${tag}] ${line}`);
            }
        });

        // ── SIMULATION STATE ──
        if(text.includes("[DONE]")) isSimulating = false;

    } catch(e) {}
}, 500);

executeBtn.addEventListener('click', async () => {
    if(!input.value.trim()) return;
    executeBtn.disabled = true;
    isSimulating = true;
    dataPackets = [];
    codeBlock.textContent = "# Source code generation pending...";
    thinkingBlock.textContent = "Waiting for Architect model strategy...";
    thinkingBlock.style.color = "#aaa";
    thinkingBlock.style.fontStyle = "italic";
    eventFeed.innerHTML = "";
    addEvent("Pipeline initiated.");
    term.textContent += `\n> UPLINK: Initiating IoT AI Deployment Pipeline...\n`;

    // Reset fleet table
    document.getElementById('fleet-body').innerHTML = '<tr><td colspan="5" style="text-align:center;opacity:0.5">Awaiting code generation...</td></tr>';

    try {
        await fetch('/api/swarm', { method: 'POST', body: input.value });
    } catch(e) {
        term.textContent += `\n[ERROR] Connection failed.\n`;
        isSimulating = false;
    } finally {
        setTimeout(() => { executeBtn.disabled = false; }, 2000);
    }
});

// ══════════════════════════════════════════
// 6. LIVE PROJECT STATS — Chart.js Graphs
// ══════════════════════════════════════════
let liveCharts = {};

function initLiveCharts() {
    if (Object.keys(liveCharts).length > 0 || typeof Chart === 'undefined') return;

    Chart.defaults.color = '#00ff41';
    Chart.defaults.borderColor = 'rgba(0, 255, 65, 0.15)';
    Chart.defaults.font.family = "'Courier New', monospace";

    liveCharts.ram = new Chart(document.getElementById('live-ram-chart'), {
        type: 'bar',
        data: { labels: ['NANO', 'MICRO', 'EDGE', 'GATEWAY'], datasets: [{ label: 'Estimated RAM (KB)', data: [0, 0, 0, 0], backgroundColor: '#ffcc00' }] },
        options: { responsive: true }
    });

    liveCharts.latency = new Chart(document.getElementById('live-latency-chart'), {
        type: 'line',
        data: { labels: ['NANO', 'MICRO', 'EDGE', 'GATEWAY'], datasets: [{ label: 'Latency (ms)', data: [0, 0, 0, 0], borderColor: '#00ff41', tension: 0.3 }] },
        options: { responsive: true, scales: { y: { beginAtZero: true } } }
    });

    liveCharts.power = new Chart(document.getElementById('live-power-chart'), {
        type: 'bar',
        data: { labels: ['NANO', 'MICRO', 'EDGE', 'GATEWAY'], datasets: [{ label: 'Power (mW)', data: [0, 0, 0, 0], backgroundColor: '#ff3333' }] },
        options: { responsive: true }
    });

    liveCharts.complexity = new Chart(document.getElementById('live-complexity-chart'), {
        type: 'doughnut',
        data: { labels: ['Code Lines', 'Comments/Whitespace', 'Imports'], datasets: [{ data: [1, 1, 1], backgroundColor: ['#00ff41', '#0078d4', '#ffcc00'], borderWidth: 1 }] },
        options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
    });
}

function updateLiveGraphs(codeText, baseRAM, hasHeavyLibs) {
    if (Object.keys(liveCharts).length === 0) initLiveCharts();

    const ramData = [];
    const latencyData = [];
    const powerData = [];

    Object.entries(hwProfiles).forEach(([name, profile]) => {
        const ramAvail = profile.ramBytes;
        const ramNeeded = hasHeavyLibs ? baseRAM * 10 : baseRAM;
        const fits = ramNeeded < ramAvail * 0.85;

        ramData.push(fits ? (ramNeeded / 1024).toFixed(1) : 0);
        latencyData.push(fits ? parseFloat((ramAvail / ramNeeded * 2).toFixed(1)) : 0);
        powerData.push(fits ? parseFloat((parseInt(profile.power) * (ramNeeded / ramAvail) * 0.8).toFixed(1)) : 0);
    });

    liveCharts.ram.data.datasets[0].data = ramData;
    liveCharts.ram.update();

    liveCharts.latency.data.datasets[0].data = latencyData;
    liveCharts.latency.update();

    liveCharts.power.data.datasets[0].data = powerData;
    liveCharts.power.update();

    // Code complexity logic
    const lines = codeText.split('\n');
    let codeLines = 0, comments = 0, imports = 0;
    lines.forEach(l => {
        const t = l.trim();
        if (t.startsWith('#') || t === '') comments++;
        else if (t.startsWith('import ') || t.startsWith('from ')) imports++;
        else codeLines++;
    });

    liveCharts.complexity.data.datasets[0].data = [codeLines, comments, imports];
    liveCharts.complexity.update();
}

// ══════════════════════════════════════════
// 7. TAB SWITCHING LOGIC
// ══════════════════════════════════════════
const tabButtons = document.querySelectorAll('.tab-btn');
const tabMap = {
    'terminal': 'terminal-view',
    'source': 'source-view',
    'canvas-env': 'canvas-env-view',
    'results': 'results-view'
};

tabButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        tabButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        Object.values(tabMap).forEach(viewId => {
            const el = document.getElementById(viewId);
            if (el) el.style.display = 'none';
        });

        const targetId = tabMap[btn.dataset.tab];
        if (targetId) {
            const targetEl = document.getElementById(targetId);
            if (targetEl) {
                targetEl.style.display = (btn.dataset.tab === 'canvas-env') ? 'block' : 'flex';
                if (targetEl.style.display === 'flex') targetEl.style.flexDirection = 'column';
            }
        }

        if (btn.dataset.tab === 'results') {
            setTimeout(() => { if (Object.keys(liveCharts).length === 0) initLiveCharts(); }, 200);
        }

        if (btn.dataset.tab === 'canvas-env') {
            setTimeout(resizeSim, 100);
        }
    });
});

