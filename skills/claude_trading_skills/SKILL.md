# Systematic Trading Skills (Claude Trading Skills Integration)

**Name:** claude_trading_skills  
**Description:** Systematic equity and derivatives trading framework adapted from `tradermonty/claude-trading-skills`. Enforces zero-discretion trade setups, quantitative backtesting with friction/slippage modeling, Indian market regime classification (Risk-On vs. Risk-Off via Nifty/India VIX), sector rotation tracking, and mathematical position sizing.

---

## 1. Core Principles

1. **Robustness Over Paper Profits:**
   - Optimize for strategies that *break the least* across regimes, not those with the highest curve-fitted paper returns.
   - Stress-test assumptions by factoring in realistic friction: 0.05% slippage + Indian STT, exchange turnover fees, and GST.

2. **Zero-Discretion Trade Execution Structure:**
   Every trading setup must define:
   - **Trigger / Entry Price:** Unambiguous condition (e.g., breakout above swing high, 50-61.8% Fibonacci Golden Pocket bounce).
   - **Invalidation (Hard Stop-Loss):** The exact price where the thesis is disproven. If price breaches this level, exit immediately without hope or second-guessing.
   - **Target 1 ($T_1$):** First profit taking at $1.5R$ to $2.0R$ (derisk trade, trail stop to breakeven).
   - **Target 2 ($T_2$):** Extended runner at $2.5R$ to $3.5R$ or major structural resistance / Fibonacci 1.272 extension.
   - **Risk-Reward Ratio ($R:R$):** Minimum $1:1.5$, preferably $1:2.0+$.

3. **Position Sizing & Capital Preservation:**
   - Maximum portfolio risk per trade ($\text{Risk}\%$) is strictly capped at $1.0\% - 2.0\%$ of total capital.
   - Position Size formula:
     $$\text{Position Qty} = \frac{\text{Capital} \times \text{Risk}\%}{|\text{Entry Price} - \text{Stop Loss}|}$$

---

## 2. Indian Market Regime & Macro Environment

Assesses broader market conditions before deploying capital:

| Market Regime | Nifty 50 / Bank Nifty Trend | India VIX Range | Trading Stance |
| :--- | :--- | :--- | :--- |
| **Risk-On (Bullish)** | Above 20 EMA & 50 EMA | $\text{VIX} < 14.0$ | Full size long positions, breakout momentum, trend following |
| **Neutral / Choppy** | Oscillating around 20 EMA | $14.0 \le \text{VIX} \le 18.0$ | Reduced position size, mean-reversion, range-bound trading |
| **Risk-Off (Defensive)** | Below 20 EMA & 50 EMA | $18.0 < \text{VIX} \le 24.0$ | Cash preservation, selective shorting, defensive sectors |
| **High Volatility / Panic** | Sharp selloff / Wide ranges | $\text{VIX} > 24.0$ | Strict capital protection, tight stops, hedge with options |

### Indian Sector Rotation Framework:
- **Cyclical / Momentum:** Nifty Bank (`^NSEBANK`), Nifty Auto (`^CNXAUTO`), Nifty Metal (`^CNXMETAL`)
- **Growth / Global:** Nifty IT (`^CNXIT`)
- **Defensive / Value:** Nifty FMCG (`^CNXFMCG`), Nifty Pharma (`^CNXPHARMA`), Nifty Energy (`^CNXENERGY`)

---

## 3. Systematic Backtesting Verification

Before trading any pattern or indicator signal, verify:
- **Sample Size:** At least 30+ trades across historical cycles.
- **Win Rate:** Percentage of profitable trades ($>45\%$ with $R:R \ge 1.5$ yields high positive expectancy).
- **Profit Factor:** $\frac{\sum \text{Gross Profits}}{\sum \text{Gross Losses}} \ge 1.4$.
- **Max Drawdown:** Peak-to-trough decline must be acceptable ($<15\%$).
- **Sharpe Ratio:** Risk-adjusted return metric ($>1.0$ is viable, $>1.5$ is strong).

---

## 4. Usage in AI TradePro

Import and run through Python modules:
```python
from modules.market_regime import get_market_regime, get_sector_rotation
from modules.backtester import run_strategy_backtest

# Get Indian market regime
regime = get_market_regime()
print(regime['regime'], regime['vix_status'])

# Run 6-month backtest for an Indian stock
bt = run_strategy_backtest('RELIANCE.NS')
print(bt['win_rate'], bt['profit_factor'], bt['sharpe_ratio'])
```
