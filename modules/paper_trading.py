# ============================================================
# AI TradePro - Paper Trading Engine (₹50,000 1-Week Challenge)
# Real-time simulated execution with Indian Market Friction (0.05%)
# Multi-Agent Consensus + Suri Duddella Book Pattern Integration
# ============================================================
import os
import json
import math
import warnings
from datetime import datetime, timedelta
import yfinance as yf

warnings.filterwarnings('ignore')

from modules.data_fetcher import resolve_symbol
from modules.agent_debate import run_agent_debate
from modules.risk_manager import calculate_position_size, calculate_risk_reward

_LOCAL_STATE_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'paper_trading.json')
STATE_FILE = '/tmp/paper_trading.json' if os.environ.get('VERCEL') else _LOCAL_STATE_FILE
INITIAL_CAPITAL = 50000.0
FRICTION_PCT = 0.0005  # 0.05% per trade for STT, GST & Slippage

CANDIDATE_UNIVERSE = [
    'RELIANCE.NS',
    'TCS.NS',
    'INFY.NS',
    'HDFCBANK.NS',
    'ICICIBANK.NS',
    'SBIN.NS',
    'BHARTIARTL.NS',
    'TATASTEEL.NS',
    'TITAN.NS',
    'LT.NS',
    'AXISBANK.NS',
    'KOTAKBANK.NS',
]


def _get_default_state() -> dict:
    return {
        'initial_capital': INITIAL_CAPITAL,
        'cash': INITIAL_CAPITAL,
        'challenge_name': '₹50,000 1-Week Live Market Paper Trading Test',
        'start_date': datetime.now().strftime('%Y-%m-%d %H:%M'),
        'target_end_date': (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d %H:%M'),
        'open_positions': [],
        'closed_trades': [],
        'equity_history': [
            {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'portfolio_value': INITIAL_CAPITAL,
                'cash': INITIAL_CAPITAL,
                'unrealized_pnl': 0.0,
                'realized_pnl': 0.0,
            }
        ],
        'total_friction_paid': 0.0,
    }


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    state = _get_default_state()
    save_state(state)
    return state


def save_state(state: dict):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def get_live_price(symbol: str, fallback_price: float = 0.0) -> float:
    """Fetch real-time price with robust fallback."""
    sym = resolve_symbol(symbol)
    try:
        ticker = yf.Ticker(sym)
        p = float(ticker.fast_info.last_price)
        if math.isfinite(p) and p > 0:
            return round(p, 2)
    except Exception:
        pass
    try:
        df = yf.download(sym, period='2d', interval='15m', progress=False)
        if not df.empty:
            if hasattr(df.columns, 'levels'):
                df.columns = df.columns.get_level_values(0)
            p = float(df['Close'].iloc[-1])
            if math.isfinite(p) and p > 0:
                return round(p, 2)
    except Exception:
        pass
    return round(fallback_price, 2)


def get_paper_portfolio_status() -> dict:
    """
    Load state, update open positions with real-time prices,
    evaluate Stop Loss and Target hits, compute summary metrics.
    """
    state = load_state()
    open_positions = state.get('open_positions', [])
    closed_trades = state.get('closed_trades', [])
    cash = float(state.get('cash', INITIAL_CAPITAL))
    initial_cap = float(state.get('initial_capital', INITIAL_CAPITAL))
    friction_paid = float(state.get('total_friction_paid', 0.0))

    active_positions = []
    realized_this_turn = 0.0
    state_changed = False

    # Check each open position
    for pos in open_positions:
        symbol = pos['symbol']
        entry_price = float(pos['entry_price'])
        shares = int(pos['shares'])
        sl = float(pos.get('stop_loss', 0.0))
        t1 = float(pos.get('target_1', 0.0))
        t2 = float(pos.get('target_2', 0.0))
        side = pos.get('side', 'BUY')

        current_price = get_live_price(symbol, fallback_price=entry_price)
        pos['current_price'] = current_price
        pos['last_updated'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Calculate unrealized P&L
        if side == 'BUY':
            unrealized_pnl = (current_price - entry_price) * shares
            unrealized_pct = ((current_price - entry_price) / entry_price * 100) if entry_price else 0.0
        else:
            unrealized_pnl = (entry_price - current_price) * shares
            unrealized_pct = ((entry_price - current_price) / entry_price * 100) if entry_price else 0.0

        pos['unrealized_pnl'] = round(unrealized_pnl, 2)
        pos['unrealized_pnl_pct'] = round(unrealized_pct, 2)
        pos['current_value'] = round(current_price * shares, 2)

        # Check automated triggers
        should_close = False
        exit_reason = ''
        exit_price = current_price

        if side == 'BUY':
            if sl > 0 and current_price <= sl:
                should_close = True
                exit_price = current_price
                exit_reason = '🛑 Stop Loss Hit'
            elif t2 > 0 and current_price >= t2:
                should_close = True
                exit_price = current_price
                exit_reason = '🚀 Target 2 Achieved (Full TP)'
            elif t1 > 0 and current_price >= t1:
                # Target 1 hit
                pos['t1_hit'] = True
                # Move SL to breakeven or lock in profit
                pos['stop_loss'] = max(pos.get('stop_loss', 0.0), round(entry_price * 1.002, 2))
                pos['t1_notes'] = 'Target 1 hit! SL trailed to breakeven.'
                state_changed = True
        else:
            if sl > 0 and current_price >= sl:
                should_close = True
                exit_price = current_price
                exit_reason = '🛑 Stop Loss Hit'
            elif t2 > 0 and current_price <= t2:
                should_close = True
                exit_price = current_price
                exit_reason = '🚀 Target 2 Achieved (Full TP)'
            elif t1 > 0 and current_price <= t1:
                pos['t1_hit'] = True
                pos['stop_loss'] = min(pos.get('stop_loss', entry_price), round(entry_price * 0.998, 2))
                pos['t1_notes'] = 'Target 1 hit! SL trailed to breakeven.'
                state_changed = True

        if should_close:
            # Execute close with friction
            proceeds = exit_price * shares
            exit_friction = proceeds * FRICTION_PCT
            pnl = ((exit_price - entry_price) * shares if side == 'BUY' else (entry_price - exit_price) * shares) - (exit_friction + pos.get('entry_friction', 0.0))
            pnl_pct = (pnl / (entry_price * shares)) * 100 if entry_price * shares else 0.0

            cash += round(proceeds - exit_friction, 2)
            friction_paid += round(exit_friction, 2)

            closed_trade = {
                **pos,
                'exit_price': round(exit_price, 2),
                'exit_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'exit_reason': exit_reason,
                'realized_pnl': round(pnl, 2),
                'realized_pnl_pct': round(pnl_pct, 2),
                'status': 'CLOSED',
            }
            closed_trades.append(closed_trade)
            state_changed = True
        else:
            active_positions.append(pos)

    # Compute aggregate portfolio values
    total_invested = sum(p['entry_price'] * p['shares'] for p in active_positions)
    total_positions_value = sum(p['current_value'] for p in active_positions)
    total_unrealized_pnl = sum(p['unrealized_pnl'] for p in active_positions)
    total_realized_pnl = sum(t.get('realized_pnl', 0.0) for t in closed_trades)
    current_portfolio_value = round(cash + total_positions_value, 2)
    total_pnl = round(current_portfolio_value - initial_cap, 2)
    total_pnl_pct = round((total_pnl / initial_cap) * 100, 2)

    # Win rate
    wins = [t for t in closed_trades if t.get('realized_pnl', 0.0) > 0]
    win_rate = round(len(wins) / len(closed_trades) * 100, 1) if closed_trades else 0.0

    state['cash'] = round(cash, 2)
    state['open_positions'] = active_positions
    state['closed_trades'] = closed_trades
    state['total_friction_paid'] = round(friction_paid, 2)

    # Record equity snapshot if changed or periodically
    last_equity = state['equity_history'][-1] if state['equity_history'] else None
    if not last_equity or abs(last_equity.get('portfolio_value', 0.0) - current_portfolio_value) > 10.0 or state_changed:
        state['equity_history'].append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'portfolio_value': current_portfolio_value,
            'cash': round(cash, 2),
            'unrealized_pnl': round(total_unrealized_pnl, 2),
            'realized_pnl': round(total_realized_pnl, 2),
        })
        # Keep last 50 snapshots
        if len(state['equity_history']) > 50:
            state['equity_history'] = state['equity_history'][-50:]

    save_state(state)

    return {
        'initial_capital': initial_cap,
        'cash': round(cash, 2),
        'invested': round(total_invested, 2),
        'total_positions_value': round(total_positions_value, 2),
        'current_portfolio_value': current_portfolio_value,
        'unrealized_pnl': round(total_unrealized_pnl, 2),
        'realized_pnl': round(total_realized_pnl, 2),
        'total_pnl': total_pnl,
        'total_pnl_pct': total_pnl_pct,
        'total_friction_paid': round(friction_paid, 2),
        'open_positions': active_positions,
        'closed_trades': closed_trades,
        'win_rate': win_rate,
        'total_trades_count': len(closed_trades) + len(active_positions),
        'challenge_name': state.get('challenge_name'),
        'start_date': state.get('start_date'),
        'target_end_date': state.get('target_end_date'),
        'equity_history': state.get('equity_history', []),
    }


def execute_paper_trade(symbol: str, side: str = 'BUY', shares: int = 1,
                        stop_loss: float = 0.0, target_1: float = 0.0, target_2: float = 0.0,
                        strategy: str = 'Systematic Signal', conviction: int = 70) -> dict:
    """Manually or programmatically execute a paper trade."""
    sym = resolve_symbol(symbol)
    shares = int(shares)
    if shares < 1:
        return {'error': 'Quantity must be at least 1 share.'}
    state = load_state()
    cash = float(state.get('cash', INITIAL_CAPITAL))

    current_price = get_live_price(sym)
    if current_price <= 0:
        return {'error': f'Unable to fetch live price for {sym}'}

    # Check if already holding this symbol
    existing = [p for p in state.get('open_positions', []) if p['symbol'] == sym]
    if existing:
        return {'error': f'Position for {sym} is already open. Close it first or wait for target/SL.'}

    trade_cost = current_price * shares
    entry_friction = trade_cost * FRICTION_PCT
    total_required = trade_cost + entry_friction

    if total_required > cash:
        return {
            'error': f'Insufficient cash. Required: ₹{round(total_required, 2)}, Available: ₹{round(cash, 2)}. Try fewer shares.'
        }

    # Deduct cash
    state['cash'] = round(cash - total_required, 2)
    state['total_friction_paid'] = round(state.get('total_friction_paid', 0.0) + entry_friction, 2)

    new_pos = {
        'symbol': sym,
        'side': side,
        'shares': shares,
        'entry_price': round(current_price, 2),
        'current_price': round(current_price, 2),
        'stop_loss': round(stop_loss, 2) if stop_loss > 0 else round(current_price * 0.97, 2),
        'target_1': round(target_1, 2) if target_1 > 0 else round(current_price * 1.03, 2),
        'target_2': round(target_2, 2) if target_2 > 0 else round(current_price * 1.06, 2),
        'position_cost': round(trade_cost, 2),
        'entry_friction': round(entry_friction, 2),
        'unrealized_pnl': 0.0,
        'unrealized_pnl_pct': 0.0,
        'current_value': round(trade_cost, 2),
        'strategy': strategy,
        'conviction': conviction,
        'entry_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'status': 'OPEN',
    }

    state.setdefault('open_positions', []).append(new_pos)
    save_state(state)

    return {'success': True, 'position': new_pos, 'remaining_cash': state['cash']}


def close_paper_trade(symbol: str, reason: str = 'Manual Close') -> dict:
    """Close an open paper position immediately at current live price."""
    sym = resolve_symbol(symbol)
    shares = int(shares)
    if shares < 1:
        return {'error': 'Quantity must be at least 1 share.'}
    state = load_state()
    open_pos = state.get('open_positions', [])

    target_pos = None
    remaining_pos = []
    for p in open_pos:
        if p['symbol'] == sym:
            target_pos = p
        else:
            remaining_pos.append(p)

    if not target_pos:
        return {'error': f'No open position found for {sym}'}

    current_price = get_live_price(sym, fallback_price=target_pos['entry_price'])
    shares = int(target_pos['shares'])
    entry_price = float(target_pos['entry_price'])
    side = target_pos.get('side', 'BUY')

    proceeds = current_price * shares
    exit_friction = proceeds * FRICTION_PCT
    net_proceeds = proceeds - exit_friction

    pnl = ((current_price - entry_price) * shares if side == 'BUY' else (entry_price - current_price) * shares) - (exit_friction + target_pos.get('entry_friction', 0.0))
    pnl_pct = (pnl / (entry_price * shares)) * 100 if entry_price * shares else 0.0

    state['cash'] = round(state['cash'] + net_proceeds, 2)
    state['total_friction_paid'] = round(state.get('total_friction_paid', 0.0) + exit_friction, 2)
    state['open_positions'] = remaining_pos

    closed_record = {
        **target_pos,
        'exit_price': round(current_price, 2),
        'exit_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'exit_reason': reason,
        'realized_pnl': round(pnl, 2),
        'realized_pnl_pct': round(pnl_pct, 2),
        'status': 'CLOSED',
    }
    state.setdefault('closed_trades', []).append(closed_record)
    save_state(state)

    return {
        'success': True,
        'closed_trade': closed_record,
        'realized_pnl': round(pnl, 2),
        'cash': state['cash']
    }


def auto_scan_and_execute(max_new_trades: int = 3) -> dict:
    """
    Scans the Indian Universe, runs multi-agent debate and pattern checks,
    ranks by conviction and R:R, and enters optimal paper trades with strict 2% risk sizing.
    """
    state = load_state()
    open_symbols = {p['symbol'] for p in state.get('open_positions', [])}
    available_cash = float(state.get('cash', INITIAL_CAPITAL))

    if available_cash < 5000:
        return {
            'message': 'Insufficient available cash to open new positions (less than ₹5,000).',
            'trades_executed': [],
            'status': get_paper_portfolio_status()
        }

    candidates = []
    evaluated = []
    # Scan universe
    for sym in CANDIDATE_UNIVERSE:
        if sym in open_symbols:
            continue
        try:
            debate = run_agent_debate(sym)
            verdict = debate.get('verdict', 'NEUTRAL')
            conviction = debate.get('conviction', 50)
            plan = debate.get('execution_plan', {})
            entry = float(plan.get('entry_price', 0.0) or 0.0)
            sl = float(plan.get('stop_loss', 0.0) or 0.0)
            t1 = float(plan.get('target_1', 0.0) or 0.0)
            t2 = float(plan.get('target_2', 0.0) or 0.0)

            if not (math.isfinite(entry) and math.isfinite(sl) and math.isfinite(t1) and math.isfinite(t2)):
                continue

            evaluated.append({
                'symbol': sym,
                'verdict': verdict,
                'conviction': conviction,
                'entry': entry,
                'sl': sl,
                't1': t1,
            })

            if entry <= 0 or sl <= 0 or entry <= sl:
                continue

            # We want BUY or STRONG BUY with conviction >= 55%
            if ('BUY' in verdict) and conviction >= 55:
                # Calculate R:R
                rr_info = calculate_risk_reward(entry, sl, t1)
                candidates.append({
                    'symbol': sym,
                    'verdict': verdict,
                    'conviction': conviction,
                    'entry': entry,
                    'sl': sl,
                    't1': t1,
                    't2': t2,
                    'rr': rr_info.get('rr_ratio', 1.5),
                    'action_advice': plan.get('action_advice', ''),
                    'bull_catalysts': debate.get('analyst_reports', {}).get('bull_researcher', {}).get('arguments', [])[:2],
                })
        except Exception:
            continue

    # Rank by conviction descending, then by R:R
    candidates.sort(key=lambda x: (x['conviction'], x['rr']), reverse=True)

    executed = []
    # Position sizing: Risk 2% of ₹50K = ₹1,000 max risk per trade
    # Max allocation per trade: ₹15,000 (30% of portfolio)
    max_trade_allocation = 15000.0
    risk_amount = 1000.0

    for cand in candidates:
        if len(executed) >= max_new_trades:
            break
        if available_cash < 5000:
            break

        entry = cand['entry']
        sl = cand['sl']
        per_share_risk = max(entry - sl, entry * 0.015)  # minimum 1.5% stop

        # Shares based on risk amount
        shares_by_risk = int(risk_amount / per_share_risk)
        # Shares based on max capital allocation
        shares_by_cap = int(min(max_trade_allocation, available_cash * 0.4) / entry)
        shares = max(1, min(shares_by_risk, shares_by_cap))

        trade_cost = shares * entry
        if trade_cost > available_cash:
            shares = int(available_cash / entry)
            trade_cost = shares * entry

        if shares >= 1 and trade_cost <= available_cash:
            strategy_desc = f"{cand['verdict']} ({cand['conviction']}%) • {', '.join(cand['bull_catalysts'])}"
            res = execute_paper_trade(
                symbol=cand['symbol'],
                side='BUY',
                shares=shares,
                stop_loss=sl,
                target_1=cand['t1'],
                target_2=cand['t2'],
                strategy=strategy_desc,
                conviction=cand['conviction']
            )
            if res.get('success'):
                executed.append(res['position'])
                available_cash = res['remaining_cash']

    return {
        'message': f'Executed {len(executed)} high-conviction paper trades.',
        'trades_executed': executed,
        'evaluated_count': len(evaluated),
        'evaluated': evaluated,
        'status': get_paper_portfolio_status()
    }


def reset_paper_trading(capital: float = INITIAL_CAPITAL) -> dict:
    """Reset paper account back to ₹50,000."""
    state = _get_default_state()
    state['initial_capital'] = float(capital)
    state['cash'] = float(capital)
    save_state(state)
    return {'message': f'Paper trading reset to ₹{capital:,.2f}', 'status': get_paper_portfolio_status()}
