# ============================================================
# AI TradePro - AI Signal Generator
# Generates BUY / SELL / HOLD signals using technical indicators
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np

from config import PERIODS
from modules.data_fetcher import resolve_symbol


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain  = delta.clip(lower=0).rolling(period, min_periods=5).mean()
    loss  = (-delta.clip(upper=0)).rolling(period, min_periods=5).mean()
    rs    = gain / (loss + 1e-10)
    return 100 - (100 / (1 + rs))


def generate_signals(symbol: str, mode: str = 'intraday') -> dict:
    """
    Generate AI Buy/Sell/Hold signal using multiple technical indicators.

    Returns dict with keys:
        signal, confidence, reasons, entry_price,
        stop_loss, target_1, target_2, indicators
    """
    sym = resolve_symbol(symbol)

    # --- choose interval/period by mode ---
    mode_map = {
        'intraday': ('5m',  '5d'),
        'swing':    ('1d',  '3mo'),
        'crypto':   ('1h',  '30d'),
        'forex':    ('1h',  '30d'),
        'options':  ('1d',  '3mo'),
    }
    interval, period = mode_map.get(mode, ('5m', '5d'))

    try:
        df = yf.download(sym, period=period, interval=interval,
                         progress=False, auto_adjust=True)

        # Fallback timeframes if insufficient intraday data or off-market hours
        if (df.empty or len(df) < 25) and mode == 'intraday':
            for fb_int, fb_per in [('15m', '1mo'), ('1h', '1mo'), ('1d', '3mo')]:
                df_fb = yf.download(sym, period=fb_per, interval=fb_int, progress=False, auto_adjust=True)
                if not df_fb.empty and len(df_fb) >= 20:
                    df = df_fb
                    break

        # Fallback to .NS for Indian stocks if still empty
        if (df.empty or len(df) < 15) and '.' not in sym and not sym.startswith('^'):
            sym_ns = f"{sym}.NS"
            df_ns = yf.download(sym_ns, period='3mo', interval='1d', progress=False, auto_adjust=True)
            if not df_ns.empty and len(df_ns) >= 15:
                df = df_ns
                sym = sym_ns

        if df.empty or len(df) < 15:
            return _default_signal(
                sym,
                f"No trading data found for '{symbol}'. Tip: For Indian stocks, add .NS (e.g., RELIANCE.NS, TATASTEEL.NS), or use ^NSEI for Nifty 50."
            )

        # Flatten multi-index if needed and drop NaN price rows
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close'])

        if df.empty or len(df) < 15:
            return _default_signal(
                sym,
                f"Insufficient valid data for '{symbol}'."
            )

        close  = df['Close'].squeeze()
        high   = df['High'].squeeze()
        low    = df['Low'].squeeze()
        volume = df['Volume'].squeeze()

        # --- Indicators ---
        rsi_series    = _rsi(close)
        ema9          = _ema(close, 9)
        ema21         = _ema(close, 21)
        macd_line     = _ema(close, 12) - _ema(close, 26)
        macd_signal   = _ema(macd_line, 9)

        # Bollinger Bands (20-period)
        bb_mid   = close.rolling(20).mean()
        bb_std   = close.rolling(20).std()
        bb_upper = bb_mid + 2 * bb_std
        bb_lower = bb_mid - 2 * bb_std

        # Volume ratio
        avg_vol    = volume.rolling(20).mean()
        vol_ratio  = (volume / (avg_vol + 1e-10)).iloc[-1]

        # Latest values
        rsi_val     = float(rsi_series.iloc[-1])
        macd_val    = float(macd_line.iloc[-1])
        macd_sig    = float(macd_signal.iloc[-1])
        ema9_val    = float(ema9.iloc[-1])
        ema21_val   = float(ema21.iloc[-1])
        bbu_val     = float(bb_upper.iloc[-1])
        bbl_val     = float(bb_lower.iloc[-1])
        price       = float(close.iloc[-1])

        # --- Scoring ---
        score   = 50
        reasons = []

        # Rule 1: RSI
        if rsi_val < 30:
            score += 20
            reasons.append(f'RSI {rsi_val:.1f} — Oversold (Bullish)')
        elif rsi_val > 70:
            score -= 20
            reasons.append(f'RSI {rsi_val:.1f} — Overbought (Bearish)')
        else:
            reasons.append(f'RSI {rsi_val:.1f} — Neutral zone')

        # Rule 2: MACD
        if macd_val > macd_sig:
            score += 15
            reasons.append('MACD above Signal line (Bullish crossover)')
        else:
            score -= 15
            reasons.append('MACD below Signal line (Bearish crossover)')

        # Rule 3: Price vs EMA21
        if price > ema21_val:
            score += 15
            reasons.append(f'Price above EMA21 ({ema21_val:.2f}) — Bullish')
        else:
            score -= 15
            reasons.append(f'Price below EMA21 ({ema21_val:.2f}) — Bearish')

        # Rule 4: EMA crossover
        if ema9_val > ema21_val:
            score += 10
            reasons.append('EMA9 > EMA21 — Short-term uptrend')
        else:
            score -= 10
            reasons.append('EMA9 < EMA21 — Short-term downtrend')

        # Rule 5: Bollinger Bands
        bb_range = bbu_val - bbl_val
        if bb_range > 0:
            bb_pct = (price - bbl_val) / bb_range
            if bb_pct < 0.2:
                score += 10
                reasons.append('Price near Lower Bollinger Band — Potential bounce')
            elif bb_pct > 0.8:
                score -= 10
                reasons.append('Price near Upper Bollinger Band — Potential reversal')

        # Rule 6: Volume confirmation
        if vol_ratio > 1.5:
            if score > 50:
                score += 5
                reasons.append(f'High volume ({vol_ratio:.1f}x avg) confirms bullish move')
            else:
                score -= 5
                reasons.append(f'High volume ({vol_ratio:.1f}x avg) confirms bearish move')

        score = max(0, min(100, score))

        # --- Signal decision ---
        if score >= 65:
            signal = 'BUY'
            sl  = round(price * 0.97, 4)
            t1  = round(price * 1.03, 4)
            t2  = round(price * 1.06, 4)
        elif score <= 35:
            signal = 'SELL'
            sl  = round(price * 1.03, 4)
            t1  = round(price * 0.97, 4)
            t2  = round(price * 0.94, 4)
        else:
            signal = 'HOLD'
            sl  = round(price * 0.97, 4)
            t1  = round(price * 1.03, 4)
            t2  = round(price * 1.06, 4)

        return {
            'symbol':           sym,
            'requested_symbol': symbol,
            'signal':           signal,
            'confidence':       int(score),
            'reasons':          reasons,
            'entry_price':      round(price, 4),
            'stop_loss':        sl,
            'target_1':         t1,
            'target_2':         t2,
            'indicators': {
                'rsi':          round(rsi_val, 2),
                'macd':         round(macd_val, 4),
                'macd_signal':  round(macd_sig, 4),
                'ema9':         round(ema9_val, 4),
                'ema21':        round(ema21_val, 4),
                'bb_upper':     round(bbu_val, 4),
                'bb_lower':     round(bbl_val, 4),
                'volume_ratio': round(float(vol_ratio), 2),
            }
        }

    except Exception as e:
        print(f"[generate_signals] Error for {symbol} ({sym}): {e}")
        return _default_signal(sym, str(e))


def _default_signal(symbol: str, reason: str) -> dict:
    return {
        'symbol':      symbol,
        'signal':      'HOLD',
        'confidence':  0,
        'reasons':     [reason],
        'entry_price': 0,
        'stop_loss':   0,
        'target_1':    0,
        'target_2':    0,
        'indicators':  {},
        'error':       reason,
    }
