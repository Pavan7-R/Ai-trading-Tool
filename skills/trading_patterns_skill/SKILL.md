# Trading Patterns Skill

**Name:** trading_patterns_skill
**Description:** Provides quick lookup of chart pattern categories, definitions, and typical usage extracted from the *Trade Chart Patterns Like The Pros* book.

## Functions
- `list_pattern_categories() -> list[str]`
  Returns all top‑level pattern categories (e.g., "Fibonacci", "Harmonic", "Geometric", "Channels", "Bands", "Zigzag", "Price‑Action", "Exotic", "Event").
- `get_pattern_info(category: str) -> dict`
  Returns a dictionary with keys `title`, `description`, `typical_timeframe`, and `example_symbols` for a given pattern category.
- `search_patterns(keyword: str) -> list[dict]`
  Fuzzy‑search pattern titles/keywords and return matching pattern info.

## Data (extracted from the PDF)
```json
{
  "Fibonacci": {
    "title": "Fibonacci Trading",
    "description": "Use Fibonacci retracements, extensions and arcs to locate support/resistance and target zones.",
    "typical_timeframe": "1‑month to multi‑year",
    "example_symbols": ["AAPL", "EURUSD=X", "SPY"]
  },
  "Harmonic": {
    "title": "Harmonic Patterns",
    "description": "Pattern‑based structures (Gartley, Bat, Butterfly, Crab, ABC) built from Fibonacci ratios.",
    "typical_timeframe": "1‑day to 1‑week",
    "example_symbols": ["TSLA", "NIFTY50"]
  },
  "Geometric": {
    "title": "Geometric Patterns",
    "description": "Triangles, rectangles, flags, wedges, diamonds – based on converging trendlines.",
    "typical_timeframe": "Intraday to weekly",
    "example_symbols": ["MSFT", "GBPUSD=X"]
  },
  "Channels": {
    "title": "Channels",
    "description": "Rectangle, Donchian, Broadening (Megaphone), Linear Regression, Andrew's Pitchfork.",
    "typical_timeframe": "Daily to multi‑day",
    "example_symbols": ["AMZN", "USDJPY=X"]
  },
  "Bands": {
    "title": "Bands",
    "description": "Bollinger, Keltner, Fibonacci bands – volatility envelopes around price.",
    "typical_timeframe": "Intraday to daily",
    "example_symbols": ["NVDA", "BTC-USD"]
  },
  "Zigzag": {
    "title": "Zigzag & Elliott Wave",
    "description": "Price swings and wave counting for long‑term trend identification.",
    "typical_timeframe": "Weekly to monthly",
    "example_symbols": ["SPY", "NIFTY50"]
  },
  "Price‑Action": {
    "title": "Price‑Action Patterns",
    "description": "Cup‑handle, head‑and‑shoulders, parabolic arc, three hills, spikes, etc.",
    "typical_timeframe": "Daily to weekly",
    "example_symbols": ["AAPL", "TSLA"]
  },
  "Exotic": {
    "title": "Exotic Patterns",
    "description": "Dragon, Sea‑Horse, Scallops – less common but high‑impact formations.",
    "typical_timeframe": "Weekly to monthly",
    "example_symbols": ["GOLD", "CRUDE_OIL"]
  },
  "Event": {
    "title": "Event Patterns",
    "description": "Gaps, dead‑cat bounce, island reversal – reactions to news or market gaps.",
    "typical_timeframe": "Intraday to daily",
    "example_symbols": ["SPY", "NIFTY50"]
  }
}
```

## Usage Example (Python)
```python
from antigravity import load_skill
skill = load_skill('trading_patterns_skill')
print(skill.list_pattern_categories())
info = skill.get_pattern_info('Harmonic')
print(info['description'])
```
