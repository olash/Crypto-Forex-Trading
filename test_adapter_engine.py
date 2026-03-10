import os
from base_engine import BaseTradingEngine
from db import supabase

def setup_test_keys_and_schema(user_id: str):
    """
    Ensure the user has an API key in 'api_keys' list for testing.
    """
    try:
        # 1. Ensure user exists in public.users to satisfy foreign keys
        print("Ensuring user exists in public.users...")
        supabase.table("users").upsert({
            "id": user_id,
            "email": f"testuser_{user_id}@example.com"
        }).execute()
        
        # 2. Check if they have an API key for Binance
        res = supabase.table("api_keys").select("*").eq("user_id", user_id).eq("exchange", "Binance").execute()
        if not res.data:
            print("Inserting dummy Binance API key for test user...")
            supabase.table("api_keys").insert({
                "user_id": user_id,
                "exchange": "Binance",
                "api_key": "dummy_api_key_123",
                "secret_key": "dummy_secret_key_456"
            }).execute()
        
        # Just in case risk_settings need to be injected again:
        res = supabase.table("risk_settings").select("*").eq("user_id", user_id).execute()
        if not res.data:
             supabase.table("risk_settings").insert({
                "user_id": user_id,
                 "max_drawdown_pct": 5.0,
                 "max_position_size": 10000.0
             }).execute()
        
    except Exception as e:
        print(f"Setup test data error (ignoring and proceeding): {e}")


if __name__ == "__main__":
    print("--- Starting Trading Engine Adapter Test ---")
    
    # We use the same UID injected previously
    test_uid = "48dcb24b-33ee-45fe-9558-8ba7a78e2780"
    setup_test_keys_and_schema(test_uid)
    
    engine = BaseTradingEngine()
    
    print("\n--- Simulating Binance Crypto Trade ---")
    # Simulate risking $1500 USD on Bitcoin
    crypto_result = engine.execute_trade(
        user_id=test_uid,
        exchange="Binance",
        symbol="BTCUSDT",
        side="BUY",
        risk_usd=1500.0
    )
    print(f"Crypto Result: {crypto_result}")
    
    print("\n--- Testing Supabase DB Output ---")
    try:
        logs = supabase.table("trade_logs").select("*").eq("user_id", test_uid).order("created_at", desc=True).limit(1).execute()
        print(f"Latest trade log from DB: {logs.data}")
    except Exception as e:
        print(f"Failed to fetch DB logs: {e}")
