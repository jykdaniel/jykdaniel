"""Pruebas de la lógica de configuración y DCA (sin tocar Binance real)."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from src.broker import OrderResult
from src.config import (
    Config,
    ConfigError,
    Credentials,
    Purchase,
    _parse_purchases,
)
from src.dca import run_dca


def _fake_config(dry_run: bool = True) -> Config:
    return Config(
        dry_run=dry_run,
        purchases=[
            Purchase(symbol="BTCUSDT", amount=15, enabled=True),
            Purchase(symbol="ETHUSDT", amount=10, enabled=True),
            Purchase(symbol="SOLUSDT", amount=5, enabled=False),
        ],
        log_dir="logs",
        credentials=Credentials(api_key="k", api_secret="s", testnet=True),
    )


def test_active_purchases_excluye_deshabilitadas():
    config = _fake_config()
    activos = config.active_purchases
    assert [p.symbol for p in activos] == ["BTCUSDT", "ETHUSDT"]


def test_parse_purchases_normaliza_simbolo_y_monto():
    purchases = _parse_purchases([{"symbol": " btcusdt ", "amount": "12.5"}])
    assert purchases[0].symbol == "BTCUSDT"
    assert purchases[0].amount == 12.5
    assert purchases[0].enabled is True


def test_parse_purchases_rechaza_monto_no_positivo():
    with pytest.raises(ConfigError):
        _parse_purchases([{"symbol": "BTCUSDT", "amount": 0}])


def test_parse_purchases_rechaza_lista_vacia():
    with pytest.raises(ConfigError):
        _parse_purchases([])


class _FakeBroker:
    """Bróker falso para no llamar a la API real durante las pruebas."""

    testnet = True

    def __init__(self, *_args, **_kwargs):
        self.simulated_calls = []
        self.real_calls = []

    def simulate_buy(self, symbol, quote_amount):
        self.simulated_calls.append((symbol, quote_amount))
        price = 100.0
        return OrderResult(
            symbol=symbol,
            spent=quote_amount,
            quantity=quote_amount / price,
            price=price,
            order_id="SIMULADO",
            simulated=True,
        )

    def buy_quote_amount(self, symbol, quote_amount):
        self.real_calls.append((symbol, quote_amount))
        price = 100.0
        return OrderResult(
            symbol=symbol,
            spent=quote_amount,
            quantity=quote_amount / price,
            price=price,
            order_id="123",
            simulated=False,
        )


def test_run_dca_dry_run_solo_simula(monkeypatch):
    fake = _FakeBroker()
    monkeypatch.setattr("src.dca.BinanceBroker", lambda *a, **k: fake)

    results = run_dca(_fake_config(dry_run=True), logging.getLogger("test"))

    assert len(results) == 2
    assert all(r.simulated for r in results)
    assert fake.simulated_calls == [("BTCUSDT", 15), ("ETHUSDT", 10)]
    assert fake.real_calls == []


def test_run_dca_live_envia_ordenes_reales(monkeypatch):
    fake = _FakeBroker()
    monkeypatch.setattr("src.dca.BinanceBroker", lambda *a, **k: fake)

    results = run_dca(_fake_config(dry_run=False), logging.getLogger("test"))

    assert len(results) == 2
    assert all(not r.simulated for r in results)
    assert fake.real_calls == [("BTCUSDT", 15), ("ETHUSDT", 10)]
