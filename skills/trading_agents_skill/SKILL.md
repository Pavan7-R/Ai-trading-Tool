# TradingAgents: Multi-Agent LLM Trading Framework

**Name:** trading_agents_skill  
**Description:** Multi-agent collaborative trading and decision-making framework adapted from `TauricResearch/TradingAgents` (Tauric Research, MIT, UCLA). Replaces single-agent black-box predictions with a structured firm simulation: Technical Analysts, Market Regime Analysts, Bull vs. Bear Researcher Dialectical Debates, and Risk Management / Lead Trader execution oversight.

---

## 1. Multi-Agent Architecture

```
   ┌────────────────────────────────────────────────────────┐
   │                   INPUT: STOCK / SYMBOL                │
   └───────────────────────────┬────────────────────────────┘
                               │
            ┌──────────────────┴──────────────────┐
            ▼                                     ▼
   ┌──────────────────┐                  ┌──────────────────┐
   │ Technical Analyst│                  │  Regime Analyst  │
   │ - Suri Patterns  │                  │ - Nifty 50 Trend │
   │ - Fib 61.8% Zone │                  │ - India VIX      │
   │ - EMAs, RSI, MACD│                  │ - Sector Breadth │
   └────────┬─────────┘                  └────────┬─────────┘
            │                                     │
            └──────────────────┬──────────────────┘
                               ▼
        ┌─────────────────────────────────────────────┐
        │         DIALECTICAL RESEARCH DEBATE         │
        │                                             │
        │  [Bull Researcher]   VS   [Bear Researcher] │
        │  - Catalysts              - Bull Trap Risks │
        │  - Structural Support     - Resistance Caps │
        │  - Volume Upside          - Overbought Diffs│
        └──────────────────────┬──────────────────────┘
                               ▼
        ┌─────────────────────────────────────────────┐
        │        RISK MANAGER & LEAD TRADER           │
        │  - Resolves Bull vs. Bear Conflicting Theses│
        │  - Computes Invalidation Stop Loss & Targets│
        │  - Sets Position Sizing & Conviction Rating │
        │  - Generates Final Order Execution Plan     │
        └─────────────────────────────────────────────┘
```

---

## 2. Specialized Agent Roles

### 1. Technical Analyst Agent
- Analyzes price action across multiple timeframes.
- Checks moving averages (EMA 9, 21, 50, 200).
- Applies Suri Duddella Book Patterns (Gartley, Bat, Butterfly, NR7, WR7, Donchian).
- Computes Floor Pivots ($PP, R1, S1, R2, S2$) and Fibonacci Golden Pocket ($50\% - 61.8\%$).

### 2. Market Regime & Sector Analyst Agent
- Compares the stock's relative strength against its benchmark (e.g., Nifty 50 `^NSEI` or Bank Nifty `^NSEBANK`).
- Checks India VIX volatility regime (Low Volatility, Constructive, High Risk).
- Evaluates if institutional money is rotating into or out of the stock's sector.

### 3. Bull Researcher Agent
- Mandate: Uncover and argue the strongest bullish justification.
- Highlights:
  - Strong support clusters (Pivot $PP$, 200 EMA, Fib 61.8% Golden Pocket).
  - Positive momentum divergences in RSI and MACD.
  - Breakout of consolidation patterns (NR7 expansion, Donchian breakout).
  - High upside $R:R$ potential.

### 4. Bear Researcher Agent
- Mandate: Act as devil's advocate to prevent confirmation bias and FOMO.
- Highlights:
  - Immediate overhead resistance zones ($R1, R2$, downward trendlines).
  - Volume dry-up or distribution patterns.
  - Risk of bull traps, failed breakouts, and overall index headwinds.
  - Potential catastrophic downside if stop-loss is violated.

### 5. Risk Manager & Lead Trader Agent
- Mandate: Balance the debate, eliminate emotion, and produce actionable trading parameters.
- Outputs:
  - **Conviction Score:** 0 to 100%
  - **Final Rating:** `STRONG BUY`, `CAUTIOUS BUY`, `NEUTRAL / WAIT`, `SELL`, or `STRONG SHORT`
  - **Execution Order:** Exact Entry Trigger, Invalidation Stop-Loss, Target 1, Target 2, Risk:Reward
  - **Risk Allocation:** Recommended max allocation of portfolio capital (e.g. 5-10%).

---

## 3. Usage in AI TradePro

```python
from modules.agent_debate import run_agent_debate

debate = run_agent_debate("TCS.NS")
print("Bull Thesis:", debate['bull_argument'])
print("Bear Thesis:", debate['bear_argument'])
print("Verdict:", debate['verdict'])
print("Conviction:", debate['conviction'])
```
