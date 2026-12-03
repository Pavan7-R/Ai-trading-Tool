# ============================================================
# AI TradePro - News Sentiment Analyser (Lightweight Lexicon)
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import re
import yfinance as yf
from modules.data_fetcher import resolve_symbol

BULLISH_WORDS = {
    'surge': 0.6, 'surges': 0.6, 'rally': 0.6, 'rallies': 0.6, 'gain': 0.4,
    'gains': 0.4, 'jump': 0.5, 'jumps': 0.5, 'soar': 0.7, 'soars': 0.7,
    'bullish': 0.7, 'upgrade': 0.6, 'upgraded': 0.6, 'outperform': 0.6,
    'buy': 0.5, 'beat': 0.5, 'beats': 0.5, 'strong': 0.4, 'growth': 0.4,
    'profit': 0.4, 'profits': 0.4, 'record': 0.4, 'high': 0.3, 'highs': 0.3,
    'breakout': 0.5, 'boost': 0.4, 'boom': 0.5, 'positive': 0.4, 'rise': 0.35,
    'rises': 0.35, 'rising': 0.35, 'win': 0.4, 'wins': 0.4, 'expansion': 0.4,
    'dividend': 0.3, 'rebound': 0.4, 'recovery': 0.4, 'upside': 0.45,
}

BEARISH_WORDS = {
    'fall': -0.4, 'falls': -0.4, 'drop': -0.45, 'drops': -0.45, 'plunge': -0.7,
    'plunges': -0.7, 'slump': -0.6, 'slumps': -0.6, 'crash': -0.8, 'bearish': -0.7,
    'downgrade': -0.6, 'downgraded': -0.6, 'underperform': -0.6, 'sell': -0.5,
    'miss': -0.5, 'misses': -0.5, 'weak': -0.45, 'loss': -0.5, 'losses': -0.5,
    'decline': -0.45, 'declines': -0.45, 'low': -0.3, 'lows': -0.3, 'warning': -0.5,
    'risk': -0.3, 'fear': -0.4, 'cut': -0.4, 'cuts': -0.4, 'negative': -0.4,
    'downside': -0.45, 'tumble': -0.6, 'tumbles': -0.6, 'layoff': -0.4,
    'layoffs': -0.4, 'debt': -0.3, 'probe': -0.4, 'lawsuit': -0.45, 'fraud': -0.8,
}


def _clean(text: str) -> str:
    return re.sub(r'[^a-zA-Z0-9 .,!?]', ' ', text or '')


def _score_text(text: str) -> float:
    tokens = re.findall(r'[a-z]+', (text or '').lower())
    if not tokens:
        return 0.0
    total = 0.0
    hits = 0
    for tok in tokens:
        if tok in BULLISH_WORDS:
            total += BULLISH_WORDS[tok]
            hits += 1
        elif tok in BEARISH_WORDS:
            total += BEARISH_WORDS[tok]
            hits += 1
    if hits == 0:
        return 0.0
    return max(-1.0, min(1.0, total / max(1, hits ** 0.5)))


def analyze_news_sentiment(symbol: str) -> dict:
    """
    Analyse news sentiment for a symbol using financial lexicon scoring.
    """
    sym = resolve_symbol(symbol)
    try:
        ticker = yf.Ticker(sym)
        news = []
        try:
            news = ticker.news or []
        except Exception:
            pass

        if not news and '.' not in sym and not sym.startswith('^'):
            sym_ns = f"{sym}.NS"
            try:
                ticker_ns = yf.Ticker(sym_ns)
                news = ticker_ns.news or []
                if news:
                    sym = sym_ns
            except Exception:
                pass

        if not news:
            return {
                'overall_sentiment': 'Neutral',
                'score': 0.0,
                'articles': [],
                'summary': 'No recent news found.',
            }

        articles = []
        scores = []

        for item in news[:15]:
            # yfinance news items may nest title inside 'content' on newer versions
            content = item.get('content', {}) if isinstance(item, dict) else {}
            raw_title = item.get('title') or content.get('title') or ''
            publisher = item.get('publisher') or (content.get('provider') or {}).get('displayName', '')
            title = _clean(raw_title)
            if not title.strip():
                continue
            polarity = _score_text(title)
            scores.append(polarity)
            if polarity > 0.05:
                sent = 'Bullish'
            elif polarity < -0.05:
                sent = 'Bearish'
            else:
                sent = 'Neutral'
            articles.append({
                'title':     raw_title,
                'publisher': publisher,
                'sentiment': sent,
                'score':     round(polarity, 3),
            })

        avg = float(sum(scores) / len(scores)) if scores else 0.0
        if avg > 0.05:
            overall = 'Bullish'
        elif avg < -0.05:
            overall = 'Bearish'
        else:
            overall = 'Neutral'

        bull = sum(1 for a in articles if a['sentiment'] == 'Bullish')
        bear = sum(1 for a in articles if a['sentiment'] == 'Bearish')
        neut = sum(1 for a in articles if a['sentiment'] == 'Neutral')
        total = len(articles)

        summary = (f"{bull} Bullish, {bear} Bearish, {neut} Neutral "
                   f"out of {total} recent articles.")

        return {
            'overall_sentiment': overall,
            'score':    round(avg, 3),
            'articles': articles[:10],
            'summary':  summary,
        }

    except Exception as e:
        print(f"[analyze_news_sentiment] Error for {symbol}: {e}")
        return {
            'overall_sentiment': 'Neutral',
            'score': 0.0,
            'articles': [],
            'summary': f'Error: {str(e)}',
        }
