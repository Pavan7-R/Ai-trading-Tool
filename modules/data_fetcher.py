# ============================================================
# AI TradePro - Data Fetcher Module
# Fetches OHLCV, live prices, crypto, forex, options & news
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime


import urllib.parse

# Common market aliases and mapping
SYMBOL_ALIASES = {
    'NIFTI': '^NSEI',
    'NIFTY': '^NSEI',
    'NIFTY50': '^NSEI',
    'NIFTY 50': '^NSEI',
    'BANKNIFTY': '^NSEBANK',
    'BANK NIFTY': '^NSEBANK',
    'FINNIFTY': 'NIFTY_FIN_SERVICE.NS',
    'SENSEX': '^BSESN',
    'TATA SIL': 'SILVERBEES.NS',
    'TATSILV': 'SILVERBEES.NS',
    'TATASILV': 'SILVERBEES.NS',
    'TATA SILVER': 'SILVERBEES.NS',
    'GOLD': 'GC=F',
    'SILVER': 'SI=F',
    'CRUDE': 'CL=F',
    'CRUDEOIL': 'CL=F',
    'CRUDE OIL': 'CL=F',
    'NATGAS': 'NG=F',
    'NATURAL GAS': 'NG=F',
    'BTC': 'BTC-USD',
    'ETH': 'ETH-USD',
    'SOL': 'SOL-USD',
    'DOW': '^DJI',
    'DJI': '^DJI',
    'SPX': '^GSPC',
    'S&P': '^GSPC',
    'SP500': '^GSPC',
    'NASDAQ': '^IXIC',
}

POPULAR_NSE_STOCKS = {
    'RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK', 'SBIN', 'BHARTIARTL',
    'ITC', 'KOTAKBANK', 'LT', 'AXISBANK', 'HINDUNILVR', 'BAJFINANCE', 'MARUTI',
    'TATASTEEL', 'TATAMOTORS', 'TATAPOWER', 'TITAN', 'WIPRO', 'SUNPHARMA',
    'ASIANPAINT', 'ADANIENT', 'ADANIPORTS', 'COALINDIA', 'NTPC', 'POWERGRID',
    'ONGC', 'JSWSTEEL', 'NESTLEIND', 'ULTRACEMCO', 'HEROMOTOCO', 'TECHM',
    'HCLTECH', 'SILVERBEES', 'GOLDBEES', 'NIFTYBEES'
}


def resolve_symbol(symbol: str) -> str:
    """Resolve user input, typos, and common aliases to valid ticker symbols."""
    if not symbol:
        return 'AAPL'
    s = urllib.parse.unquote(str(symbol)).strip().upper()
    if s in SYMBOL_ALIASES:
        return SYMBOL_ALIASES[s]
    clean = s.replace(' ', '')
    if clean in SYMBOL_ALIASES:
        return SYMBOL_ALIASES[clean]
    if clean in POPULAR_NSE_STOCKS:
        return f"{clean}.NS"
    # If no exchange suffix and has known Indian corporate prefixes
    if '.' not in s and '=' not in s and '-' not in s and not s.startswith('^'):
        if any(clean.startswith(prefix) for prefix in ['TATA', 'ADANI', 'HDFC', 'ICICI', 'BAJAJ', 'KOTAK', 'BIRLA']):
            return f"{clean}.NS"
    return clean if ' ' in s else s


def fetch_ohlcv(symbol: str, period: str = '1mo', interval: str = '1d') -> pd.DataFrame:
    """Fetch OHLCV candlestick data using yfinance with auto-resolution."""
    sym = resolve_symbol(symbol)
    try:
        df = yf.download(sym, period=period, interval=interval,
                         progress=False, auto_adjust=True)
        # If empty and symbol has no extension, try .NS
        if df.empty and '.' not in sym and not sym.startswith('^'):
            sym_ns = f"{sym}.NS"
            df = yf.download(sym_ns, period=period, interval=interval,
                             progress=False, auto_adjust=True)

        if df.empty:
            return pd.DataFrame()
        df.reset_index(inplace=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[0] if col[1] == '' else col[0] for col in df.columns]
        df.rename(columns={'Datetime': 'Date'}, inplace=True)
        df['Date'] = df['Date'].astype(str)
        return df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']].dropna()
    except Exception as e:
        print(f"[fetch_ohlcv] Error for {symbol} ({sym}): {e}")
        return pd.DataFrame()


def fetch_live_price(symbol: str) -> dict:
    """Fetch live price and basic info for a symbol with fallback."""
    sym = resolve_symbol(symbol)
    try:
        ticker = yf.Ticker(sym)
        info = {}
        try:
            info = ticker.info or {}
        except Exception:
            pass

        price = None
        try:
            fast = ticker.fast_info
            price = getattr(fast, 'last_price', None)
        except Exception:
            fast = None

        if price is None or price == 0:
            price = info.get('regularMarketPrice', 0)

        # Fallback to .NS for Indian stocks if 0
        if (price is None or price == 0) and '.' not in sym and not sym.startswith('^'):
            sym_ns = f"{sym}.NS"
            try:
                ticker_ns = yf.Ticker(sym_ns)
                fast_ns = ticker_ns.fast_info
                price_ns = getattr(fast_ns, 'last_price', None) or (ticker_ns.info or {}).get('regularMarketPrice', 0)
                if price_ns:
                    sym = sym_ns
                    ticker = ticker_ns
                    fast = fast_ns
                    price = price_ns
                    info = ticker_ns.info or {}
            except Exception:
                pass

        prev_close = None
        if fast is not None:
            try:
                prev_close = getattr(fast, 'previous_close', None)
            except Exception:
                pass
        if prev_close is None:
            prev_close = info.get('regularMarketPreviousClose', price)

        change = round(float(price or 0) - float(prev_close or 0), 4)
        change_pct = round((change / float(prev_close)) * 100, 2) if prev_close else 0
        volume_val = 0
        if fast is not None:
            try:
                volume_val = int(getattr(fast, 'three_month_average_volume', 0) or 0)
            except Exception:
                pass

        return {
            'symbol':       sym,
            'name':         info.get('longName', info.get('shortName', sym)),
            'price':        round(float(price or 0), 4),
            'change':       change,
            'change_pct':   change_pct,
            'volume':       volume_val,
            'market_cap':   info.get('marketCap', 'N/A'),
            'pe_ratio':     info.get('trailingPE', 'N/A'),
            'week_52_high': info.get('fiftyTwoWeekHigh', 'N/A'),
            'week_52_low':  info.get('fiftyTwoWeekLow', 'N/A'),
            'currency':     info.get('currency', 'USD'),
            'exchange':     info.get('exchange', 'N/A'),
        }
    except Exception as e:
        print(f"[fetch_live_price] Error for {symbol} ({sym}): {e}")
        return {'symbol': sym, 'price': 0, 'change': 0, 'change_pct': 0, 'error': str(e)}


def fetch_crypto_data(symbol: str = 'BTC-USD') -> dict:
    """Fetch cryptocurrency data."""
    return fetch_live_price(symbol)


def fetch_forex_data(pair: str = 'EURUSD=X') -> dict:
    """Fetch forex pair data."""
    return fetch_live_price(pair)


def fetch_options_chain(symbol: str) -> dict:
    """Fetch options chain (calls + puts) for nearest expiry."""
    try:
        ticker = yf.Ticker(symbol)
        expiries = ticker.options
        if not expiries:
            return {'error': 'No options data available', 'calls': [], 'puts': [], 'expiry_dates': []}

        expiry = expiries[0]
        chain = ticker.option_chain(expiry)
        current_price = fetch_live_price(symbol).get('price', 0)

        def filter_near_strikes(df, n=20):
            if df.empty:
                return []
            df = df.copy()
            df['dist'] = abs(df['strike'] - current_price)
            df = df.nsmallest(n, 'dist')
            cols = ['strike', 'lastPrice', 'bid', 'ask', 'volume', 'openInterest', 'impliedVolatility']
            existing = [c for c in cols if c in df.columns]
            return df[existing].fillna(0).round(4).to_dict('records')

        return {
            'symbol':        symbol,
            'current_price': current_price,
            'expiry_dates':  list(expiries[:5]),
            'selected_expiry': expiry,
            'calls':         filter_near_strikes(chain.calls),
            'puts':          filter_near_strikes(chain.puts),
        }
    except Exception as e:
        print(f"[fetch_options_chain] Error for {symbol}: {e}")
        return {'error': str(e), 'calls': [], 'puts': [], 'expiry_dates': []}


def fetch_market_news(symbol: str) -> list:
    """Fetch recent news for a symbol."""
    try:
        ticker = yf.Ticker(symbol)
        news = ticker.news or []
        result = []
        for item in news[:10]:
            result.append({
                'title':     item.get('title', ''),
                'link':      item.get('link', ''),
                'publisher': item.get('publisher', ''),
                'time':      item.get('providerPublishTime', ''),
            })
        return result
    except Exception as e:
        print(f"[fetch_market_news] Error for {symbol}: {e}")
        return []
