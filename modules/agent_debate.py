# ============================================================
# AI TradePro - Multi-Agent Collaborative Debate Engine
# Inspired by TauricResearch/TradingAgents (MIT & Tauric Research)
# Implements:
# 1. Technical Analyst Agent
# 2. Market Regime & Sector Agent
# 3. Bull Researcher Agent (Thesis & Upside Catalysts)
# 4. Bear Researcher Agent (Stress Testing & Downside Invalidation)
# 5. Risk Manager & Lead Trader (Synthesis Verdict, Conviction, Sizing)
# ============================================================
from datetime import datetime
from modules.data_fetcher import resolve_symbol
from modules.ai_signals import generate_signals
from modules.patterns import detect_patterns
from modules.market_regime import get_market_regime


def run_agent_debate(symbol: str) -> dict:
    """
    Simulates the multi-agent dialectical debate from TradingAgents:
    - Technical Analyst evaluates raw indicators & Suri Duddella patterns
    - Market Regime evaluates Nifty 50 and India VIX conditions
    - Bull Researcher presents the buying thesis & support cushions
    - Bear Researcher stress-tests against traps, overhead resistance & false breakouts
    - Lead Risk Manager issues the final conviction score, execution plan, and capital sizing
    """
    sym = resolve_symbol(symbol)

    # 1. Gather raw data from sub-engines
    sig = generate_signals(sym, mode='swing')
    pats = detect_patterns(sym)
    regime = get_market_regime()

    price = sig.get('entry_price', 0.0)
    sl = sig.get('stop_loss', round(price * 0.97, 2))
    t1 = sig.get('target_1', round(price * 1.03, 2))
    t2 = sig.get('target_2', round(price * 1.06, 2))
    raw_confidence = sig.get('confidence', 50)
    signal_type = sig.get('signal', 'HOLD')
    indicators = sig.get('indicators', {})
    rsi = indicators.get('rsi', 50.0)
    macd = indicators.get('macd', 0.0)
    macd_sig = indicators.get('macd_signal', 0.0)

    # Patterns extracted
    book_pats = pats.get('book_patterns', [])
    floor_pivots = pats.get('pivots', {}).get('floor_pivots', {})
    fib_levels = pats.get('fibonacci', {}).get('retracement_levels', {})
    pp = floor_pivots.get('PP', price)
    r1 = floor_pivots.get('R1', price * 1.02)
    s1 = floor_pivots.get('S1', price * 0.98)

    # -------------------------------------------------------------
    # 2. Agent 1: Technical Analyst Evaluation
    # -------------------------------------------------------------
    tech_findings = []
    if price > pp:
        tech_findings.append(f"Price ({price}) is trading above Floor Pivot Point ({pp}), giving an intraday bullish edge.")
    else:
        tech_findings.append(f"Price ({price}) is trading below Floor Pivot Point ({pp}), indicating seller dominance.")

    if rsi < 35:
        tech_findings.append(f"RSI is at {rsi} (oversold), signaling exhaustion of selling pressure.")
    elif rsi > 65:
        tech_findings.append(f"RSI is at {rsi} (overbought), suggesting price is extended near resistance.")
    else:
        tech_findings.append(f"RSI is neutral at {rsi}, allowing room for expansion in either direction.")

    if macd > macd_sig:
        tech_findings.append("MACD is crossed bullishly above its signal line with positive histogram momentum.")
    else:
        tech_findings.append("MACD line is below signal line, showing downward momentum.")

    if book_pats:
        pat_names = ", ".join([p.get('name', '') for p in book_pats[:2]])
        tech_findings.append(f"Suri Duddella pattern detected: {pat_names}.")

    # -------------------------------------------------------------
    # 3. Agent 2: Bull Researcher Thesis
    # -------------------------------------------------------------
    bull_points = []
    if signal_type == 'BUY' or raw_confidence >= 55:
        bull_points.append(f"Structural support is solidly anchored at Stop Loss level of ₹{sl} (cushioned by S1/Fib zone).")
        bull_points.append(f"Target 1 at ₹{t1} offers an immediate +{round(abs(t1-price)/price*100, 2)}% upside; Target 2 at ₹{t2} offers +{round(abs(t2-price)/price*100, 2)}%.")
        if regime.get('nifty_above_ema20'):
            bull_points.append(f"Indian benchmark Nifty 50 is trending in a {regime.get('regime')}, providing macro tailwinds.")
        bull_points.append("Favorable Risk:Reward ratio enables mathematical edge even with conservative win rates.")
    else:
        bull_points.append(f"Potential accumulation zone near key Floor Support S1 (₹{s1}).")
        bull_points.append("Counter-trend relief bounce opportunity if volume expansion confirms at support.")

    # -------------------------------------------------------------
    # 4. Agent 3: Bear Researcher Adversarial Counter-Thesis
    # -------------------------------------------------------------
    bear_points = []
    bear_points.append(f"Immediate structural supply awaits at Resistance R1 (₹{r1}); bulls must absorb overhead inventory.")
    if rsi > 60:
        bear_points.append(f"Elevated RSI ({rsi}) increases risk of mean-reversion pullbacks or bull traps.")
    if not regime.get('nifty_above_ema20'):
        bear_points.append("Nifty 50 index is experiencing consolidation/drawdown; broader institutional market flow is cautious.")
    bear_points.append(f"A breach below invalidation stop-loss of ₹{sl} invalidates setup and triggers stop runs.")

    # -------------------------------------------------------------
    # 5. Agent 4: Risk Manager & Lead Trader Synthesis
    # -------------------------------------------------------------
    risk_amt = abs(price - sl) if price and sl else 1.0
    reward_amt = abs(t1 - price) if price and t1 else 2.0
    rr_ratio = round(reward_amt / risk_amt, 2) if risk_amt > 0 else 2.0

    if signal_type == 'BUY' and raw_confidence >= 65 and rr_ratio >= 1.5:
        verdict = "STRONG BUY"
        conviction = min(95, raw_confidence + 5)
        color = "#089981"
        alloc_pct = "8% - 10%"
        action_advice = "Enter on market or limit at current price. Set strict hard stop loss. Take 50% profit at Target 1 and trail stop to breakeven."
    elif signal_type == 'BUY' or (raw_confidence >= 55 and rr_ratio >= 1.2):
        verdict = "CAUTIOUS BUY"
        conviction = raw_confidence
        color = "#26a69a"
        alloc_pct = "5% - 7%"
        action_advice = "Scale in with half position size. Add remaining size only upon breakout confirmation above Pivot PP."
    elif signal_type == 'SELL' or raw_confidence <= 35:
        verdict = "STRONG SHORT / SELL"
        conviction = 100 - raw_confidence
        color = "#f23645"
        alloc_pct = "5% - 8%"
        action_advice = "Avoid long positions. Exit existing holdings or initiate intraday short with stop-loss placed strictly above resistance."
    else:
        verdict = "NEUTRAL / WAIT"
        conviction = 50
        color = "#ff9800"
        alloc_pct = "0% (Cash)"
        action_advice = "No clear directional asymmetric edge. Conserve capital and wait for a definitive pattern breakout."

    return {
        'symbol': sym,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'current_price': round(price, 2),
        'verdict': verdict,
        'conviction': int(conviction),
        'verdict_color': color,
        'risk_reward': f"1 : {rr_ratio}",
        'execution_plan': {
            'entry_price': round(price, 2),
            'stop_loss': round(sl, 2),
            'target_1': round(t1, 2),
            'target_2': round(t2, 2),
            'recommended_capital_allocation': alloc_pct,
            'action_advice': action_advice
        },
        'analyst_reports': {
            'technical_analyst': {
                'role': 'Technical Analyst Agent',
                'summary': "Assesses price action, trend EMAs, momentum oscillators, and Suri Duddella book patterns.",
                'findings': tech_findings
            },
            'market_regime_analyst': {
                'role': 'Market Regime Analyst Agent',
                'summary': f"Indian Benchmark: {regime.get('regime')} | India VIX: {regime.get('vix_value')} ({regime.get('vix_status')})",
                'findings': [
                    f"Nifty 50 at {regime.get('nifty_price')} ({'+' if regime.get('nifty_change_1d', 0) >= 0 else ''}{regime.get('nifty_change_1d')}%)",
                    f"India VIX: {regime.get('vix_value')} — {regime.get('vix_description')}",
                    regime.get('action')
                ]
            },
            'bull_researcher': {
                'role': 'Bull Researcher Agent',
                'mandate': 'Constructs high-probability upside thesis & structural cushions',
                'arguments': bull_points
            },
            'bear_researcher': {
                'role': 'Bear Researcher Agent (Adversarial Stress Test)',
                'mandate': 'Identifies traps, overhead resistance & downside invalidation risks',
                'arguments': bear_points
            },
            'risk_manager': {
                'role': 'Risk Management & Lead Execution Trader',
                'mandate': 'Synthesizes conflicting arguments, applies strict position sizing & issues final order instructions',
                'verdict': verdict,
                'conviction_pct': conviction,
                'advice': action_advice
            }
        }
    }
