"""Adaptador para Binance: encapsula la conexión y las órdenes de compra."""

from __future__ import annotations

from dataclasses import dataclass

from binance.client import Client
from binance.exceptions import BinanceAPIException

from .config import Credentials


class BrokerError(Exception):
    """Error al comunicarse con el bróker o al ejecutar una orden."""


@dataclass
class OrderResult:
    """Resultado normalizado de una orden de compra."""

    symbol: str
    spent: float          # cantidad gastada en la moneda quote (p. ej. USDT)
    quantity: float       # cantidad recibida del activo base (p. ej. BTC)
    price: float          # precio medio de ejecución
    order_id: str
    simulated: bool


class BinanceBroker:
    """Envoltura fina sobre python-binance para hacer DCA por monto fijo."""

    def __init__(self, credentials: Credentials):
        self._client = Client(
            api_key=credentials.api_key,
            api_secret=credentials.api_secret,
            testnet=credentials.testnet,
        )
        self.testnet = credentials.testnet

    def get_price(self, symbol: str) -> float:
        """Precio actual del par (para simulación y registro)."""
        try:
            ticker = self._client.get_symbol_ticker(symbol=symbol)
        except BinanceAPIException as exc:
            raise BrokerError(f"No se pudo obtener el precio de {symbol}: {exc.message}")
        return float(ticker["price"])

    def buy_quote_amount(self, symbol: str, quote_amount: float) -> OrderResult:
        """
        Compra a mercado por un monto fijo de la moneda quote.

        Usa 'quoteOrderQty', de modo que se gasta exactamente 'quote_amount'
        (p. ej. 15 USDT) sin tener que calcular la cantidad de base a mano.
        """
        try:
            order = self._client.order_market_buy(
                symbol=symbol,
                quoteOrderQty=quote_amount,
            )
        except BinanceAPIException as exc:
            raise BrokerError(
                f"La orden de compra de {symbol} falló: {exc.message} (código {exc.code})"
            )

        return self._normalize_order(symbol, order)

    def simulate_buy(self, symbol: str, quote_amount: float) -> OrderResult:
        """Calcula lo que se compraría, sin enviar ninguna orden real."""
        price = self.get_price(symbol)
        quantity = quote_amount / price if price > 0 else 0.0
        return OrderResult(
            symbol=symbol,
            spent=quote_amount,
            quantity=quantity,
            price=price,
            order_id="SIMULADO",
            simulated=True,
        )

    @staticmethod
    def _normalize_order(symbol: str, order: dict) -> OrderResult:
        fills = order.get("fills", [])
        quantity = float(order.get("executedQty", 0) or 0)
        spent = float(order.get("cummulativeQuoteQty", 0) or 0)

        # Precio medio ponderado a partir de los "fills" cuando está disponible.
        if fills:
            total_qty = sum(float(f["qty"]) for f in fills)
            total_cost = sum(float(f["qty"]) * float(f["price"]) for f in fills)
            price = total_cost / total_qty if total_qty > 0 else 0.0
        else:
            price = spent / quantity if quantity > 0 else 0.0

        return OrderResult(
            symbol=symbol,
            spent=spent,
            quantity=quantity,
            price=price,
            order_id=str(order.get("orderId", "")),
            simulated=False,
        )
