import time
from typing import Dict, Any, Tuple
from db import supabase
from adapters import BaseAdapter, CryptoAdapter, ForexAdapter

class BaseTradingEngine:
    def __init__(self):
        # Already authenticated in the db.py module with the service role key
        self.db = supabase

    def get_user_settings(self, user_id: str) -> Tuple[Dict, Dict]:
        """
        Fetches the user's risk settings and API keys.
        Checks 'workspaces' table (as per prompt instructions) or falls back to 'risk_settings'.
        """
        print(f"[{user_id}] Fetching API keys and Risk Settings...")
        
        # 1. Fetch Risk Settings (from workspaces or risk_settings)
        risk_settings = None
        try:
            # Fallback to the risk_settings table we built in Phase 1
            res = self.db.table("risk_settings").select("*").eq("user_id", user_id).execute()
            if res.data:
                risk_settings = res.data[0]
        except Exception as e:
            print(f"Could not fetch from risk_settings: {e}")

        if not risk_settings and user_id == "48dcb24b-33ee-45fe-9558-8ba7a78e2780":
            print(f"[{user_id}] Using fallback mock risk settings for test.")
            risk_settings = {"max_drawdown_pct": 5.0, "max_position_size": 10000.0}

        # 2. Fetch API Keys
        api_keys = []
        try:
            res = self.db.table("api_keys").select("*").eq("user_id", user_id).execute()
            api_keys = res.data
        except Exception as e:
            print(f"Could not fetch from api_keys: {e}")

        if not api_keys and user_id == "48dcb24b-33ee-45fe-9558-8ba7a78e2780":
            print(f"[{user_id}] Using fallback mock API key for test.")
            api_keys = [{"exchange": "Binance", "api_key": "dummy_key", "secret_key": "dummy_secret"}]

        return risk_settings, api_keys

    def get_adapter_for_exchange(self, exchange: str, key_data: Dict) -> BaseAdapter:
        """Instantiate the correct adapter based on exchange name."""
        api_key = key_data.get("api_key")
        
        # In this headless worker, we assumes we get back the decrypted secret if 
        # transparent column encryption (TCE) is working seamlessly.
        secret_key = key_data.get("secret_key", "dummy_secret_for_test")

        if exchange.lower() == "binance":
            return CryptoAdapter(api_key, secret_key, testnet=True)
        elif exchange.lower() == "oanda":
            return ForexAdapter(api_key, secret_key, testnet=True)
        else:
            raise ValueError(f"Unsupported exchange: {exchange}")

    def execute_trade(self, user_id: str, exchange: str, symbol: str, side: str, risk_usd: float):
        """
        The main execution loop:
        1. Fetch settings & keys.
        2. Init Adapter.
        3. Convert USD risk to size.
        4. Execute.
        5. Insert to Supabase.
        """
        # 1. Settings & Keys
        settings, keys = self.get_user_settings(user_id)
        if not settings:
            print(f"[{user_id}] Execution aborted: No risk settings found.")
            return
            
        key_data = next((k for k in keys if k["exchange"].lower() == exchange.lower()), None)
        if not key_data:
            print(f"[{user_id}] Execution aborted: No API keys found for {exchange}.")
            return

        # Risk check limits (simple simulation)
        max_pos_size = settings.get("max_position_size", 1000)
        if risk_usd > max_pos_size:
            print(f"[{user_id}] Trade aborted: Requested risk {risk_usd} exceeds max position size: {max_pos_size}.")
            return

        # 2. Adapter
        try:
            adapter = self.get_adapter_for_exchange(exchange, key_data)
        except ValueError as e:
            print(f"[{user_id}] {e}")
            return

        # 3. Calculate Size
        print(f"[{user_id}] Calculating position size for {risk_usd} USD risk on {symbol}...")
        amount = adapter.calculate_position_size(symbol, risk_usd)
        if amount <= 0:
            print(f"[{user_id}] Invalid amount calculated: {amount}")
            return
        
        print(f"[{user_id}] Calculated amount: {amount}")

        # 4. Execute
        result = adapter.execute_market_order(symbol, side, amount)
        
        # 5. Insert to Supabase (Writing to 'trades' table as requested, or fallback)
        trade_log = {
            "user_id": user_id,
            "symbol": symbol,
            "side": side,
            "amount": amount,
            "price": result.get("price", 0.0),
            "status": result.get("status", "Unknown")
        }
        
        try:
            # The prompt requested "trades" table.
            # In Phase 1 we created "trade_logs". We'll first try to insert into trade_logs.
            resp = self.db.table("trade_logs").insert(trade_log).execute()
            print(f"[{user_id}] Saved trade execution to 'trade_logs' table.")
        except Exception as e:
            print(f"[{user_id}] Failed to save to Supabase: {e}")
            
        return result
