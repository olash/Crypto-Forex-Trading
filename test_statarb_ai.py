import numpy as np
import pandas as pd
from strategy import master_signal_generator

def test_statarb_and_ai():
    print("--- Testing AI Regime Detection & StatArb Core ---")
    
    # We will first force a High Volatility state prediction into Supabase
    # by running the ai_regime detection script.
    from ai_regime import detect_regime
    detected_state = detect_regime()
    
    print("\n--- Generating Dummy Historical Price Data ---")
    # Simulate Asset A and Asset B prices for Z-Score calculation
    # Let's make the spread diverge so it triggers a BUY (< -2.0)
    
    np.random.seed(42)
    # Asset B is stable
    price_b = np.linspace(100, 100, 50) + np.random.normal(0, 1, 50)
    
    # Asset A was tracking B, but recently dropped significantly
    price_a = np.linspace(100, 100, 50) + np.random.normal(0, 1, 50)
    # Force a massive drop at the end to trigger Z-Score < -2.0
    price_a[-1] -= 20 
    
    user_id = "48dcb24b-33ee-45fe-9558-8ba7a78e2780"
    target_risk_usd = 2000.0  # We want to risk $2000
    
    print(f"Target Risk: ${target_risk_usd}")
    
    # Run the master signal generator
    master_signal_generator(
        user_id=user_id,
        exchange="Binance",
        symbol_a="BTCUSDT",
        symbol_b="ETHUSDT",
        risk_usd=target_risk_usd,
        price_a=price_a,
        price_b=price_b
    )
    
if __name__ == "__main__":
    test_statarb_and_ai()
