# ============================================================
# AI TradePro - ML Price Predictor
# Uses RandomForest + XGBoost to predict next-day direction
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score
import joblib
import os

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False


MODELS_DIR = os.path.join(os.path.dirname(__file__), '..', 'models')
os.makedirs(MODELS_DIR, exist_ok=True)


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


from modules.data_fetcher import resolve_symbol


def predict_next_day(symbol: str) -> dict:
    """
    Predict next-day price direction using RandomForest.

    Returns:
        direction: 'UP' | 'DOWN'
        probability: float 0-1
        predicted_change_pct: float
        model_accuracy: float
        features_used: list[str]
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

        df = _make_features(df).dropna()

        if len(df) < 50:
            return _default_prediction('Not enough history (need 50+ rows)')

        X = df[FEATURES].values
        y = df['target'].values

        split  = int(len(X) * 0.8)
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]

        scaler  = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test  = scaler.transform(X_test)

        model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
        model.fit(X_train, y_train)

        accuracy = float(accuracy_score(y_test, model.predict(X_test)))

        # Predict on the most recent data point
        last_X   = scaler.transform(X[-1].reshape(1, -1))
        pred     = model.predict(last_X)[0]
        proba    = float(model.predict_proba(last_X)[0][pred])
        direction = 'UP' if pred == 1 else 'DOWN'

        # Rough predicted change based on recent average
        recent_changes = df['returns_1d'].tail(20)
        avg_up   = float(recent_changes[recent_changes > 0].mean() * 100)
        avg_down = float(recent_changes[recent_changes < 0].mean() * 100)
        predicted_change = avg_up if direction == 'UP' else avg_down

        return {
            'symbol':              symbol,
            'direction':           direction,
            'probability':         round(proba, 4),
            'predicted_change_pct': round(predicted_change, 2),
            'model_accuracy':      round(accuracy, 4),
            'features_used':       FEATURES,
        }

    except Exception as e:
        print(f"[predict_next_day] Error for {symbol}: {e}")
        return _default_prediction(str(e))


def _default_prediction(reason: str) -> dict:
    return {
        'direction':           'UNKNOWN',
        'probability':         0.5,
        'predicted_change_pct': 0.0,
        'model_accuracy':      0.0,
        'features_used':       FEATURES,
        'error':               reason,
    }
