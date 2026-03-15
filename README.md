# Delta AlgoTrader: Alpha vs Omega War Room

Hackathon project for Delta Exchange India testnet.

This system runs two specialized bots under one meta-governor:
- Alpha Momentum bot for trend continuation.
- Omega Reversal bot for mean reversion.
- Meta Engine for regime detection, capital allocation, and correlation guard.

It includes a live web dashboard, live market-data ingestion, and a presentation-friendly DEMO/STRICT signal mode toggle.

## Architecture Picture (Hackathon Slide Ready)

```mermaid
flowchart TD
        A[Dashboard UI<br/>index.html + app.js + style.css] -->|REST poll + control| B[FastAPI Server<br/>server.py]
        B --> C[TradingBot Orchestrator<br/>bot.py]
        C --> D[Alpha Momentum<br/>strategies/alpha_momentum.py]
        C --> E[Omega Reversal<br/>strategies/omega_reversal.py]
        C --> F[Meta Engine<br/>meta_engine.py]
        C --> G[Execution Engine<br/>execution_engine.py]
        G --> H[Risk Manager<br/>risk_manager.py]
        C --> I[Indicator Library<br/>indicators.py]
        C --> J[Delta REST Client<br/>delta_client.py]
        J --> K[Delta Exchange India API]

        A -. Mode Toggle .-> B
        B -. updates .-> L[Runtime Config<br/>config.py DEMO_MODE, DEMO_MIN_LAYERS]
```

## What Is Live vs Simulated

- Live market data:
    - Candles, ticker, and orderbook are fetched from Delta REST endpoints in real time.
- Signal generation:
    - Alpha and Omega run on live candles each loop cycle.
- Execution behavior:
    - If trading auth is valid, orders are placed on testnet.
    - If API is read-only or rejects order auth, execution falls back to simulated fill mode so demos still show activity.

## Demo Mode vs Strict Mode

The app now supports runtime mode switching from the dashboard.

- DEMO mode:
    - Trades when at least N layers agree (N configurable from 1 to 7).
    - Good for hackathon presentations and visible activity.
- STRICT mode:
    - Trades only when all 7 layers align.
    - Matches institutional-logic claim more closely.

Backend fields in config:
- DEMO_MODE
- DEMO_MIN_LAYERS

Mode APIs:
- GET /api/mode
- POST /api/mode?demo_mode=true|false&min_layers=1..7

## Project Structure and Responsibilities

```text
hackathon-token/
    bot.py
    config.py
    delta_client.py
    execution_engine.py
    indicators.py
    meta_engine.py
    risk_manager.py
    server.py
    requirements.txt
    README.md
    PROJECT_PITCH.md
    dashboard/
        index.html
        app.js
        style.css
    strategies/
        __init__.py
        base_strategy.py
        alpha_momentum.py
        omega_reversal.py
        ema_crossover.py
        rsi_mean_reversion.py
```

## File and Function Map

### Core Backend

- config.py
    - Global runtime config: symbol, product id, loop interval, risk limits, server host/port, DEMO/STRICT toggles.

- delta_client.py
    - _request(method, path, ...): common REST transport.
    - get_ticker, get_orderbook, get_candles: public market data.
    - get_wallet, get_positions, get_open_orders: account state.
    - place_order, cancel_order: execution endpoints.

- bot.py
    - TradingBot.start/stop: lifecycle.
    - TradingBot._battle_loop: recurring cycle runner.
    - TradingBot._tick: fetch data, run meta, generate alpha/omega signals, apply guard, execute.
    - TradingBot._execute_signal: route signal to execution and update per-bot stats.
    - TradingBot.get_status: aggregate state for API/dashboard.

- meta_engine.py
    - MetaEngine.update: detect regime and compute dynamic weights.
    - MetaEngine.check_correlation_guard: block duplicate-direction conflict.
    - MetaEngine.get_state: exported meta diagnostics.

- execution_engine.py
    - execute_signal: risk gate + price selection + order placement/simulated fill.
    - _current_price/_current_equity/_current_position_size/_open_orders_count: execution prerequisites.
    - get_recent_trades/get_state: dashboard support.

- risk_manager.py
    - evaluate: top-level allow/block decision.
    - check_drawdown/check_position_limit/check_open_orders_limit.
    - compute_order_size/compute_stop_loss/compute_take_profit.

- indicators.py
    - Trend: ema, vwap, macd, supertrend, adx.
    - Volatility: atr, bollinger_bands.
    - Mean reversion: rsi, stochastic, z_score, hurst_exponent.
    - Volume/microstructure: obv, obv_divergence, orderbook_imbalance, volume_surge.
    - Risk math: kelly_criterion, cvar, atr_trailing_stop.

### Strategies

- strategies/base_strategy.py
    - Signal class and BaseStrategy abstraction.

- strategies/alpha_momentum.py
    - AlphaMomentum.calculate_indicators.
    - AlphaMomentum.generate_signal.
    - 7-layer momentum stack with DEMO/STRICT threshold behavior.

- strategies/omega_reversal.py
    - OmegaReversal.calculate_indicators.
    - OmegaReversal.generate_signal.
    - 7-layer reversal stack with DEMO/STRICT threshold behavior.

### Server and Frontend

- server.py
    - FastAPI app and dashboard static serving.
    - API routes for bot control, status, data, battle state, and mode switching.

- dashboard/index.html
    - War room layout, metric cards, bot panels, tables, and mode toggle controls.

- dashboard/app.js
    - Polling and render loop.
    - API integrations for status, ticker, candles, trades.
    - Runtime mode switch handlers for DEMO/STRICT.

- dashboard/style.css
    - Visual style, responsive layout, signal state styling, and mode control styling.

## API Summary

| Endpoint | Method | Purpose |
|---|---|---|
| /api/status | GET | Full state bundle for dashboard |
| /api/battle | GET | Head-to-head alpha vs omega summary |
| /api/alpha | GET | Alpha strategy state and layers |
| /api/omega | GET | Omega strategy state and layers |
| /api/regime | GET | Meta engine regime diagnostics |
| /api/ticker | GET | Live ticker from exchange |
| /api/candles | GET | OHLC candles for chart |
| /api/orderbook | GET | L2 orderbook snapshot |
| /api/trades | GET | Execution trade log |
| /api/bot/start | POST | Start bot loop |
| /api/bot/stop | POST | Stop bot loop |
| /api/mode | GET | Current DEMO/STRICT mode |
| /api/mode | POST | Update mode and demo layer threshold |

## Quick Start

### 1) Create and activate virtual env (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3) Run server

```powershell
python server.py
```

Open dashboard:
- http://localhost:8000

If port 8000 is already in use:
- stop the existing process using that port, or
- run with a different port using uvicorn directly.

## Presentation Checklist

1. Start server and open dashboard.
2. Set mode to DEMO and choose 2/7 or 3/7 for visible signal activity.
3. Show live ticker/candles to prove real data ingestion.
4. Explain Alpha vs Omega layer stacks and regime-aware capital split.
5. Toggle to STRICT to demonstrate production-grade signal discipline.

## One-Line Pitch

Delta AlgoTrader is a dual-brain, regime-aware trading system where Alpha captures trends, Omega fades extremes, and a meta-engine dynamically allocates risk and capital in real time.
