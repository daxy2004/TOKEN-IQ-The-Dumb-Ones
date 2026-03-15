# Delta AlgoTrader: Alpha + Omega

## Problem
Most trading bots are built for one market type. That breaks quickly when regime changes.

- Trend-following bots underperform in sideways markets.
- Mean-reversion bots underperform in strong breakouts.

## Solution
We run two strategies in one loop and let a meta layer decide capital split.

- Alpha bot: trend and momentum conditions.
- Omega bot: reversal and mean-reversion conditions.
- Meta engine: regime classification, volatility scaling, and correlation guard.

## What We Built
- Live market data ingestion from Delta API.
- Dual-strategy signal generation with 7-layer visibility per bot.
- Risk manager for position limits, drawdown guard, SL/TP logic.
- Execution engine with graceful fallback to simulated fills for read-only keys.
- Dashboard with live metrics and runtime mode control.

## Why It Is Useful
- Reduces dependence on a single strategy style.
- Makes decisions explainable through layer-by-layer status.
- Allows demo and production behavior from one system:
    - DEMO mode: N-of-7 trigger for visible activity.
    - STRICT mode: full 7-of-7 trigger for conservative operation.

## Live Demo Sequence
1. Show live ticker and candles updating.
2. Start bot and show Alpha/Omega layer states.
3. Toggle DEMO and STRICT mode from dashboard.
4. Show regime changes and capital allocation shifts.
5. Show execution mode indicator (LIVE vs SIMULATED).

## Architecture (Short)
Dashboard -> FastAPI -> TradingBot -> Alpha/Omega + Meta + Risk + Execution -> Delta API.

## Honest Limitations
- Fills are simulated when API key lacks trading permissions.
- Strategy tuning is currently static and symbol-specific.
- Historical persistence and deep analytics are next-step work.

## Next Steps
- Add persistent trade analytics.
- Add richer execution policies.
- Add backtest report export per regime.
