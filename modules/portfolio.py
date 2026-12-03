# ============================================================
# AI TradePro - Portfolio Tracker
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf


def get_portfolio_summary(portfolio: dict) -> dict:
    """
    Enrich portfolio positions with live prices and compute P&L.

    portfolio = {
        'AAPL': {'qty': 10, 'entry_price': 150.0, 'type': 'stock'},
        ...
    }
    """
    positions       = []
    total_invested  = 0.0
    total_current   = 0.0

    for symbol, pos in portfolio.items():
        entry  = float(pos.get('entry_price', 0))
        qty    = float(pos.get('qty', 0))
        ptype  = pos.get('type', 'stock')

        try:
            current = float(yf.Ticker(symbol).fast_info.last_price or entry)
        except Exception:
            current = entry

        invested = entry * qty
        value    = current * qty
        pnl      = value - invested
        pnl_pct  = ((current - entry) / entry * 100) if entry else 0

        total_invested += invested
        total_current  += value

        positions.append({
            'symbol':        symbol,
            'type':          ptype,
            'qty':           qty,
            'entry_price':   round(entry, 4),
            'current_price': round(current, 4),
            'invested':      round(invested, 2),
            'value':         round(value, 2),
            'pnl':           round(pnl, 2),
            'pnl_pct':       round(pnl_pct, 2),
        })

    total_pnl     = total_current - total_invested
    total_pnl_pct = ((total_pnl / total_invested) * 100) if total_invested else 0

    allocation = []
    for p in positions:
        pct = (p['value'] / total_current * 100) if total_current else 0
        allocation.append({'symbol': p['symbol'], 'pct': round(pct, 2)})

    best  = max(positions, key=lambda x: x['pnl_pct'], default=None)
    worst = min(positions, key=lambda x: x['pnl_pct'], default=None)

    return {
        'positions':           positions,
        'total_invested':      round(total_invested, 2),
        'total_current_value': round(total_current, 2),
        'total_pnl':           round(total_pnl, 2),
        'total_pnl_pct':       round(total_pnl_pct, 2),
        'allocation':          allocation,
        'best_performer':      best,
        'worst_performer':     worst,
    }


def calculate_sharpe_ratio(returns: list, risk_free_rate: float = 0.065) -> float:
    """Annualised Sharpe ratio from daily returns list."""
    import numpy as np
    arr  = np.array(returns, dtype=float)
    if len(arr) < 2:
        return 0.0
    daily_rf = risk_free_rate / 252
    excess   = arr - daily_rf
    return float((excess.mean() / (excess.std() + 1e-10)) * (252 ** 0.5))
