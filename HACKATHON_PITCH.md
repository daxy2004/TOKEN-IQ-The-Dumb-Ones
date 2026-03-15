# Delta AlgoTrader - Hackathon Pitch (Separate Version)

## 1) One-Line Hook
Most bots fail because markets do not stay the same. We built a two-bot system that adapts to regime shifts in real time instead of betting on one style forever.

## 2) The Real Problem
- Momentum-only bots perform in trends and lose in chop.
- Mean-reversion-only bots perform in ranges and break during strong moves.
- Traders usually solve this manually by switching systems late.

## 3) Our Solution
Delta AlgoTrader runs two specialized bots together:
- Alpha: momentum specialist.
- Omega: mean-reversion specialist.
- Meta Engine: decides market regime and reallocates capital between Alpha and Omega.

This creates a portfolio of strategies, not a single fragile strategy.

## 4) Why It Is Different
- Dual-strategy architecture in one execution loop.
- Regime-aware allocation using ADX, Hurst, and volatility context.
- Correlation guard to avoid duplicate directional exposure.
- Live mode control for demo and production behavior:
  - DEMO mode: trigger on N-of-7 layers.
  - STRICT mode: require all 7 layers.

## 5) How It Works (Simple)
1. Fetch live candles, ticker, and orderbook from Delta API.
2. Compute indicators and market regime.
3. Generate Alpha and Omega signals.
4. Apply risk and correlation checks.
5. Execute order (or safe simulated fill when key is read-only).
6. Stream results to the dashboard.

## 6) What We Built
- Backend engine in Python + FastAPI.
- Custom indicator library (trend, volatility, mean-reversion, volume, risk math).
- Live dashboard with 7-layer visibility per bot.
- Runtime DEMO/STRICT toggle from UI.

## 7) Demo Flow (What We Will Show)
1. Open dashboard and show live price updates.
2. Start bot and show both Alpha and Omega layer states.
3. Switch DEMO to STRICT live and explain trade frequency difference.
4. Show regime changes and capital split movement.
5. Show trade log and bot-specific attribution.

## 8) Why This Matters for Delta
- More robust than single-strategy bots.
- Better user trust due to transparent layer-level explainability.
- Easy to productize as a strategy framework with pluggable models.

## 9) Current Status and Honest Limitations
- Live data path is active.
- If API trading key is read-only, fills are simulated for safe demo continuity.
- Funding override exists in meta engine but can be further integrated into execution policy.
- Next milestone: persistent storage for long-run analytics and post-trade review.

## 10) Next Steps
- Add regime backtesting report per symbol and timeframe.
- Add slippage model and advanced execution tactics.
- Add deployment profile presets (demo, paper, strict).

---

## 90-Second Spoken Script
We started with a simple observation: market behavior changes faster than single bots can adapt. A momentum bot can look brilliant in one week and fail in the next. A mean-reversion bot has the opposite problem. So instead of choosing one, we built both and added a meta engine that shifts capital between them in real time.

Alpha handles trends. Omega handles ranges. The meta engine classifies regime using ADX, Hurst, and volatility, then allocates weight accordingly. We also added a correlation guard so both bots do not overcommit in the same direction at the same time.

On the dashboard, you can see every layer that drives each signal. This is important because it makes the system explainable, not a black box. For presentation reliability, we added a live DEMO/STRICT toggle. DEMO gives visible activity with N-of-7 layer triggers, and STRICT enforces full 7-of-7 discipline.

So this project is not just a strategy. It is a regime-aware framework for adaptive trading on Delta, with transparent logic and practical controls for real deployment.

## Q&A Ready Answers
- Why two bots instead of one?
  - Because regime mismatch is the main source of strategy failure.
- How do you avoid overtrading?
  - Risk manager limits, correlation guard, and strict mode.
- Is this live?
  - Live data is real. Execution is real when key permissions allow; otherwise simulated safely.
- What is production path?
  - Persistent analytics, stronger execution policy, and stricter risk calibration.
