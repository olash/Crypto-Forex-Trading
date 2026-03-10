import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from db import supabase

def calculate_features(df: pd.DataFrame) -> pd.DataFrame:
    """Calculates ATR and Rolling Volume for the RandomForest model."""
    # Simple ATR (Average True Range) approximation for demonstration
    df['high_low'] = df['high'] - df['low']
    df['high_close'] = np.abs(df['high'] - df['close'].shift())
    df['low_close'] = np.abs(df['low'] - df['close'].shift())
    df['tr'] = df[['high_low', 'high_close', 'low_close']].max(axis=1)
    df['atr'] = df['tr'].rolling(window=14).mean()
    
    # Rolling Volume
    df['vol_ma'] = df['volume'].rolling(window=14).mean()
    
    # Returns for volatility
    df['returns'] = df['close'].pct_change()
    df['volatility'] = df['returns'].rolling(window=14).std()
    
    return df.dropna()

def train_dummy_model():
    """Trains a simple Random Forest Classifier to output market state."""
    # Dummy data generation for training
    np.random.seed(42)
    n_samples = 1000
    
    data = {
        'atr': np.random.uniform(10, 100, n_samples),
        'vol_ma': np.random.uniform(1000, 50000, n_samples),
        'volatility': np.random.uniform(0.001, 0.05, n_samples)
    }
    df = pd.DataFrame(data)
    
    # Define arbitrary rules for dummy labels
    # 0 = Low Volatility, 1 = Trending, 2 = High Volatility
    conditions = [
        (df['volatility'] > 0.03) & (df['atr'] > 70),
        (df['volatility'] <= 0.03) & (df['volatility'] > 0.01) & (df['vol_ma'] > 25000)
    ]
    choices = [2, 1]
    df['label'] = np.select(conditions, choices, default=0)
    
    X = df[['atr', 'vol_ma', 'volatility']]
    y = df['label']
    
    clf = RandomForestClassifier(n_estimators=10, random_state=42)
    clf.fit(X, y)
    return clf

def detect_regime():
    """Fetches recent market data, calculates features, and predicts state."""
    print("[AI Regime] Fetching market data & analyzing state...")
    
    # In a real app, fetch live OHLCV data from Binance/Oanda here.
    # We'll generate a dummy "recent" dataframe simulating high volatility.
    recent_data = {
        'high': [50000, 51000, 52000, 53000, 58000, 51000, 48000, 55000, 56000, 49000, 45000, 47000, 51000, 59000, 60000],
        'low':  [49000, 50000, 51000, 52000, 48000, 47000, 46000, 47000, 50000, 48000, 44000, 44000, 46000, 50000, 52000],
        'close':[49500, 50500, 51500, 52500, 51000, 48000, 47000, 54000, 51000, 48500, 44500, 46500, 50500, 58500, 57000],
        'volume': np.random.uniform(30000, 80000, 15)
    }
    df = pd.DataFrame(recent_data)
    df = calculate_features(df)
    
    if df.empty:
        print("[AI Regime] Not enough data to calculate features.")
        return "Unknown"
        
    clf = train_dummy_model()
    
    # Predict on the latest row
    latest_features = df[['atr', 'vol_ma', 'volatility']].iloc[-1:]
    prediction = clf.predict(latest_features)[0]
    
    states = {0: "Low Volatility", 1: "Trending", 2: "High Volatility"}
    state_str = states.get(prediction, "Unknown")
    
    print(f"[AI Regime] Detected Current State: {state_str}")
    
    # UPSERT to Supabase global_market_state table
    # We use a hardcoded id '1' so there's always just one global state row
    try:
        supabase.table("global_market_state").upsert({
            "id": 1,
            "state": state_str
        }).execute()
        print("[AI Regime] Upserted state to global_market_state.")
    except Exception as e:
        print(f"[AI Regime] Failed to upsert to Supabase: {e}")
        
    return state_str

if __name__ == "__main__":
    detect_regime()
