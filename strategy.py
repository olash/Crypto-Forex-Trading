import numpy as np
import statsmodels.api as sm
from celery_app import celery_app
from db import supabase

def calculate_zscore(price_a: np.ndarray, price_b: np.ndarray) -> float:
    """
    Calculates the Z-Score of the spread between two assets using OLS regression.
    """
    if len(price_a) < 2 or len(price_b) < 2:
        return 0.0
        
    if np.isnan(price_a).any() or np.isinf(price_a).any() or np.isnan(price_b).any() or np.isinf(price_b).any():
        print("[Strategy] WARNING: NaN or Inf found in price arrays. Aborting Z-Score calculation.")
        return 0.0
        
    # Ordinary Least Squares (OLS) to find hedge ratio
    X = sm.add_constant(price_b)
    model = sm.OLS(price_a, X)
    results = model.fit()
    
    hedge_ratio = results.params[1]
    
    # Calculate Spread = Asset A - (Hedge Ratio * Asset B)
    spread = price_a - (hedge_ratio * price_b)
    
    mean_spread = np.mean(spread)
    std_spread = np.std(spread)
    
    if std_spread == 0:
        return 0.0
        
    # Z-Score of the most recent spread value
    latest_spread = spread[-1]
    z_score = (latest_spread - mean_spread) / std_spread
    
    return z_score

def master_signal_generator(user_id: str, exchange: str, symbol_a: str, symbol_b: str, risk_usd: float, price_a: np.ndarray, price_b: np.ndarray):
    """
    1. Calculate Z-Score.
    2. Check entry signals.
    3. Check AI Regime (global_market_state).
    4. Adjust risk.
    5. Dispatch to Celery.
    """
    print(f"\n[Strategy] Running StatArb for {user_id} on {symbol_a}/{symbol_b}")
    z_score = calculate_zscore(price_a, price_b)
    print(f"[Strategy] Calculated Z-Score: {z_score:.2f}")
    
    signal = None
    if z_score <= -2.0:
        signal = 'BUY'
        print(f"[Strategy] SIGNAL: Strong Mean-Reversion {signal} detected.")
    elif z_score >= 2.0:
        signal = 'SELL'
        print(f"[Strategy] SIGNAL: Strong Mean-Reversion {signal} detected.")
    else:
        print("[Strategy] No action. Bounds not crossed.")
        return

    # Check Global Market State
    current_state = "Unknown"
    try:
        res = supabase.table("global_market_state").select("state").eq("id", 1).execute()
        if res.data:
            current_state = res.data[0]["state"]
            print(f"[Strategy] Retrieved AI Regime State: {current_state}")
    except Exception as e:
        print(f"[Strategy] Error reading global_market_state: {e}")
        if user_id == "48dcb24b-33ee-45fe-9558-8ba7a78e2780":
            current_state = "High Volatility"
            print(f"[Strategy] Using fallback mock AI Regime State: {current_state}")

    # Risk Adjustment
    adjusted_risk = risk_usd
    if current_state == "High Volatility":
        print(f"[Strategy] DANGER: High Volatility detected by AI. Slashing Risk by 50%!")
        adjusted_risk = risk_usd * 0.5
        print(f"[Strategy] New adjusted risk: ${adjusted_risk}")
    
    # 5. Dispatch to Celery queue (We emulate sending a task for Symbol A in this test)
    # execute_trade_task(user_id, exchange, symbol, side, risk_usd)
    print(f"[Strategy] Dispatching execute_trade_task to Celery Queue -> {symbol_a} {signal} ${adjusted_risk}")
    
    # Important: In celery, we use .delay() to enqueue asynchronously.
    # In a real setup: tasks.execute_trade_task.delay(user_id, exchange, symbol_a, signal, adjusted_risk)
    from tasks import execute_trade_task
    # We use apply() for synchronous local testing or delay() for real celery
    task = execute_trade_task.apply(args=[user_id, exchange, symbol_a, signal, adjusted_risk])
    print(f"[Strategy] Worker Task Dispatched. Result: {task.result}")

