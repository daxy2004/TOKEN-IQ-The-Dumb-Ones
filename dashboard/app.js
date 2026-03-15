/* ═══════════════════════════════════════════════════════════════
   Alpha vs Omega — War Room Logic
   ═══════════════════════════════════════════════════════════════ */

let chart, candleSeries;
let currentRes = "5m";
let lastPoll = 0;
let isBotRunning = false;

// Formatters
const fmtNum = (n, d = 2) => Number(n).toLocaleString(undefined, { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtUSD = (n) => "$" + fmtNum(n, 2);
const fmtTime = (ts) => new Date(ts * 1000).toLocaleTimeString();
const fmtDateTime = (ts) => ts ? new Date(ts * 1000).toLocaleString() : "—";

// ── DOM Elements ─────────────────────────────────────────────
const els = {
    btnStart: document.getElementById('btn-start'),
    btnStop: document.getElementById('btn-stop'),
    btnModeDemo: document.getElementById('btn-mode-demo'),
    btnModeStrict: document.getElementById('btn-mode-strict'),
    modeMinLayers: document.getElementById('mode-min-layers'),
    modeCurrent: document.getElementById('mode-current'),
    tickerSymbol: document.getElementById('ticker-symbol'),
    tickerPrice: document.getElementById('ticker-price'),
    tickerChange: document.getElementById('ticker-change'),
    regimeBadge: document.getElementById('regime-badge'),
    regimeText: document.getElementById('regime-text'),
    botPill: document.getElementById('bot-status-pill'),
    botPillText: document.querySelector('.status-text'),
    uptime: document.getElementById('uptime'),

    // Meta Row
    metaRegime: document.getElementById('meta-regime'),
    metaAdx: document.getElementById('meta-adx'),
    metaHurst: document.getElementById('meta-hurst'),
    metaVol: document.getElementById('meta-vol'),
    metaAtr: document.getElementById('meta-atr'),
    proofDataSource: document.getElementById('proof-data-source'),
    proofExecution: document.getElementById('proof-execution'),
    proofLastUpdate: document.getElementById('proof-last-update'),
    alphaBar: document.getElementById('alpha-bar'),
    omegaBar: document.getElementById('omega-bar'),
    alphaPct: document.getElementById('alpha-pct'),
    omegaPct: document.getElementById('omega-pct'),

    // Alpha Panel
    alphaSignal: document.getElementById('alpha-signal-badge'),
    alphaLayers: document.getElementById('alpha-layers'),
    alphaTrades: document.getElementById('alpha-trades'),
    alphaWr: document.getElementById('alpha-wr'),
    alphaPnl: document.getElementById('alpha-pnl'),
    alphaReason: document.getElementById('alpha-reason'),

    // Omega Panel
    omegaSignal: document.getElementById('omega-signal-badge'),
    omegaLayers: document.getElementById('omega-layers'),
    omegaTrades: document.getElementById('omega-trades'),
    omegaWr: document.getElementById('omega-wr'),
    omegaPnl: document.getElementById('omega-pnl'),
    omegaReason: document.getElementById('omega-reason'),

    // Scoreboard & Meta
    scoreAlphaPnl: document.getElementById('score-alpha-pnl'),
    scoreAlphaTrades: document.getElementById('score-alpha-trades'),
    scoreOmegaPnl: document.getElementById('score-omega-pnl'),
    scoreOmegaTrades: document.getElementById('score-omega-trades'),
    scoreTotalPnl: document.getElementById('score-total-pnl'),
    metaCorr: document.getElementById('meta-corr'),
    metaFunding: document.getElementById('meta-funding'),
    metaKellyA: document.getElementById('meta-kelly-a'),
    metaKellyO: document.getElementById('meta-kelly-o'),
    metaCycles: document.getElementById('meta-cycles'),

    // Tables
    posTbody: document.getElementById('positions-tbody'),
    ordTbody: document.getElementById('orders-tbody'),
    tradesTbody: document.getElementById('trades-tbody'),
    posEmpty: document.getElementById('pos-empty'),
    ordEmpty: document.getElementById('ord-empty'),
    tradeEmpty: document.getElementById('trade-empty'),
    posCount: document.getElementById('pos-count'),
    ordCount: document.getElementById('ord-count'),
    tradeCount: document.getElementById('trade-count')
};


// ── Initialization ───────────────────────────────────────────
function initChart() {
    const container = document.getElementById('price-chart');
    chart = LightweightCharts.createChart(container, {
        layout: {
            background: { type: 'solid', color: 'transparent' },
            textColor: '#8892a8',
        },
        grid: {
            vertLines: { color: 'rgba(99, 132, 255, 0.04)' },
            horzLines: { color: 'rgba(99, 132, 255, 0.04)' },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
            vertLine: { width: 1, color: '#4a5268', style: 3 },
            horzLine: { width: 1, color: '#4a5268', style: 3 },
        },
        rightPriceScale: { borderColor: 'rgba(99, 132, 255, 0.1)' },
        timeScale: { borderColor: 'rgba(99, 132, 255, 0.1)', timeVisible: true }
    });

    candleSeries = chart.addCandlestickSeries({
        upColor: '#00e676',
        downColor: '#ff5252',
        borderVisible: false,
        wickUpColor: '#00e676',
        wickDownColor: '#ff5252',
    });

    // Resize observer
    new ResizeObserver(entries => {
        if (entries.length === 0 || entries[0].target !== container) { return; }
        const newRect = entries[0].contentRect;
        chart.applyOptions({ height: newRect.height, width: newRect.width });
    }).observe(container);

    // Resolution buttons
    document.querySelectorAll('.btn-sm').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.btn-sm').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            currentRes = e.target.dataset.res;
            fetchCandles();
        });
    });
}

// ── Data Fetching ────────────────────────────────────────────
async function apiGet(endpoint) {
    try {
        const res = await fetch(endpoint);
        if (!res.ok) throw new Error(res.statusText);
        return await res.json();
    } catch (e) {
        console.error("API error:", endpoint, e);
        return null;
    }
}

async function apiPost(endpoint) {
    try {
        const res = await fetch(endpoint, { method: 'POST' });
        return await res.json();
    } catch (e) { console.error(e); }
}

async function setMode(demoMode, minLayers = null) {
    const params = new URLSearchParams();
    if (demoMode !== null && demoMode !== undefined) {
        params.set('demo_mode', demoMode ? 'true' : 'false');
    }
    if (minLayers !== null && minLayers !== undefined) {
        params.set('min_layers', String(minLayers));
    }
    return await apiPost(`/api/mode?${params.toString()}`);
}

function updateModeUI(mode) {
    if (!mode) return;

    const demoMode = !!mode.demo_mode;
    const minLayers = Number(mode.min_layers || 2);
    const required = Number(mode.required_layers || (demoMode ? minLayers : 7));

    els.btnModeDemo.classList.toggle('active', demoMode);
    els.btnModeStrict.classList.toggle('active', !demoMode);
    els.modeMinLayers.value = String(minLayers);
    els.modeCurrent.textContent = `Mode: ${demoMode ? 'DEMO' : 'STRICT'} (need ${required}/7)`;
}

async function fetchCandles() {
    const data = await apiGet(`/api/candles?resolution=${currentRes}`);
    if (data && data.candles) {
        candleSeries.setData(data.candles);
    }
}

// ── UI Updaters ──────────────────────────────────────────────
function updateTicker(data) {
    if (!data || !data.result) return;
    const r = data.result;
    els.tickerPrice.textContent = fmtUSD(r.spot_price);

    const chg = Number(r.mark_change_24h);
    els.tickerChange.textContent = (chg > 0 ? '+' : '') + chg.toFixed(2) + '%';
    els.tickerChange.className = `ticker-change ${chg >= 0 ? 'up' : 'down'}`;

    // Flash animation on chart
    const bg = document.getElementById('dashboard-grid');
    bg.classList.remove('flash-up', 'flash-down');
    void bg.offsetWidth; // trigger reflow
    bg.classList.add(chg >= 0 ? 'flash-up' : 'flash-down');
}

function updateRegimeBadge(regime) {
    els.regimeText.textContent = regime;
    els.metaRegime.textContent = regime;
    els.regimeBadge.className = 'regime-badge';
    if (regime === 'TRENDING') {
        els.regimeBadge.classList.add('regime-trending');
        els.metaRegime.style.color = 'var(--green)';
    } else if (regime === 'RANGING') {
        els.regimeBadge.classList.add('regime-ranging');
        els.metaRegime.style.color = 'var(--amber)';
    } else {
        els.regimeBadge.classList.add('regime-volatile');
        els.metaRegime.style.color = 'var(--red)';
    }
}

function updateSignalLights(container, layersData) {
    if (!layersData || !container) return;
    const children = container.children;
    for (let i = 0; i < layersData.length; i++) {
        const d = layersData[i];
        if (!children[i]) continue;
        const dot = children[i].querySelector('.layer-dot');
        const nm = children[i].querySelector('.layer-name');

        // Remove old details
        const oldDetail = children[i].querySelector('.layer-detail');
        if (oldDetail) oldDetail.remove();

        // Update dot
        dot.className = 'layer-dot';
        children[i].className = 'layer-item';

        if (d.bull) {
            dot.classList.add('bull');
            children[i].classList.add('active-bull');
        } else if (d.bear) {
            dot.classList.add('bear');
            children[i].classList.add('active-bear');
        } else {
            dot.classList.add('off');
        }

        // Add detail
        const det = document.createElement('span');
        det.className = 'layer-detail';
        det.textContent = d.detail;
        children[i].appendChild(det);
    }
}

function updateBotPanel(panelPrefix, data, pnl) {
    if (!data) return;

    // Signal Badge
    const sig = data.signal;
    const badge = document.getElementById(`${panelPrefix}-signal-badge`);
    if (sig) {
        badge.textContent = `${sig.action} (${(sig.strength * 100).toFixed(0)}%)`;
        badge.className = `signal-badge signal-${sig.action}`;
        document.getElementById(`${panelPrefix}-reason`).textContent = sig.reason;
    } else {
        badge.textContent = "HOLD";
        badge.className = "signal-badge signal-hold";
    }

    // Layers
    if (data.layers) {
        updateSignalLights(document.getElementById(`${panelPrefix}-layers`), data.layers);
    }

    // Stats
    const st = data.stats;
    if (st) {
        document.getElementById(`${panelPrefix}-trades`).textContent = st.trades;
        const wr = st.trades > 0 ? (st.wins / st.trades) * 100 : 0;
        document.getElementById(`${panelPrefix}-wr`).textContent = wr.toFixed(1) + '%';

        // Pseudo P&L based on simulated tracking, or default 0
        const pnlEl = document.getElementById(`${panelPrefix}-pnl`);
        pnlEl.textContent = fmtUSD(st.pnl);
        pnlEl.style.color = st.pnl >= 0 ? 'var(--green)' : 'var(--red)';
    }
}

function updateTables(pos, ord, trades) {
    // Trades
    els.tradesTbody.innerHTML = '';
    if (trades && trades.length > 0) {
        els.tradeEmpty.style.display = 'none';
        els.tradeCount.textContent = trades.length;
        // Show last 20 reversed
        [...trades].reverse().slice(0, 20).forEach(t => {
            const tr = document.createElement('tr');
            const isAlpha = t.bot === 'alpha';
            tr.innerHTML = `
                <td>${fmtTime(t.timestamp)}</td>
                <td class="${isAlpha ? 'bot-tag-alpha' : 'bot-tag-omega'}">${isAlpha ? 'ALPHA' : 'OMEGA'}</td>
                <td class="side-${t.action.toLowerCase()}">${t.action.toUpperCase()}</td>
                <td>${t.size}</td>
                <td>${fmtUSD(t.price)}</td>
                <td>${t.executed ? '<span style="color:var(--green)">Filled</span>' : '<span style="color:var(--red)">Failed</span>'}</td>
            `;
            els.tradesTbody.appendChild(tr);
        });
    } else {
        els.tradeEmpty.style.display = 'block';
        els.tradeCount.textContent = '0';
    }
}

async function renderDashboard() {
    const status = await apiGet('/api/status');
    if (!status) return;

    // Boot UI config
    if (status.status) {
        isBotRunning = status.status.running;
        els.btnStart.disabled = isBotRunning;
        els.btnStop.disabled = !isBotRunning;

        if (isBotRunning) {
            els.botPill.classList.add('online');
            els.botPillText.textContent = "RUNNING";

            // Format uptime
            const s = status.status.uptime_seconds;
            const h = String(Math.floor(s / 3600)).padStart(2, '0');
            const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
            const sec = String(Math.floor(s % 60)).padStart(2, '0');
            els.uptime.textContent = `T+ ${h}:${m}:${sec}`;
        } else {
            els.botPill.classList.remove('online');
            els.botPillText.textContent = "STOPPED";
            els.uptime.textContent = "00:00:00";
        }

        els.proofDataSource.textContent = status.status.data_source || '—';
        els.proofExecution.textContent = status.status.execution_mode || '—';
        els.proofExecution.style.color = status.status.execution_mode === 'LIVE'
            ? 'var(--green)'
            : status.status.execution_mode === 'SIMULATED'
                ? 'var(--amber)'
                : 'var(--red)';
        els.proofLastUpdate.textContent = fmtDateTime(status.status.last_tick_epoch);
    }

    if (status.mode) {
        updateModeUI(status.mode);
    }

    // Ticker
    const ticker = await apiGet('/api/ticker');
    if (ticker) updateTicker(ticker);

    // Meta Engine
    const meta = status.meta;
    if (meta) {
        updateRegimeBadge(meta.regime);
        els.metaAdx.textContent = meta.adx.toFixed(1);
        els.metaHurst.textContent = meta.hurst.toFixed(3);
        els.metaVol.textContent = meta.volatility_scalar.toFixed(2) + 'x';
        els.metaAtr.textContent = fmtNum(meta.base_atr, 1);

        const aPct = (meta.alpha_weight * 100).toFixed(0);
        const oPct = (meta.omega_weight * 100).toFixed(0);
        els.alphaPct.textContent = aPct;
        els.omegaPct.textContent = oPct;
        els.alphaBar.style.width = aPct + '%';
        els.omegaBar.style.width = oPct + '%';

        els.metaCorr.textContent = meta.correlation_blocked ? "BLOCKED" : "CLEAR";
        els.metaCorr.style.color = meta.correlation_blocked ? "var(--red)" : "var(--green)";
        els.metaFunding.textContent = meta.funding_override || "NONE";
    }

    // Bots
    updateBotPanel('alpha', {
        signal: status.alpha.last_signal,
        layers: status.alpha.layers,
        stats: status.alpha_stats
    });
    updateBotPanel('omega', {
        signal: status.omega.last_signal,
        layers: status.omega.layers,
        stats: status.omega_stats
    });

    // Scoreboard
    let totalPnl = 0;

    if (status.alpha_stats) {
        els.scoreAlphaPnl.textContent = fmtUSD(status.alpha_stats.pnl);
        els.scoreAlphaPnl.style.color = status.alpha_stats.pnl >= 0 ? "var(--alpha)" : "var(--red)";
        els.scoreAlphaTrades.textContent = status.alpha_stats.trades + " trades";

        let ka = (status.alpha_stats.wins / Math.max(1, status.alpha_stats.trades)) * 0.25;
        els.metaKellyA.textContent = (ka * 100).toFixed(1) + "%";

        totalPnl += status.alpha_stats.pnl;
    }
    if (status.omega_stats) {
        els.scoreOmegaPnl.textContent = fmtUSD(status.omega_stats.pnl);
        els.scoreOmegaPnl.style.color = status.omega_stats.pnl >= 0 ? "var(--omega)" : "var(--red)";
        els.scoreOmegaTrades.textContent = status.omega_stats.trades + " trades";

        let ko = (status.omega_stats.wins / Math.max(1, status.omega_stats.trades)) * 0.25;
        els.metaKellyO.textContent = (ko * 100).toFixed(1) + "%";

        totalPnl += status.omega_stats.pnl;
    }
    if (status.status) els.metaCycles.textContent = status.status.cycles;

    // Total Revenue
    if (els.scoreTotalPnl) {
        els.scoreTotalPnl.textContent = fmtUSD(totalPnl);
        els.scoreTotalPnl.style.color = totalPnl >= 0 ? "#00e676" : "#ff5252";
    }

    // Tables
    const trades = await apiGet('/api/trades');
    updateTables(null, null, trades ? trades.trades : []);

    // Fetch candles roughly every minute
    const now = Date.now();
    if (now - lastPoll > 60000) {
        fetchCandles();
        lastPoll = now;
    }
}

// ── Bindings ─────────────────────────────────────────────────
els.btnStart.addEventListener('click', () => {
    apiPost('/api/bot/start').then(renderDashboard);
});
els.btnStop.addEventListener('click', () => {
    apiPost('/api/bot/stop').then(renderDashboard);
});

els.btnModeDemo.addEventListener('click', async () => {
    const minLayers = Number(els.modeMinLayers.value || 2);
    const result = await setMode(true, minLayers);
    if (result) {
        updateModeUI(result);
        renderDashboard();
    }
});

els.btnModeStrict.addEventListener('click', async () => {
    const result = await setMode(false, null);
    if (result) {
        updateModeUI(result);
        renderDashboard();
    }
});

els.modeMinLayers.addEventListener('change', async () => {
    const minLayers = Number(els.modeMinLayers.value || 2);
    const keepDemo = els.btnModeDemo.classList.contains('active');
    const result = await setMode(keepDemo, minLayers);
    if (result) {
        updateModeUI(result);
    }
});

// Start loop
initChart();
fetchCandles();
setInterval(renderDashboard, 2000); // 2 second polling
renderDashboard();

