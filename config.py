# ============================================================
# AI TradePro - Configuration Settings
# ============================================================

FINNHUB_API_KEY = 'demo'  # Replace with your free key from finnhub.io

# ---- Watchlists ----
INDIAN_STOCKS_WATCHLIST = [
    {'symbol': '^NSEI', 'name': 'Nifty 50 Index'},
    {'symbol': '^NSEBANK', 'name': 'Bank Nifty'},
    {'symbol': 'RELIANCE.NS', 'name': 'Reliance Industries'},
    {'symbol': 'TCS.NS', 'name': 'Tata Consultancy Services'},
    {'symbol': 'HDFCBANK.NS', 'name': 'HDFC Bank'},
    {'symbol': 'INFY.NS', 'name': 'Infosys Ltd'},
    {'symbol': 'ICICIBANK.NS', 'name': 'ICICI Bank'},
    {'symbol': 'TATASTEEL.NS', 'name': 'Tata Steel'},
    {'symbol': 'SBIN.NS', 'name': 'State Bank of India'},
    {'symbol': 'BHARTIARTL.NS', 'name': 'Bharti Airtel'},
    {'symbol': 'ITC.NS', 'name': 'ITC Ltd'},
    {'symbol': 'TATAPOWER.NS', 'name': 'Tata Power'},
    {'symbol': 'SILVERBEES.NS', 'name': 'Tata/Nippon Silver ETF'},
]

GLOBAL_STOCKS_WATCHLIST = [
    {'symbol': '^GSPC', 'name': 'S&P 500 Index'},
    {'symbol': '^IXIC', 'name': 'Nasdaq Composite'},
    {'symbol': 'AAPL', 'name': 'Apple Inc.'},
    {'symbol': 'MSFT', 'name': 'Microsoft Corp.'},
    {'symbol': 'NVDA', 'name': 'NVIDIA Corp.'},
    {'symbol': 'TSLA', 'name': 'Tesla Inc.'},
    {'symbol': 'AMZN', 'name': 'Amazon.com'},
    {'symbol': 'GOOGL', 'name': 'Alphabet (Google)'},
    {'symbol': 'META', 'name': 'Meta Platforms'},
]

# Legacy compat list (Indian stocks first)
STOCK_WATCHLIST = [s['symbol'] for s in INDIAN_STOCKS_WATCHLIST] + [s['symbol'] for s in GLOBAL_STOCKS_WATCHLIST]

CRYPTO_WATCHLIST = [
    'BTC-USD', 'ETH-USD', 'BNB-USD',
    'SOL-USD', 'ADA-USD', 'XRP-USD'
]

FOREX_WATCHLIST = [
    'EURUSD=X', 'GBPUSD=X', 'USDJPY=X',
    'AUDUSD=X', 'USDCAD=X', 'USDCHF=X'
]

MF_TOP_LIST = [
    {'code': '120503', 'name': 'Mirae Asset Large Cap Fund'},
    {'code': '119598', 'name': 'Axis Bluechip Fund'},
    {'code': '125494', 'name': 'Parag Parikh Flexi Cap Fund'},
    {'code': '120505', 'name': 'Mirae Asset Emerging Bluechip'},
    {'code': '118989', 'name': 'SBI Small Cap Fund'},
    {'code': '125497', 'name': 'Canara Robeco Bluechip Equity'},
    {'code': '120828', 'name': 'HDFC Mid-Cap Opportunities'},
    {'code': '119775', 'name': 'Kotak Standard Multicap Fund'},
]

# ---- Risk Settings ----
MAX_RISK_PER_TRADE = 2.0   # percent of capital
STOP_LOSS_DEFAULT  = 5.0   # percent below entry
TARGET_MULTIPLIER  = 2.0   # Risk:Reward target ratio

# ---- Trading Modes ----
TRADING_MODES = ['intraday', 'swing', 'mf', 'crypto', 'forex', 'options']

INTERVALS = {
    'intraday': ['1m', '5m', '15m', '30m', '1h'],
    'swing':    ['1d', '1wk'],
    'crypto':   ['5m', '15m', '1h', '1d'],
    'forex':    ['5m', '15m', '1h', '1d'],
}

PERIODS = {
    '1m':  '1d',
    '5m':  '5d',
    '15m': '10d',
    '30m': '15d',
    '1h':  '30d',
    '1d':  '1y',
    '1wk': '5y',
}
