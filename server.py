"""
FastAPI Server — War Room Dashboard & API
Serves the battle dashboard and provides endpoints for both bots + meta engine.
"""

import os
import time
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

import config
from delta_client import DeltaClient
from bot import TradingBot

app = FastAPI(title="Delta AlgoTrader — Alpha vs Omega")
client = DeltaClient()
bot = TradingBot()

# Serve dashboard static files
dashboard_dir = os.path.join(os.path.dirname(__file__), "dashboard")
app.mount("/static", StaticFiles(directory=dashboard_dir), name="static")


@app.get("/")
async def root():
    return FileResponse(os.path.join(dashboard_dir, "index.html"))


# ── Battle Endpoints ──────────────────────────────────────────

@app.get("/api/status")
async def get_status():
    """Full system status: both bots + meta engine."""
    status = bot.get_status()
    status["mode"] = {
        "demo_mode": bool(config.DEMO_MODE),
        "min_layers": int(config.DEMO_MIN_LAYERS),
        "required_layers": int(config.DEMO_MIN_LAYERS) if config.DEMO_MODE else 7,
    }
    return status


@app.get("/api/battle")
async def get_battle():
    """Battle comparison: Alpha vs Omega head-to-head."""
    status = bot.get_status()
    return {
        "regime": status["meta"]["regime"],
        "alpha": {
            "name": "Alpha · Momentum",
            "signal": status["alpha"].get("last_signal"),
            "layers": status["alpha"].get("layers", []),
            "stats": status["alpha_stats"],
            "weight": status["meta"]["alpha_weight"],
        },
        "omega": {
            "name": "Omega · Reversal",
            "signal": status["omega"].get("last_signal"),
            "layers": status["omega"].get("layers", []),
            "stats": status["omega_stats"],
            "weight": status["meta"]["omega_weight"],
        },
        "meta": status["meta"],
    }


@app.get("/api/regime")
async def get_regime():
    """Current market regime and meta-engine state."""
    return bot.meta.get_state()


@app.get("/api/alpha")
async def get_alpha():
    """Alpha bot detailed state with all 7 layers."""
    return bot.alpha.get_state()


@app.get("/api/omega")
async def get_omega():
    """Omega bot detailed state with all 7 layers."""
    return bot.omega.get_state()


# ── Data Endpoints ────────────────────────────────────────────

@app.get("/api/portfolio")
async def get_portfolio():
    wallet = client.get_wallet()
    balances = wallet.get("result", [])
    total = sum(float(b.get("balance", 0)) for b in balances)
    return {
        "total_equity": total,
        "balances": balances,
        "pnl": 0,
        "pnl_pct": 0,
    }


@app.get("/api/positions")
async def get_positions():
    data = client.get_positions(config.PRODUCT_ID)
    positions = data.get("result", [])
    return {"positions": positions}


@app.get("/api/orders")
async def get_orders():
    data = client.get_open_orders(config.PRODUCT_ID)
    orders = data.get("result", [])
    return {"orders": orders}


@app.get("/api/trades")
async def get_trades():
    return {"trades": bot.execution.trade_log}


@app.get("/api/candles")
async def get_candles(resolution: str = "5m"):
    data = client.get_candles(config.SYMBOL, resolution)
    raw = data.get("result", [])
    candles = []
    for c in raw:
        candles.append({
            "time": c.get("time", 0),
            "open": float(c.get("open", 0)),
            "high": float(c.get("high", 0)),
            "low": float(c.get("low", 0)),
            "close": float(c.get("close", 0)),
            "volume": float(c.get("volume", 0)),
        })
    candles.sort(key=lambda x: x["time"])
    return {"candles": candles}


@app.get("/api/ticker")
async def get_ticker():
    data = client.get_ticker(config.SYMBOL)
    return data


@app.get("/api/orderbook")
async def get_orderbook():
    data = client.get_orderbook(config.SYMBOL)
    return data


@app.get("/api/metrics")
async def get_metrics():
    status = bot.get_status()
    return {
        "alpha_trades": status["alpha_stats"]["trades"],
        "omega_trades": status["omega_stats"]["trades"],
        "total_trades": status["execution"]["total_trades"],
        "regime": status["meta"]["regime"],
        "adx": status["meta"]["adx"],
        "hurst": status["meta"]["hurst"],
        "drawdown_pct": 0,
        "total_signals": bot.cycle_count,
    }


@app.get("/api/mode")
async def get_mode():
    return {
        "demo_mode": bool(config.DEMO_MODE),
        "min_layers": int(config.DEMO_MIN_LAYERS),
        "required_layers": int(config.DEMO_MIN_LAYERS) if config.DEMO_MODE else 7,
    }


@app.post("/api/mode")
async def set_mode(demo_mode: bool | None = None, min_layers: int | None = None):
    if demo_mode is not None:
        config.DEMO_MODE = bool(demo_mode)

    if min_layers is not None:
        config.DEMO_MIN_LAYERS = max(1, min(7, int(min_layers)))

    return {
        "updated": True,
        "demo_mode": bool(config.DEMO_MODE),
        "min_layers": int(config.DEMO_MIN_LAYERS),
        "required_layers": int(config.DEMO_MIN_LAYERS) if config.DEMO_MODE else 7,
    }


# ── Bot Control ───────────────────────────────────────────────

@app.post("/api/bot/start")
async def start_bot():
    bot.start()
    return {"status": "started"}


@app.post("/api/bot/stop")
async def stop_bot():
    bot.stop()
    return {"status": "stopped"}


# ── Serve static files for styles and scripts ─────────────────

@app.get("/style.css")
async def serve_css():
    return FileResponse(os.path.join(dashboard_dir, "style.css"))


@app.get("/app.js")
async def serve_js():
    return FileResponse(os.path.join(dashboard_dir, "app.js"))


if __name__ == "__main__":
    print("\n  ⚔️  Delta AlgoTrader — Alpha vs Omega War Room")
    print(f"  🌐  Dashboard: http://localhost:{config.SERVER_PORT}")
    print(f"  📡  API:       http://localhost:{config.SERVER_PORT}/api/status\n")
    uvicorn.run(app, host=config.SERVER_HOST, port=config.SERVER_PORT)
