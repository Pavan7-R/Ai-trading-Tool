# ============================================================
# AI TradePro - Main Flask Application
# ============================================================
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from datetime import datetime, timezone
import traceback

from config import (STOCK_WATCHLIST, INDIAN_STOCKS_WATCHLIST,
                    GLOBAL_STOCKS_WATCHLIST, CRYPTO_WATCHLIST,
                    FOREX_WATCHLIST, MF_TOP_LIST)

from modules.data_fetcher  import (fetch_ohlcv, fetch_live_price,
                                    fetch_options_chain, fetch_market_news)
from modules.ai_signals    import generate_signals
from modules.ml_predictor  import predict_next_day
from modules.sentiment     import analyze_news_sentiment
from modules.risk_manager  import full_risk_analysis
from modules.patterns      import detect_patterns
from modules.portfolio     import get_portfolio_summary
from modules.mutual_funds  import (search_mf, fetch_mf_nav,
                                    analyze_mf_performance,
                                    calculate_sip_returns)
from modules.market_regime import get_market_regime, get_sector_rotation
from modules.agent_debate  import run_agent_debate
from modules.backtester    import run_strategy_backtest
from modules.paper_trading import (get_paper_portfolio_status, execute_paper_trade,
                                   close_paper_trade, auto_scan_and_execute,
                                   reset_paper_trading)

app = Flask(__name__)
CORS(app)

# In-memory portfolio store
portfolio: dict = {}


# ── Helpers ────────────────────────────────────────────────
def err(msg: str, code: int = 500):
    return jsonify({'error': str(msg)}), code


# ── Frontend ───────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')


# ── Live Quote ─────────────────────────────────────────────
@app.route('/api/quote/<symbol>')
def quote(symbol):
    try:
        return jsonify(fetch_live_price(symbol))
    except Exception as e:
        return err(e)


# ── OHLCV Chart Data ───────────────────────────────────────
@app.route('/api/chart/<symbol>')
def chart(symbol):
    try:
        from modules.data_fetcher import resolve_symbol
        sym = resolve_symbol(symbol)
        period   = request.args.get('period',   '1mo')
        interval = request.args.get('interval', '1d')
        df = fetch_ohlcv(sym, period=period, interval=interval)
        if df.empty:
            df = fetch_ohlcv(sym, period='3mo', interval='1d')
        if df.empty:
            return err(f"No chart data found for '{symbol}'", 404)
        return jsonify({
            'symbol':   sym,
            'interval': interval,
            'dates':    df['Date'].tolist(),
            'open':     df['Open'].round(4).tolist(),
            'high':     df['High'].round(4).tolist(),
            'low':      df['Low'].round(4).tolist(),
            'close':    df['Close'].round(4).tolist(),
            'volume':   df['Volume'].astype(int).tolist(),
        })
    except Exception as e:
        traceback.print_exc()
        return err(e)


# ── AI Signals ─────────────────────────────────────────────
@app.route('/api/signals/<symbol>')
def signals(symbol):
    try:
        mode = request.args.get('mode', 'intraday')
        return jsonify(generate_signals(symbol, mode=mode))
    except Exception as e:
        return err(e)


# ── ML Prediction ──────────────────────────────────────────
@app.route('/api/predict/<symbol>')
def predict(symbol):
    try:
        return jsonify(predict_next_day(symbol))
    except Exception as e:
        return err(e)


# ── Sentiment ──────────────────────────────────────────────
@app.route('/api/sentiment/<symbol>')
def sentiment(symbol):
    try:
        return jsonify(analyze_news_sentiment(symbol))
    except Exception as e:
        return err(e)


# ── Risk Calculator ────────────────────────────────────────
@app.route('/api/risk')
def risk():
    try:
        capital   = float(request.args.get('capital',  100000))
        entry     = float(request.args.get('entry',    100))
        sl        = float(request.args.get('sl',       95))
        target    = float(request.args.get('target',   110))
        risk_pct  = float(request.args.get('risk_pct', 2))
        return jsonify(full_risk_analysis(capital, entry, sl, target, risk_pct))
    except Exception as e:
        return err(e)


# ── Chart & Harmonic Patterns ──────────────────────────────
@app.route('/api/patterns/<symbol>')
def patterns(symbol):
    try:
        return jsonify(detect_patterns(symbol))
    except Exception as e:
        return err(e)


# ── Trading Book Skill Knowledge API ───────────────────────
BOOK_SKILL_DATA = {
    "Fibonacci": {
        "title": "Fibonacci Trading & Symmetry",
        "chapter": "Chapter 4",
        "description": "Retracements (0.236, 0.382, 0.500, 0.618 Golden Pocket, 0.786) and Extensions (1.272, 1.618) to pinpoint high-probability reversal clusters.",
        "typical_timeframe": "1-day to 1-week",
        "rules": "Golden Pocket between 50% and 61.8% is the highest probability institutional entry zone."
    },
    "Harmonic": {
        "title": "Harmonic Patterns (Gartley, Bat, Butterfly, Crab)",
        "chapter": "Chapter 5",
        "description": "Geometric price formations using precise Fibonacci ratios (M and W structures) to locate Potential Reversal Zones (PRZ).",
        "typical_timeframe": "1-hour to daily",
        "rules": "Enter on completion at Point D with stop-loss beyond PRZ and targets at 0.382 / 0.618 retracement of AD leg."
    },
    "Pivots": {
        "title": "Floor & FibZone Pivots",
        "chapter": "Chapter 3",
        "description": "Mathematical support/resistance levels derived from previous session's High, Low, and Close, augmented with Suri Duddella's FibZone ratios.",
        "typical_timeframe": "Intraday to daily",
        "rules": "Price above Pivot Point (PP) favors bullish intraday bias; price below PP favors shorting towards S1/S2."
    },
    "Bar Groups": {
        "title": "Bar Groups (NR7, WR7, Inside/Outside Days)",
        "chapter": "Chapter 2",
        "description": "Multi-bar volatility setups. NR7 (Narrowest range in 7 days) indicates explosive volatility contraction preceding major trends.",
        "typical_timeframe": "Daily",
        "rules": "Place buy stop above NR7 high and sell stop below NR7 low. Ride the volatility explosion."
    },
    "Channels": {
        "title": "Donchian & Regression Channels",
        "chapter": "Chapter 7",
        "description": "Envelope boundaries defining the highest high and lowest low over N periods. Tests of channel boundaries signal breakout or mean-reversion.",
        "typical_timeframe": "Daily",
        "rules": "Close above 20-day Donchian upper line confirms breakout momentum."
    },
    "Geometric": {
        "title": "Triangles, Flags & Wedges",
        "chapter": "Chapter 6",
        "description": "Converging and parallel trendline chart patterns indicating consolidation prior to continuation.",
        "typical_timeframe": "Intraday to weekly",
        "rules": "Enter on breakout with volume confirmation; stop-loss on opposite side of consolidation."
    }
}


@app.route('/api/skill/patterns/categories', methods=['GET'])
def get_pattern_skill_categories():
    return jsonify({'categories': list(BOOK_SKILL_DATA.keys()), 'skill_data': BOOK_SKILL_DATA})


@app.route('/api/skill/patterns/info/<category>', methods=['GET'])
def get_pattern_skill_info(category):
    cat = category.strip()
    if cat in BOOK_SKILL_DATA:
        return jsonify(BOOK_SKILL_DATA[cat])
    return err(f"Category '{category}' not found in Trading Book skill", 404)


# ── Market Regime & Sectors (claude-trading-skills) ─────────
@app.route('/api/market/regime')
def market_regime():
    try:
        return jsonify(get_market_regime())
    except Exception as e:
        return err(e)


@app.route('/api/market/sectors')
def market_sectors():
    try:
        return jsonify(get_sector_rotation())
    except Exception as e:
        return err(e)


# ── Multi-Agent Debate Engine (TradingAgents) ──────────────
@app.route('/api/agents/debate/<symbol>')
def agent_debate(symbol):
    try:
        return jsonify(run_agent_debate(symbol))
    except Exception as e:
        return err(e)


# ── Quantitative Backtester (claude-trading-skills) ────────
@app.route('/api/backtest/<symbol>')
def backtest(symbol):
    try:
        period = request.args.get('period', '6mo')
        return jsonify(run_strategy_backtest(symbol, period=period))
    except Exception as e:
        return err(e)


# ── Integrated Skills Catalog ──────────────────────────────
@app.route('/api/skills/catalog')
def skills_catalog():
    return jsonify({
        'skills': [
            {
                'id': 'trading_patterns_skill',
                'name': 'Suri Duddella Pattern Engine',
                'source': 'Trade Chart Patterns Like The Pros',
                'description': 'Harmonic patterns (Gartley, Bat, Butterfly), Fibonacci Golden Pocket (61.8%), Floor PP, and Volatility Bar Groups (NR7/WR7).',
                'status': 'ACTIVE'
            },
            {
                'id': 'claude_trading_skills',
                'name': 'Claude Systematic Trading Skills',
                'source': 'tradermonty/claude-trading-skills',
                'description': 'Zero-discretion trade structures, Indian Market Regime & VIX assessment, Sector Rotation, and Systematic Backtesting with friction.',
                'status': 'ACTIVE'
            },
            {
                'id': 'trading_agents_skill',
                'name': 'Tauric Multi-Agent TradingAgents',
                'source': 'TauricResearch/TradingAgents (MIT & UCLA)',
                'description': 'Multi-agent dialectical research debate: Technical Analyst, Bull Researcher vs Bear Researcher, and Lead Risk Manager conviction verdict.',
                'status': 'ACTIVE'
            }
        ]
    })


# ── Paper Trading (₹50,000 1-Week Live Challenge) ──────────
@app.route('/api/paper/status', methods=['GET'])
def paper_status():
    try:
        return jsonify(get_paper_portfolio_status())
    except Exception as e:
        return err(e)


@app.route('/api/paper/trade', methods=['POST'])
def paper_trade():
    try:
        data = request.get_json(force=True)
        symbol = data.get('symbol', '').strip()
        if not symbol:
            return err('symbol is required', 400)
        res = execute_paper_trade(
            symbol=symbol,
            side=data.get('side', 'BUY').upper(),
            shares=int(data.get('shares', 1)),
            stop_loss=float(data.get('stop_loss', 0)),
            target_1=float(data.get('target_1', 0)),
            target_2=float(data.get('target_2', 0)),
            strategy=data.get('strategy', 'Manual Paper Trade'),
            conviction=int(data.get('conviction', 70)),
        )
        if 'error' in res:
            return jsonify(res), 400
        return jsonify(res)
    except Exception as e:
        return err(e)


@app.route('/api/paper/close', methods=['POST'])
def paper_close():
    try:
        data = request.get_json(force=True)
        symbol = data.get('symbol', '').strip()
        if not symbol:
            return err('symbol is required', 400)
        res = close_paper_trade(symbol, reason=data.get('reason', 'Manual Close'))
        if 'error' in res:
            return jsonify(res), 400
        return jsonify(res)
    except Exception as e:
        return err(e)


@app.route('/api/paper/auto', methods=['POST'])
def paper_auto():
    try:
        data = request.get_json(silent=True) or {}
        max_trades = int(data.get('max_new_trades', 3))
        return jsonify(auto_scan_and_execute(max_new_trades=max_trades))
    except Exception as e:
        return err(e)


@app.route('/api/paper/reset', methods=['POST'])
def paper_reset():
    try:
        data = request.get_json(silent=True) or {}
        cap = float(data.get('capital', 50000.0))
        return jsonify(reset_paper_trading(capital=cap))
    except Exception as e:
        return err(e)


# ── Portfolio ──────────────────────────────────────────────
@app.route('/api/portfolio', methods=['GET'])
def get_portfolio():
    try:
        return jsonify(get_portfolio_summary(portfolio))
    except Exception as e:
        return err(e)


@app.route('/api/portfolio/add', methods=['POST'])
def add_position():
    try:
        data = request.get_json(force=True)
        symbol      = data.get('symbol', '').upper().strip()
        qty         = float(data.get('qty', 1))
        entry_price = float(data.get('entry_price', 0))
        ptype       = data.get('type', 'stock')
        if not symbol:
            return err('symbol is required', 400)
        portfolio[symbol] = {
            'qty':         qty,
            'entry_price': entry_price,
            'type':        ptype,
            'added_at':    datetime.now().strftime('%Y-%m-%d'),
        }
        return jsonify({'message': f'{symbol} added to portfolio', 'portfolio': portfolio})
    except Exception as e:
        return err(e)


@app.route('/api/portfolio/remove/<symbol>', methods=['DELETE'])
def remove_position(symbol):
    try:
        symbol = symbol.upper()
        if symbol in portfolio:
            del portfolio[symbol]
            return jsonify({'message': f'{symbol} removed'})
        return err(f'{symbol} not found', 404)
    except Exception as e:
        return err(e)


# ── Mutual Funds ───────────────────────────────────────────
@app.route('/api/mf/top')
def mf_top():
    try:
        results = []
        for mf in MF_TOP_LIST:
            info = fetch_mf_nav(mf['code'])
            info['name'] = mf['name']
            results.append(info)
        return jsonify(results)
    except Exception as e:
        return err(e)


@app.route('/api/mf/search')
def mf_search():
    try:
        q = request.args.get('q', '')
        return jsonify(search_mf(q))
    except Exception as e:
        return err(e)


@app.route('/api/mf/<scheme_code>')
def mf_detail(scheme_code):
    try:
        return jsonify(analyze_mf_performance(scheme_code))
    except Exception as e:
        return err(e)


@app.route('/api/mf/sip')
def mf_sip():
    try:
        amount  = float(request.args.get('amount',  5000))
        years   = int(request.args.get('years',     10))
        returns = float(request.args.get('returns', 12))
        return jsonify(calculate_sip_returns(amount, years, returns))
    except Exception as e:
        return err(e)


# ── Options Chain ──────────────────────────────────────────
@app.route('/api/options/<symbol>')
def options(symbol):
    try:
        return jsonify(fetch_options_chain(symbol))
    except Exception as e:
        return err(e)


# ── Market Status ──────────────────────────────────────────
@app.route('/api/market/status')
def market_status():
    try:
        now_utc  = datetime.now(timezone.utc)
        weekday  = now_utc.weekday()          # 0=Mon, 6=Sun
        hour_utc = now_utc.hour + now_utc.minute / 60

        is_weekend = weekday >= 5
        nyse_open  = (not is_weekend) and (14.5 <= hour_utc <= 21.0)
        nse_open   = (not is_weekend) and (3.75 <= hour_utc <= 10.0)
        crypto_open = True  # 24/7

        return jsonify({
            'utc_time':    now_utc.strftime('%Y-%m-%d %H:%M UTC'),
            'nyse_open':   nyse_open,
            'nse_open':    nse_open,
            'crypto_open': crypto_open,
            'is_weekend':  is_weekend,
            'status':      'OPEN' if (nyse_open or nse_open) else 'CLOSED',
        })
    except Exception as e:
        return err(e)


# ── Watchlists ─────────────────────────────────────────────
@app.route('/api/watchlist')
def watchlist():
    return jsonify({
        'indian': INDIAN_STOCKS_WATCHLIST,
        'global': GLOBAL_STOCKS_WATCHLIST,
        'stocks': STOCK_WATCHLIST,
        'crypto': CRYPTO_WATCHLIST,
        'forex':  FOREX_WATCHLIST,
    })


# ── Market Scanner ─────────────────────────────────────────
@app.route('/api/scan')
def scan():
    try:
        mode   = request.args.get('mode', 'intraday')
        market = request.args.get('market', 'indian')  # Defaults to Indian stocks

        if market == 'global':
            items = GLOBAL_STOCKS_WATCHLIST
        else:
            items = INDIAN_STOCKS_WATCHLIST

        results = []
        for item in items:
            sym  = item['symbol']
            name = item.get('name', sym)
            try:
                sig   = generate_signals(sym, mode=mode)
                pats  = detect_patterns(sym)
                price = sig.get('entry_price', 0)
                sl    = sig.get('stop_loss', 0)
                t1    = sig.get('target_1', 0)
                t2    = sig.get('target_2', 0)

                # Risk-reward calculation
                risk_amt = abs(price - sl) if price and sl else 0
                reward_amt = abs(t1 - price) if price and t1 else 0
                rr = round(reward_amt / risk_amt, 2) if risk_amt > 0 else 2.0

                sl_pct = round(((sl - price) / price) * 100, 2) if price else 0
                t1_pct = round(((t1 - price) / price) * 100, 2) if price else 0
                t2_pct = round(((t2 - price) / price) * 100, 2) if price else 0

                results.append({
                    'symbol':       sym,
                    'name':         name,
                    'price':        price,
                    'signal':       sig.get('signal', 'HOLD'),
                    'confidence':   sig.get('confidence', 50),
                    'entry_price':  price,
                    'stop_loss':    sl,
                    'stop_loss_pct': sl_pct,
                    'target_1':     t1,
                    'target_1_pct': t1_pct,
                    'target_2':     t2,
                    'target_2_pct': t2_pct,
                    'risk_reward':  f"1 : {rr}",
                    'reasons':      sig.get('reasons', []),
                    'indicators':   sig.get('indicators', {}),
                    'book_patterns': pats.get('book_patterns', []),
                    'patterns':     pats.get('patterns', []),
                    'fibonacci':    pats.get('fibonacci', {}),
                    'pivots':       pats.get('pivots', {}),
                })
            except Exception as e:
                print(f"[scan] Error for {sym}: {e}")
        return jsonify(results)
    except Exception as e:
        return err(e)


# ── News ───────────────────────────────────────────────────
@app.route('/api/news/<symbol>')
def news(symbol):
    try:
        return jsonify(fetch_market_news(symbol))
    except Exception as e:
        return err(e)


if __name__ == '__main__':
    print("=" * 50)
    print("  🤖 AI TradePro — Starting server")
    print("  🌐 Open: http://localhost:5000")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5000, debug=False)
