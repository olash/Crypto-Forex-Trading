import os
import time
from celery_app import celery_app
from tasks import friday_kill_switch

def test_kill_switch():
    print("--- Testing Friday Kill-Switch Manually ---")
    
    # We execute the task synchronously for the test script
    # In production, Celery Beat handles this automatically
    result = friday_kill_switch.apply()
    
    print(f"\nTask Result: {result.result}")
    
    print("\n--- Verifying Supabase Trade Logs ---")
    from db import supabase
    try:
        # Check for the latest 'Closed via Kill-Switch' log
        logs = supabase.table("trade_logs").select("*").eq("status", "Closed via Kill-Switch").order("created_at", desc=True).limit(1).execute()
        if logs.data:
            print("SUCCESS! Found Kill-Switch log in Supabase:")
            print(logs.data[0])
        else:
            print("No Kill-Switch logs found.")
    except Exception as e:
        print(f"Failed to fetch DB logs: {e}")

if __name__ == "__main__":
    # Ensure Redis is running locally, otherwise celery might hang if it tries to connect (though apply() usually runs locally)
    test_kill_switch()
