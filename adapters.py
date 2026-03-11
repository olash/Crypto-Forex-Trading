from abc import ABC, abstractmethod
import math

class BaseAdapter(ABC):
    def __init__(self, api_key, api_secret, testnet=True):
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet

    @abstractmethod
    def get_live_price(self, symbol: str) -> float:
        pass

    @abstractmethod
    def calculate_position_size(self, symbol: str, risk_usd: float) -> float:
        pass

    @abstractmethod
    def check_margin_available(self, symbol: str, amount: float) -> bool:
        """Verifies if the account has enough margin/balance for the trade."""
        pass

    @abstractmethod
    def execute_market_order(self, symbol: str, side: str, amount: float) -> dict:
        pass


class CryptoAdapter(BaseAdapter):
    """
    Adapter for Binance using python-binance.
    Converts USD risk amounts into fractional tokens based on live prices.
    """
    def __init__(self, api_key, api_secret, testnet=True):
        super().__init__(api_key, api_secret, testnet)
        try:
            from binance.client import Client
            self.client = Client(api_key, api_secret, testnet=testnet)
        except ImportError:
            self.client = None
            print("python-binance not installed. Running in mock mode.")

    def get_live_price(self, symbol: str) -> float:
        if self.client:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        else:
            # Mock price
            return 50000.0 if "BTC" in symbol else 2000.0

    def calculate_position_size(self, symbol: str, risk_usd: float) -> float:
        live_price = self.get_live_price(symbol)
        if live_price <= 0:
            return 0.0
        # For crypto, you can buy fractional tokens e.g., 0.002 BTC
        # We assume risk_usd is the total allocation.
        fractional_tokens = risk_usd / live_price
        # Truncate to 4 decimals for simplicity (Binance usually requires specific LOT_SIZE)
        return math.floor(fractional_tokens * 10000) / 10000

    def check_margin_available(self, symbol: str, amount: float) -> bool:
        """Pre-flight check: ensure USDT balance >= required_margin."""
        live_price = self.get_live_price(symbol)
        required_margin = amount * live_price
        print(f"[CryptoAdapter] Performing balance check for ${required_margin}...")
        if self.client:
            try:
                # Assuming USDT is the quote/base currency for risk
                balance_info = self.client.get_asset_balance(asset='USDT')
                if balance_info and float(balance_info['free']) >= required_margin:
                    return True
                else:
                    return False
            except Exception as e:
                print(f"Error checking Binance balance: {e}")
                return False
        # Mock successful balance
        return True

    def execute_market_order(self, symbol: str, side: str, amount: float) -> dict:
        print(f"[CryptoAdapter] Executing {side} for {amount} {symbol}")
        if self.client:
            from binance.enums import SIDE_BUY, SIDE_SELL, ORDER_TYPE_MARKET
            order_side = SIDE_BUY if side.upper() == 'BUY' else SIDE_SELL
            try:
                order = self.client.create_order(
                    symbol=symbol,
                    side=order_side,
                    type=ORDER_TYPE_MARKET,
                    quantity=amount
                )
                return {
                    "status": "Success",
                    "price": float(order.get('fills', [{}])[0].get('price', self.get_live_price(symbol))),
                    "amount": amount,
                    "symbol": symbol,
                    "side": side,
                    "raw_response": order
                }
            except Exception as e:
                error_msg = str(e).lower()
                if "429" in error_msg or "rate limit" in error_msg:
                    return {"status": "Failed", "error": "Rate Limit Exceeded"}
                if "api key" in error_msg or "invalid api-key" in error_msg or "unauthorized" in error_msg:
                    return {"status": "Failed", "error": "Invalid API Key"}
                return {"status": "Failed", "error": str(e)}
        else:
            # Mock execution
            return {
                "status": "Success",
                "price": self.get_live_price(symbol),
                "amount": amount,
                "symbol": symbol,
                "side": side
            }


class ForexAdapter(BaseAdapter):
    """
    Adapter for OANDA using oandapyV20.
    Converts USD risk amounts into Micro-Lots based on live pip values.
    """
    def __init__(self, api_key, api_secret, testnet=True):
        # Oanda typically uses an Access Token and an Account ID. We treat api_key as token, api_secret as account_id
        super().__init__(api_key, api_secret, testnet)
        self.account_id = api_secret
        try:
            import oandapyV20
            environment = "practice" if testnet else "live"
            self.client = oandapyV20.API(access_token=api_key, environment=environment)
        except ImportError:
            self.client = None
            print("oandapyV20 not installed. Running in mock mode.")

    def get_live_price(self, symbol: str) -> float:
        # e.g., EUR_USD
        if self.client:
            import oandapyV20.endpoints.pricing as pricing
            params = {"instruments": symbol}
            r = pricing.PricingInfo(accountID=self.account_id, params=params)
            try:
                rv = self.client.request(r)
                prices = rv.get("prices", [])
                if prices:
                    # avg of bid and ask
                    bid = float(prices[0].get("bids", [{}])[0].get("price", 0))
                    ask = float(prices[0].get("asks", [{}])[0].get("price", 0))
                    if bid and ask:
                        return (bid + ask) / 2
                    return bid or ask
            except Exception as e:
                print(f"Oanda Pricing Error: {e}")
        # Mock price
        return 1.1000

    def calculate_position_size(self, symbol: str, risk_usd: float) -> float:
        # Simplistic conversion: 1 Micro-Lot = 1,000 units. 
        # Standard calculation requires account currency, pip value, stop loss distance.
        # We will assume a naive conversion for demonstration: converting USD position to units.
        live_price = self.get_live_price(symbol)
        if live_price <= 0:
            return 0.0
        # If USD is quote currency, Units = Risk / Price
        # Returns units directly (Oanda expects exact units)
        units = int(risk_usd / live_price)
        return float(units)

    def check_margin_available(self, symbol: str, amount: float) -> bool:
        """Pre-flight check: ensure Oanda Margin Available >= required_margin."""
        live_price = self.get_live_price(symbol)
        required_margin = amount * live_price
        print(f"[ForexAdapter] Performing margin check for ${required_margin}...")
        if self.client:
            import oandapyV20.endpoints.accounts as accounts
            try:
                r = accounts.AccountSummary(self.account_id)
                rv = self.client.request(r)
                margin_avail = float(rv.get("account", {}).get("marginAvailable", 0))
                if margin_avail >= required_margin:
                    return True
                return False
            except Exception as e:
                print(f"Error checking Oanda margin: {e}")
                return False
        # Mock successful balance
        return True
        
    def execute_market_order(self, symbol: str, side: str, amount: float) -> dict:
        print(f"[ForexAdapter] Executing {side} for {amount} {symbol}")
        if self.client:
            import oandapyV20.endpoints.orders as orders
            units = str(int(amount)) if side.upper() == 'BUY' else str(-int(amount))
            order_data = {
                "order": {
                    "units": units,
                    "instrument": symbol,
                    "timeInForce": "FOK",
                    "type": "MARKET",
                    "positionFill": "DEFAULT"
                }
            }
            r = orders.OrderCreate(accountID=self.account_id, data=order_data)
            try:
                rv = self.client.request(r)
                fill_price = float(rv.get("orderFillTransaction", {}).get("price", self.get_live_price(symbol)))
                return {
                    "status": "Success",
                    "price": fill_price,
                    "amount": amount,
                    "symbol": symbol,
                    "side": side,
                    "raw_response": rv
                }
            except Exception as e:
                error_msg = str(e).lower()
                if "429" in error_msg or "rate limit" in error_msg:
                    return {"status": "Failed", "error": "Rate Limit Exceeded"}
                if "401" in error_msg or "unauthorized" in error_msg or "invalid token" in error_msg:
                    return {"status": "Failed", "error": "Invalid API Key"}
                return {"status": "Failed", "error": str(e)}
        else:
            # Mock execution
            return {
                "status": "Success",
                "price": self.get_live_price(symbol),
                "amount": amount,
                "symbol": symbol,
                "side": side
            }

