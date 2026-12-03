# ============================================================
# AI TradePro - News Sentiment Analyser
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
from textblob import TextBlob
import re


def _clean(text: str) -> str:
    return re.sub(r'[^a-zA-Z0-9 .,!?]', ' ', text or '')


from modules.data_fetcher import resolve_symbol


def analyze_news_sentiment(symbol: str) -> dict:
    """
    Analyse news sentiment for a symbol using TextBlob.

    Returns:
        overall_sentiment: 'Bullish' | 'Bearish' | 'Neutral'
        score: float -1 to 1
        articles: list of {title, sentiment, score, publisher}
        summary: str
    """
    sym = resolve_symbol(symbol)
    try:
        ticker  = yf.Ticker(sym)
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
        scores   = []

        for item in news[:15]:
            title = _clean(item.get('title', ''))
            if not title:
                continue
            polarity = TextBlob(title).sentiment.polarity
            scores.append(polarity)
            if polarity > 0.05:
                sent = 'Bullish'
            elif polarity < -0.05:
                sent = 'Bearish'
            else:
                sent = 'Neutral'
            articles.append({
                'title':     item.get('title', ''),
                'publisher': item.get('publisher', ''),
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

        bull  = sum(1 for a in articles if a['sentiment'] == 'Bullish')
        bear  = sum(1 for a in articles if a['sentiment'] == 'Bearish')
        neut  = sum(1 for a in articles if a['sentiment'] == 'Neutral')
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
