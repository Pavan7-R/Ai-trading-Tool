# ============================================================
# AI TradePro - Chart & Harmonic Pattern Detector
# Based on "Trade Chart Patterns Like The Pros" by Suri Duddella
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np

from modules.data_fetcher import resolve_symbol


def _find_extrema(series: pd.Series, order: int = 5):
    """Find local minima and maxima indices."""
    highs_idx = []
    lows_idx = []
    vals = series.values
    n = len(vals)
    for i in range(order, n - order):
        window = vals[i - order : i + order + 1]
        if vals[i] == max(window):
            highs_idx.append(i)
        elif vals[i] == min(window):
            lows_idx.append(i)
    return highs_idx, lows_idx


def detect_patterns(symbol: str, period: str = '6mo') -> dict:
    """
    Detect chart patterns, harmonic patterns, Fibonacci retracements,
    and Floor/FibZone pivots using rules from Suri Duddella's book.
    """
    sym = resolve_symbol(symbol)
    try:
        df = yf.download(sym, period=period, interval='1d',
                         progress=False, auto_adjust=True)
        # Fallback to .NS for Indian stocks if needed
        if df.empty and '.' not in sym and not sym.startswith('^'):
            sym_ns = f"{sym}.NS"
            df_ns = yf.download(sym_ns, period=period, interval='1d', progress=False, auto_adjust=True)
            if not df_ns.empty:
                df = df_ns
                sym = sym_ns

        if df.empty or len(df) < 15:
            return {
                'symbol': sym,
                'patterns': [],
                'book_patterns': [],
                'fibonacci': {},
                'pivots': {},
                'donchian': {},
                'support_levels': [],
                'resistance_levels': [],
                'trend': 'Unknown',
                'error': f"Insufficient data for '{symbol}'"
            }

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close', 'High', 'Low', 'Open'])
        if len(df) < 15:
            return {
                'symbol': sym,
                'patterns': [],
                'book_patterns': [],
                'fibonacci': {},
                'pivots': {},
                'donchian': {},
                'support_levels': [],
                'resistance_levels': [],
                'trend': 'Unknown',
                'error': f"Insufficient valid data for '{symbol}'"
            }

        close  = df['Close'].squeeze()
        high   = df['High'].squeeze()
        low    = df['Low'].squeeze()
        open_p = df['Open'].squeeze()

        patterns = []
        book_patterns = []

        # ── 1. Golden Cross / Death Cross ──
        if len(close) >= 200:
            sma50  = close.rolling(50).mean()
            sma200 = close.rolling(200).mean()
            if (sma50.iloc[-5] < sma200.iloc[-5]) and (sma50.iloc[-1] > sma200.iloc[-1]):
                patterns.append({'name': 'Golden Cross', 'type': 'bullish',
                                  'description': '50-SMA crossed above 200-SMA — strong bullish trend signal',
                                  'strength': 'Strong'})
            elif (sma50.iloc[-5] > sma200.iloc[-5]) and (sma50.iloc[-1] < sma200.iloc[-1]):
                patterns.append({'name': 'Death Cross', 'type': 'bearish',
                                  'description': '50-SMA crossed below 200-SMA — strong bearish trend signal',
                                  'strength': 'Strong'})

        # ── 2. Candlestick Engulfing (Ch 1.2) ──
        if len(close) >= 2:
            prev_open, prev_close_v = float(open_p.iloc[-2]), float(close.iloc[-2])
            curr_open, curr_close_v = float(open_p.iloc[-1]), float(close.iloc[-1])
            if (prev_close_v < prev_open and curr_close_v > curr_open and
                    curr_close_v > prev_open and curr_open < prev_close_v):
                patterns.append({'name': 'Bullish Engulfing', 'type': 'bullish',
                                  'description': 'Latest green candle fully engulfs previous red candle',
                                  'strength': 'Moderate'})
            elif (prev_close_v > prev_open and curr_close_v < curr_open and
                      curr_close_v < prev_open and curr_open > prev_close_v):
                patterns.append({'name': 'Bearish Engulfing', 'type': 'bearish',
                                  'description': 'Latest red candle fully engulfs previous green candle',
                                  'strength': 'Moderate'})

        # ── 3. Bar Groups (Suri Duddella Ch 2) ──
        if len(df) >= 7:
            daily_ranges = (high - low).tail(7)
            latest_range = float(daily_ranges.iloc[-1])
            # NR7 (Narrow Range 7 - Ch 2.5)
            if latest_range <= float(daily_ranges.min()):
                book_patterns.append({
                    'name': 'NR7 (Narrow Range 7)',
                    'chapter': 'Ch 2.5: Bar Groups',
                    'type': 'breakout',
                    'description': 'Narrowest range in 7 days — volatility contraction indicates imminent explosive breakout.',
                    'signal': 'WATCH'
                })
            # WR7 (Wide Range 7 - Ch 2.6)
            elif latest_range >= float(daily_ranges.max()):
                book_patterns.append({
                    'name': 'WR7 (Wide Range 7)',
                    'chapter': 'Ch 2.6: Bar Groups',
                    'type': 'momentum',
                    'description': 'Widest daily range in 7 days — high momentum expansion bar or potential climax.',
                    'signal': 'MOMENTUM'
                })

            # Inside Day / Outside Day (Ch 2.5/2.6)
            h_curr, l_curr = float(high.iloc[-1]), float(low.iloc[-1])
            h_prev, l_prev = float(high.iloc[-2]), float(low.iloc[-2])
            if h_curr < h_prev and l_curr > l_prev:
                book_patterns.append({
                    'name': 'Inside Day',
                    'chapter': 'Ch 2.5: Bar Groups',
                    'type': 'consolidation',
                    'description': 'Price is trading strictly inside previous day range — consolidation before trend continuation.',
                    'signal': 'CONSOLIDATION'
                })
            elif h_curr > h_prev and l_curr < l_prev:
                book_patterns.append({
                    'name': 'Outside Day',
                    'chapter': 'Ch 2.6: Bar Groups',
                    'type': 'reversal',
                    'description': 'Price made a higher high and lower low than previous day — volatility expansion.',
                    'signal': 'VOLATILE'
                })

        # ── 4. Donchian Channels (Suri Duddella Ch 7.2) ──
        donchian = {}
        if len(close) >= 20:
            donchian_high = float(high.tail(20).max())
            donchian_low  = float(low.tail(20).min())
            donchian_mid  = round((donchian_high + donchian_low) / 2.0, 2)
            curr_p = float(close.iloc[-1])
            donchian = {
                'upper': round(donchian_high, 2),
                'lower': round(donchian_low, 2),
                'mid':   donchian_mid,
                'status': 'Inside Channel'
            }
            if curr_p >= donchian_high * 0.995:
                donchian['status'] = 'Upper Channel Breakout'
                book_patterns.append({
                    'name': 'Donchian Breakout',
                    'chapter': 'Ch 7.2: Channels',
                    'type': 'bullish',
                    'description': f'Price testing 20-period upper channel ({donchian_high:.2f}) — bullish breakout momentum.',
                    'signal': 'BUY'
                })
            elif curr_p <= donchian_low * 1.005:
                donchian['status'] = 'Lower Channel Breakdown'
                book_patterns.append({
                    'name': 'Donchian Breakdown',
                    'chapter': 'Ch 7.2: Channels',
                    'type': 'bearish',
                    'description': f'Price testing 20-period lower channel ({donchian_low:.2f}) — bearish breakdown pressure.',
                    'signal': 'SELL'
                })

        # ── 5. Floor & FibZone Pivots (Suri Duddella Ch 3) ──
        pivots = {}
        if len(df) >= 2:
            prev_h = float(high.iloc[-2])
            prev_l = float(low.iloc[-2])
            prev_c = float(close.iloc[-2])
            diff = prev_h - prev_l

            pp = (prev_h + prev_l + prev_c) / 3.0
            r1 = 2.0 * pp - prev_l
            s1 = 2.0 * pp - prev_h
            r2 = pp + diff
            s2 = pp - diff
            r3 = prev_h + 2.0 * (pp - prev_l)
            s3 = prev_l - 2.0 * (prev_h - pp)

            # FibZone Pivots (Ch 3.4)
            fib_r2 = pp + 0.618 * diff
            fib_r1 = pp + 0.382 * diff
            fib_s1 = pp - 0.382 * diff
            fib_s2 = pp - 0.618 * diff

            pivots = {
                'floor': {
                    'PP': round(pp, 2),
                    'R1': round(r1, 2), 'S1': round(s1, 2),
                    'R2': round(r2, 2), 'S2': round(s2, 2),
                    'R3': round(r3, 2), 'S3': round(s3, 2),
                },
                'fibzone': {
                    'PP': round(pp, 2),
                    'Fib_R2': round(fib_r2, 2), 'Fib_R1': round(fib_r1, 2),
                    'Fib_S1': round(fib_s1, 2), 'Fib_S2': round(fib_s2, 2)
                }
            }

        # ── 6. Fibonacci Retracement Levels & Golden Pocket (Ch 4) ──
        fibonacci = {}
        window_size = min(90, len(df))
        swing_high = float(high.tail(window_size).max())
        swing_low  = float(low.tail(window_size).min())
        fib_range  = swing_high - swing_low
        curr_price = float(close.iloc[-1])

        if fib_range > 0:
            fib_levels = {
                '0.0% (Low)':      round(swing_low, 2),
                '23.6%':           round(swing_low + 0.236 * fib_range, 2),
                '38.2%':           round(swing_low + 0.382 * fib_range, 2),
                '50.0% (Mid)':     round(swing_low + 0.500 * fib_range, 2),
                '61.8% (Golden)':  round(swing_low + 0.618 * fib_range, 2),
                '78.6%':           round(swing_low + 0.786 * fib_range, 2),
                '100.0% (High)':   round(swing_high, 2),
                '127.2% (Ext)':    round(swing_high + 0.272 * fib_range, 2),
                '161.8% (Ext)':    round(swing_high + 0.618 * fib_range, 2),
            }

            golden_min = swing_low + 0.500 * fib_range
            golden_max = swing_low + 0.618 * fib_range
            zone = 'Neutral Area'
            if golden_min <= curr_price <= golden_max:
                zone = 'Golden Pocket (50%-61.8%) Reversal Zone'
                book_patterns.append({
                    'name': 'Fibonacci Golden Pocket',
                    'chapter': 'Ch 4.1: Fibonacci Trading',
                    'type': 'bullish',
                    'description': f'Price is resting inside the 50%-61.8% Fibonacci Golden Pocket ({golden_min:.2f} - {golden_max:.2f}) — prime institutional reversal area.',
                    'signal': 'ACCUMULATE'
                })
            elif curr_price >= swing_high:
                zone = 'Fibonacci Extension Territory (> 100%)'
            elif curr_price <= swing_low:
                zone = 'Below Prior Swing Low (< 0%)'

            fibonacci = {
                'swing_high': round(swing_high, 2),
                'swing_low':  round(swing_low, 2),
                'levels':     fib_levels,
                'current_zone': zone,
            }

        # ── 7. Harmonic Patterns (Ch 5: Gartley, Bat, Butterfly, Crab, ABC) ──
        if len(close) >= 40:
            h_idx, l_idx = _find_extrema(close, order=4)
            # Combine and sort pivots
            all_pivots = []
            for i in h_idx:
                all_pivots.append((i, float(close.iloc[i]), 'H'))
            for i in l_idx:
                all_pivots.append((i, float(close.iloc[i]), 'L'))
            all_pivots.sort(key=lambda x: x[0])

            # Filter alternating pivots
            clean_pivots = []
            for p in all_pivots:
                if not clean_pivots or clean_pivots[-1][2] != p[2]:
                    clean_pivots.append(p)

            if len(clean_pivots) >= 5:
                X, A, B, C, D = [p[1] for p in clean_pivots[-5:]]
                xa = abs(A - X)
                ab = abs(B - A)
                bc = abs(C - B)
                cd = abs(D - C)
                xd = abs(D - X)

                if xa > 0 and ab > 0 and bc > 0:
                    ab_xa = ab / xa
                    xd_xa = xd / xa
                    cd_bc = cd / bc

                    # Gartley (B ~ 0.618, D ~ 0.786)
                    if 0.55 <= ab_xa <= 0.68 and 0.72 <= xd_xa <= 0.85:
                        p_type = 'bullish' if D < C else 'bearish'
                        book_patterns.append({
                            'name': f"{p_type.capitalize()} Gartley Harmonic",
                            'chapter': 'Ch 5.2: Harmonic Patterns',
                            'type': p_type,
                            'description': f"Gartley pattern completed at D ({D:.2f}). B/XA: {ab_xa:.2f} (ideal 0.618), D/XA: {xd_xa:.2f} (ideal 0.786). Potential Reversal Zone (PRZ) active.",
                            'signal': 'REVERSAL'
                        })
                    # Bat (B ~ 0.382-0.500, D ~ 0.886)
                    elif 0.35 <= ab_xa <= 0.52 and 0.82 <= xd_xa <= 0.95:
                        p_type = 'bullish' if D < C else 'bearish'
                        book_patterns.append({
                            'name': f"{p_type.capitalize()} Bat Harmonic",
                            'chapter': 'Ch 5.3: Harmonic Patterns',
                            'type': p_type,
                            'description': f"Bat pattern identified at D ({D:.2f}). D/XA: {xd_xa:.2f} (ideal 0.886 PRZ).",
                            'signal': 'REVERSAL'
                        })
                    # Butterfly (B ~ 0.786, D ~ 1.27-1.618)
                    elif 0.72 <= ab_xa <= 0.85 and 1.20 <= xd_xa <= 1.65:
                        p_type = 'bullish' if D < C else 'bearish'
                        book_patterns.append({
                            'name': f"{p_type.capitalize()} Butterfly Harmonic",
                            'chapter': 'Ch 5.4: Harmonic Patterns',
                            'type': p_type,
                            'description': f"Butterfly pattern completion at D ({D:.2f}). Extension D/XA: {xd_xa:.2f} (PRZ 1.272-1.618).",
                            'signal': 'REVERSAL'
                        })
                    # Crab (D ~ 1.618 extension)
                    elif 0.35 <= ab_xa <= 0.65 and 1.50 <= xd_xa <= 1.75:
                        p_type = 'bullish' if D < C else 'bearish'
                        book_patterns.append({
                            'name': f"{p_type.capitalize()} Crab Harmonic",
                            'chapter': 'Ch 5.5: Harmonic Patterns',
                            'type': p_type,
                            'description': f"Crab pattern extreme extension at D ({D:.2f}) with D/XA ratio {xd_xa:.2f}.",
                            'signal': 'REVERSAL'
                        })

        # ── 8. Double Bottom / Double Top ──
        window = close.tail(60)
        lows60  = low.tail(60)
        highs60 = high.tail(60)

        min_val = float(lows60.min())
        second_lows = lows60[(lows60 >= min_val * 0.985) & (lows60 <= min_val * 1.015)]
        if len(second_lows) >= 2:
            patterns.append({'name': 'Double Bottom', 'type': 'bullish',
                              'description': f'Two similar swing lows near {min_val:.2f} — classic reversal base',
                              'strength': 'Moderate'})

        max_val = float(highs60.max())
        second_highs = highs60[(highs60 >= max_val * 0.985) & (highs60 <= max_val * 1.015)]
        if len(second_highs) >= 2:
            patterns.append({'name': 'Double Top', 'type': 'bearish',
                              'description': f'Two similar swing highs near {max_val:.2f} — distribution reversal signal',
                              'strength': 'Moderate'})

        # ── 9. Support & Resistance levels ──
        prices = close.values
        support_levels    = []
        resistance_levels = []
        tolerance = 0.015
        for i in range(2, len(prices) - 2):
            p = prices[i]
            if prices[i] < prices[i-1] and prices[i] < prices[i+1]:
                if not any(abs(p - s) / p < tolerance for s in support_levels):
                    support_levels.append(round(float(p), 2))
            if prices[i] > prices[i-1] and prices[i] > prices[i+1]:
                if not any(abs(p - r) / p < tolerance for r in resistance_levels):
                    resistance_levels.append(round(float(p), 2))

        support_levels    = sorted(support_levels)[-5:]
        resistance_levels = sorted(resistance_levels)[-5:]

        # ── 10. Trend ──
        last_price = float(close.iloc[-1])
        sma50 = close.rolling(50).mean()
        sma50_last = float(sma50.iloc[-1]) if not pd.isna(sma50.iloc[-1]) else last_price
        trend = 'Uptrend' if last_price > sma50_last else 'Downtrend'

        return {
            'symbol':            sym,
            'patterns':          patterns,
            'book_patterns':     book_patterns,
            'fibonacci':         fibonacci,
            'pivots':            pivots,
            'donchian':          donchian,
            'support_levels':    support_levels,
            'resistance_levels': resistance_levels,
            'trend':             trend,
        }

    except Exception as e:
        print(f"[detect_patterns] Error for {symbol} ({sym}): {e}")
        return {
            'symbol': sym,
            'patterns': [],
            'book_patterns': [],
            'fibonacci': {},
            'pivots': {},
            'donchian': {},
            'support_levels': [],
            'resistance_levels': [],
            'trend': 'Unknown',
            'error': str(e)
        }
