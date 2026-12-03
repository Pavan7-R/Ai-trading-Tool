# ============================================================
# AI TradePro - Risk Manager
# Position sizing, R:R, Kelly Criterion, VaR
# ============================================================
import numpy as np


def calculate_position_size(capital: float, risk_pct: float,
                             entry: float, stop_loss: float) -> dict:
    """Fixed-fraction position sizing."""
    try:
        risk_amount = capital * (risk_pct / 100)
        per_share_risk = abs(entry - stop_loss)
        if per_share_risk == 0:
            return {'error': 'Entry and stop-loss cannot be equal'}
        shares = int(risk_amount / per_share_risk)
        position_value = shares * entry
        return {
            'risk_amount':      round(risk_amount, 2),
            'shares':           shares,
            'position_value':   round(position_value, 2),
            'per_share_risk':   round(per_share_risk, 4),
            'risk_pct_actual':  round(risk_pct, 2),
        }
    except Exception as e:
        return {'error': str(e)}


def calculate_risk_reward(entry: float, stop_loss: float, target: float) -> dict:
    """Calculate Risk:Reward ratio."""
    try:
        risk   = abs(entry - stop_loss)
        reward = abs(target - entry)
        rr     = round(reward / risk, 2) if risk else 0
        return {
            'risk':        round(risk, 4),
            'reward':      round(reward, 4),
            'rr_ratio':    rr,
            'is_good_trade': rr >= 1.5,
            'rating':      'Excellent' if rr >= 2 else ('Good' if rr >= 1.5 else 'Poor'),
        }
    except Exception as e:
        return {'error': str(e)}


def calculate_kelly_criterion(win_rate: float,
                               avg_win: float, avg_loss: float) -> dict:
    """Kelly Criterion position sizing."""
    try:
        if avg_loss == 0:
            return {'error': 'avg_loss cannot be zero'}
        R      = avg_win / avg_loss
        W      = win_rate / 100.0
        kelly  = W - (1 - W) / R
        kelly  = max(0, min(kelly, 0.25))          # cap at 25%
        half_k = kelly / 2
        return {
            'kelly_pct':            round(kelly * 100, 2),
            'half_kelly_pct':       round(half_k * 100, 2),
            'recommended_risk_pct': round(half_k * 100, 2),
            'interpretation':       (
                f"Full Kelly: {kelly*100:.1f}% of capital. "
                f"Safer Half-Kelly: {half_k*100:.1f}% recommended."
            ),
        }
    except Exception as e:
        return {'error': str(e)}


def calculate_var(returns: list, confidence: float = 0.95) -> dict:
    """Historical Value at Risk at given confidence level."""
    try:
        arr = np.array(returns, dtype=float)
        var_pct = float(np.percentile(arr, (1 - confidence) * 100))
        return {
            'var_pct':               round(var_pct * 100, 2),
            'var_amount_per_lakh':   round(abs(var_pct) * 100000, 2),
            'confidence':            confidence,
            'interpretation':        (
                f"At {confidence*100:.0f}% confidence, max daily loss is "
                f"{abs(var_pct)*100:.2f}% (₹{abs(var_pct)*100000:.0f} per ₹1L invested)."
            ),
        }
    except Exception as e:
        return {'error': str(e)}


def full_risk_analysis(capital: float, entry: float,
                        stop_loss: float, target: float,
                        risk_pct: float = 2.0) -> dict:
    """Combine all risk metrics."""
    pos  = calculate_position_size(capital, risk_pct, entry, stop_loss)
    rr   = calculate_risk_reward(entry, stop_loss, target)
    result = {**pos, **rr}
    result['capital']   = capital
    result['entry']     = entry
    result['stop_loss'] = stop_loss
    result['target']    = target
    result['risk_pct']  = risk_pct
    return result
