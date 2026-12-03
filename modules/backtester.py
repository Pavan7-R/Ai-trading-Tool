# ============================================================
# AI TradePro - Quantitative Strategy Backtester
# Inspired by tradermonty/claude-trading-skills (backtest-expert)
# Tests systematic trading strategy on historical data with friction & slippage
# ============================================================
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
from modules.data_fetcher import resolve_symbol


def run_strategy_backtest(symbol: str, period: str = '6mo') -> dict:
    """
    Runs a zero-discretion quantitative backtest on historical OHLCV data.
    Models Indian market execution friction (0.05% slippage + brokerage/STT).
    
    Returns:
        total_trades, win_rate, profit_factor, total_return_pct,
        benchmark_return_pct, max_drawdown_pct, sharpe_ratio, expectancy,
        trades_history, robustness_verdict
    """
    sym = resolve_symbol(symbol)

    try:
        df = yf.download(sym, period=period, interval='1d', progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close', 'High', 'Low'])

        if df.empty or len(df) < 25:
            # Fallback to 1y if 6mo is too short
            df = yf.download(sym, period='1y', interval='1d', progress=False, auto_adjust=True)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=['Close', 'High', 'Low'])

        if df.empty or len(df) < 20:
            return {
                'symbol': sym,
                'period': period,
                'error': f"Insufficient historical data for backtesting {symbol}.",
                'total_trades': 0,
                'win_rate': 0.0,
                'profit_factor': 0.0,
                'total_return_pct': 0.0,
                'benchmark_return_pct': 0.0,
                'max_drawdown_pct': 0.0,
                'sharpe_ratio': 0.0,
                'expectancy': 0.0,
                'trades_history': [],
                'robustness_verdict': "Insufficient Data"
            }

        close = df['Close']
        high = df['High']
        low = df['Low']

        # Technical signals for backtesting
        ema9 = close.ewm(span=9, adjust=False).mean()
        ema21 = close.ewm(span=21, adjust=False).mean()

        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14, min_periods=5).mean()
        loss = (-delta.clip(upper=0)).rolling(14, min_periods=5).mean()
        rs = gain / (loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))

        # Friction cost per side (0.05% for Indian equities)
        friction_pct = 0.0005

        trades = []
        in_trade = False
        entry_price = 0.0
        entry_date = None
        stop_loss = 0.0
        target = 0.0

        for i in range(21, len(df)):
            curr_date = df.index[i].strftime('%Y-%m-%d') if hasattr(df.index[i], 'strftime') else str(df.index[i])
            curr_close = float(close.iloc[i])
            curr_high = float(high.iloc[i])
            curr_low = float(low.iloc[i])

            if not in_trade:
                # Systematic Entry Condition: EMA9 crosses above EMA21 and RSI > 40
                prev_ema9 = float(ema9.iloc[i-1])
                prev_ema21 = float(ema21.iloc[i-1])
                curr_ema9_val = float(ema9.iloc[i])
                curr_ema21_val = float(ema21.iloc[i])
                curr_rsi = float(rsi.iloc[i]) if not np.isnan(rsi.iloc[i]) else 50.0

                if prev_ema9 <= prev_ema21 and curr_ema9_val > curr_ema21_val and curr_rsi > 40:
                    in_trade = True
                    entry_price = curr_close * (1 + friction_pct)  # Slippage on entry
                    entry_date = curr_date
                    stop_loss = entry_price * 0.97  # 3% Stop Loss
                    target = entry_price * 1.05     # 5% Target (1 : 1.67 R:R)
            else:
                # Check for Exit (Target hit or Stop Loss hit or Trend reversal)
                exit_price = None
                exit_reason = None

                if curr_high >= target:
                    exit_price = target * (1 - friction_pct)
                    exit_reason = "Target Hit (+5%)"
                elif curr_low <= stop_loss:
                    exit_price = stop_loss * (1 - friction_pct)
                    exit_reason = "Stop Loss (-3%)"
                elif float(ema9.iloc[i]) < float(ema21.iloc[i]):
                    exit_price = curr_close * (1 - friction_pct)
                    exit_reason = "EMA Bearish Exit"

                if exit_price is not None:
                    pnl_pct = round(((exit_price - entry_price) / entry_price) * 100, 2)
                    trades.append({
                        'entry_date': entry_date,
                        'exit_date': curr_date,
                        'entry_price': round(entry_price, 2),
                        'exit_price': round(exit_price, 2),
                        'pnl_pct': pnl_pct,
                        'result': 'WIN' if pnl_pct > 0 else 'LOSS',
                        'exit_reason': exit_reason
                    })
                    in_trade = False

        # If still in trade at the end of data, close at last price
        if in_trade:
            last_close = float(close.iloc[-1]) * (1 - friction_pct)
            pnl_pct = round(((last_close - entry_price) / entry_price) * 100, 2)
            trades.append({
                'entry_date': entry_date,
                'exit_date': df.index[-1].strftime('%Y-%m-%d') if hasattr(df.index[-1], 'strftime') else str(df.index[-1]),
                'entry_price': round(entry_price, 2),
                'exit_price': round(last_close, 2),
                'pnl_pct': pnl_pct,
                'result': 'WIN' if pnl_pct > 0 else 'LOSS',
                'exit_reason': "Open Position (Mark to Market)"
            })

        # Calculate performance statistics
        total_trades = len(trades)
        if total_trades > 0:
            wins = [t for t in trades if t['pnl_pct'] > 0]
            losses = [t for t in trades if t['pnl_pct'] <= 0]
            win_rate = round((len(wins) / total_trades) * 100, 1)

            gross_profit = sum(t['pnl_pct'] for t in wins)
            gross_loss = abs(sum(t['pnl_pct'] for t in losses))
            profit_factor = round(gross_profit / (gross_loss + 1e-10), 2) if gross_loss > 0 else (round(gross_profit, 2) if gross_profit > 0 else 1.0)

            # Cumulative returns
            cum_returns = [1.0]
            for t in trades:
                cum_returns.append(cum_returns[-1] * (1 + t['pnl_pct'] / 100.0))
            total_return_pct = round((cum_returns[-1] - 1.0) * 100, 2)

            # Max Drawdown
            peaks = np.maximum.accumulate(cum_returns)
            drawdowns = (np.array(cum_returns) - peaks) / peaks
            max_drawdown_pct = round(abs(float(np.min(drawdowns))) * 100, 2)

            # Expectancy
            expectancy = round(float(np.mean([t['pnl_pct'] for t in trades])), 2)

            # Sharpe Ratio estimation (assuming risk-free 5% annual)
            trade_pnls = [t['pnl_pct'] for t in trades]
            pnl_std = np.std(trade_pnls)
            sharpe_ratio = round((np.mean(trade_pnls) / (pnl_std + 1e-10)) * np.sqrt(252 / max(1, total_trades)), 2)
        else:
            win_rate = 0.0
            profit_factor = 1.0
            total_return_pct = 0.0
            max_drawdown_pct = 0.0
            expectancy = 0.0
            sharpe_ratio = 0.0

        # Benchmark Return (Buy & Hold)
        first_price = float(close.iloc[0])
        last_price = float(close.iloc[-1])
        benchmark_return_pct = round(((last_price - first_price) / first_price) * 100, 2)

        # Robustness Verdict based on claude-trading-skills criteria
        if profit_factor >= 1.6 and win_rate >= 50 and max_drawdown_pct <= 15:
            robustness_verdict = "Strong Edge (Robust Strategy)"
            verdict_color = "#089981"
        elif profit_factor >= 1.2 and win_rate >= 40:
            robustness_verdict = "Moderate Edge (Viable with Strict Risk)"
            verdict_color = "#26a69a"
        else:
            robustness_verdict = "Low Edge (Needs Filter Tuning)"
            verdict_color = "#f23645"

        return {
            'symbol': sym,
            'period': period,
            'total_trades': total_trades,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_return_pct': total_return_pct,
            'benchmark_return_pct': benchmark_return_pct,
            'alpha_pct': round(total_return_pct - benchmark_return_pct, 2),
            'max_drawdown_pct': max_drawdown_pct,
            'sharpe_ratio': sharpe_ratio,
            'expectancy': expectancy,
            'robustness_verdict': robustness_verdict,
            'verdict_color': verdict_color,
            'trades_history': trades[-10:],  # Return last 10 trades for inspection
            'friction_applied': "0.05% per side (STT, Slippage, Exchange fees)"
        }
    except Exception as e:
        print(f"[run_strategy_backtest] Error: {e}")
        return {
            'symbol': sym,
            'period': period,
            'error': str(e),
            'total_trades': 0,
            'win_rate': 0.0,
            'profit_factor': 0.0,
            'total_return_pct': 0.0,
            'benchmark_return_pct': 0.0,
            'max_drawdown_pct': 0.0,
            'sharpe_ratio': 0.0,
            'expectancy': 0.0,
            'trades_history': [],
            'robustness_verdict': "Error during backtest"
        }
