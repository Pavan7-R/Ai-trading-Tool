# ============================================================
# AI TradePro - ML Price Predictor (Lightweight Pure-NumPy)
# Uses Bagged Decision Stumps + Regularized Logistic Model
# Zero heavy binary dependencies (Vercel-safe < 500 MB)
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np

from modules.data_fetcher import resolve_symbol


def _make_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer features from OHLCV DataFrame."""
    df = df.copy()
    df['returns_1d'] = df['Close'].pct_change(1)
    df['returns_5d'] = df['Close'].pct_change(5)

    # RSI (14)
    delta = df['Close'].diff()
    gain  = delta.clip(lower=0).rolling(14).mean()
    loss  = (-delta.clip(upper=0)).rolling(14).mean()
    df['rsi_14'] = 100 - 100 / (1 + gain / (loss + 1e-10))

    # MACD
    ema12 = df['Close'].ewm(span=12, adjust=False).mean()
    ema26 = df['Close'].ewm(span=26, adjust=False).mean()
    df['macd']        = ema12 - ema26
    df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()

    # Bollinger Band width
    bb_mid         = df['Close'].rolling(20).mean()
    bb_std         = df['Close'].rolling(20).std()
    df['bb_width'] = (bb_std * 2) / (bb_mid + 1e-10)

    # Volume ratio
    avg_vol            = df['Volume'].rolling(20).mean()
    df['volume_ratio'] = df['Volume'] / (avg_vol + 1e-10)

    # Price vs EMA20
    ema20                 = df['Close'].ewm(span=20, adjust=False).mean()
    df['price_vs_ema20']  = df['Close'] / (ema20 + 1e-10) - 1

    # Daily range
    df['high_low_range'] = (df['High'] - df['Low']) / (df['Close'] + 1e-10)

    # Target: 1 if next-day close > today close
    df['target'] = (df['Close'].shift(-1) > df['Close']).astype(int)

    return df


FEATURES = [
    'returns_1d', 'returns_5d', 'rsi_14',
    'macd', 'macd_signal', 'bb_width',
    'volume_ratio', 'price_vs_ema20', 'high_low_range'
]


def _fit_predict_ensemble(X_train: np.ndarray, y_train: np.ndarray,
                          X_test: np.ndarray, X_last: np.ndarray):
    """
    Lightweight pure-NumPy L2-regularized Logistic Regression + Bagged Stumps.
    """
    mean = X_train.mean(axis=0)
    std = X_train.std(axis=0) + 1e-8
    Xtr = (X_train - mean) / std
    Xte = (X_test - mean) / std
    Xla = (X_last - mean) / std

    # 1. L2-regularized Logistic Regression via Newton/GD
    n_features = Xtr.shape[1]
    w = np.zeros(n_features, dtype=float)
    b = 0.0
    lr = 0.15
    reg = 0.05
    for _ in range(250):
        z = np.clip(Xtr @ w + b, -20, 20)
        p = 1.0 / (1.0 + np.exp(-z))
        err = p - y_train
        grad_w = (Xtr.T @ err) / len(y_train) + reg * w
        grad_b = float(err.mean())
        w -= lr * grad_w
        b -= lr * grad_b

    def _logistic_prob(X_in: np.ndarray) -> np.ndarray:
        z = np.clip(X_in @ w + b, -20, 20)
        return 1.0 / (1.0 + np.exp(-z))

    # 2. Bagged Decision Stumps across features
    stumps = []
    for col in range(n_features):
        vals = Xtr[:, col]
        qs = np.quantile(vals, [0.25, 0.5, 0.75])
        best_acc = -1.0
        best_stump = (col, float(qs[1]), 1)
        for thr in qs:
            for polarity in (1, -1):
                preds = ((vals >= thr) if polarity == 1 else (vals < thr)).astype(int)
                acc = float((preds == y_train).mean())
                if acc > best_acc:
                    best_acc = acc
                    best_stump = (col, float(thr), polarity)
        stumps.append(best_stump)

    def _stump_prob(X_in: np.ndarray) -> np.ndarray:
        votes = np.zeros(len(X_in), dtype=float)
        for col, thr, pol in stumps:
            v = ((X_in[:, col] >= thr) if pol == 1 else (X_in[:, col] < thr)).astype(float)
            votes += v
        return votes / len(stumps)

    p_test = 0.6 * _logistic_prob(Xte) + 0.4 * _stump_prob(Xte)
    p_last = float(0.6 * _logistic_prob(Xla)[0] + 0.4 * _stump_prob(Xla)[0])
    return p_test, p_last


def predict_next_day(symbol: str) -> dict:
    """
    Predict next-day price direction using lightweight pure-NumPy ML ensemble.
    """
    sym = resolve_symbol(symbol)
    try:
        df = yf.download(sym, period='2y', interval='1d',
                         progress=False, auto_adjust=True)
        if df.empty and '.' not in sym and not sym.startswith('^'):
            sym = f"{sym}.NS"
            df = yf.download(sym, period='2y', interval='1d', progress=False, auto_adjust=True)

        if df.empty:
            return _default_prediction(f"No price history found for '{symbol}'")

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close', 'High', 'Low'])

        df = _make_features(df).dropna()

        if len(df) < 50:
            return _default_prediction('Not enough history (need 50+ rows)')

        X = df[FEATURES].values.astype(float)
        y = df['target'].values.astype(int)

        split = int(len(X) * 0.8)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        p_test, p_up = _fit_predict_ensemble(X_train, y_train, X_test, X[-1].reshape(1, -1))
        test_preds = (p_test >= 0.5).astype(int)
        accuracy = float((test_preds == y_test).mean()) if len(y_test) else 0.5

        direction = 'UP' if p_up >= 0.5 else 'DOWN'
        proba = p_up if direction == 'UP' else (1.0 - p_up)

        recent_changes = df['returns_1d'].tail(20)
        avg_up = float(recent_changes[recent_changes > 0].mean() * 100) if (recent_changes > 0).any() else 0.5
        avg_down = float(recent_changes[recent_changes < 0].mean() * 100) if (recent_changes < 0).any() else -0.5
        predicted_change = avg_up if direction == 'UP' else avg_down

        return {
            'symbol':               symbol,
            'direction':            direction,
            'probability':          round(float(proba), 4),
            'predicted_change_pct': round(float(predicted_change), 2),
            'model_accuracy':       round(accuracy, 4),
            'features_used':        FEATURES,
        }

    except Exception as e:
        print(f"[predict_next_day] Error for {symbol}: {e}")
        return _default_prediction(str(e))


def _default_prediction(reason: str) -> dict:
    return {
        'direction':            'UNKNOWN',
        'probability':          0.5,
        'predicted_change_pct': 0.0,
        'model_accuracy':       0.0,
        'features_used':        FEATURES,
        'error':                reason,
    }
