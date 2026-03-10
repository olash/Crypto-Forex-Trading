import os
import uuid
import time
from db import supabase



def test_trade(user_id):
    """Fetches risk settings from Supabase, simulates a trade, writes the 'Success' log to trade_logs."""
    print("Fetching risk settings...")
    response = supabase.table("risk_settings").select("*").eq("user_id", user_id).execute()
    settings = response.data[0] if response.data else None
    
    if not settings:
        print("No risk settings found for user.")
        return

    print(f"Risk Settings fetched: {settings}")
    
    # Simulate trade logic
    print("Simulating a trade (Checking position size against rules)...")
    trade_size = 1000.0
    if trade_size > settings["max_position_size"]:
        print("Trade rejected: exceeds max position size.")
        status = "Failed"
    else:
        print("Trade approved.")
        status = "Success"
        
    # Write to trade_logs
    print(f"Writing '{status}' log to trade_logs...")
    log_entry = {
        "user_id": user_id,
        "symbol": "BTC/USD",
        "side": "BUY",
        "amount": trade_size,
        "price": 50000.0,
        "status": status
    }
    
    supabase.table("trade_logs").insert(log_entry).execute()
    print("Trade log written successfully.")

    # Show the logs
    logs_resp = supabase.table("trade_logs").select("*").eq("user_id", user_id).execute()
    print("Current trade logs:")
    for log in logs_resp.data:
        print(log)

if __name__ == "__main__":
    print("Starting Test Engine...")
    uid = "48dcb24b-33ee-45fe-9558-8ba7a78e2780"
    test_trade(uid)
