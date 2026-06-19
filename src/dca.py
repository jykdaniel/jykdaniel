"""Orquestación del DCA: recorre las compras programadas y las ejecuta."""

from __future__ import annotations

import logging

from .broker import BinanceBroker, BrokerError, OrderResult
from .config import Config


def run_dca(config: Config, logger: logging.Logger) -> list[OrderResult]:
    """
    Ejecuta todas las compras activas de la configuración.

    Si config.dry_run es True, no se envían órdenes reales: solo se simula y
    se registra el resultado. Las órdenes que fallen se registran pero no
    interrumpen al resto.
    """
    broker = BinanceBroker(config.credentials)

    entorno = "TESTNET" if broker.testnet else "REAL"
    modo = "SIMULACIÓN (dry-run)" if config.dry_run else "EJECUCIÓN"
    logger.info("Iniciando DCA | entorno=%s | modo=%s", entorno, modo)

    if not config.active_purchases:
        logger.warning("No hay compras activas en la configuración. Nada que hacer.")
        return []

    results: list[OrderResult] = []
    for purchase in config.active_purchases:
        try:
            if config.dry_run:
                result = broker.simulate_buy(purchase.symbol, purchase.amount)
            else:
                result = broker.buy_quote_amount(purchase.symbol, purchase.amount)
        except BrokerError as exc:
            logger.error("✗ %s: %s", purchase.symbol, exc)
            continue

        prefijo = "≈ (simulado)" if result.simulated else "✓ comprado"
        logger.info(
            "%s %s | gastado=%.2f | cantidad=%.8f | precio=%.2f | orden=%s",
            prefijo,
            result.symbol,
            result.spent,
            result.quantity,
            result.price,
            result.order_id,
        )
        results.append(result)

    total_gastado = sum(r.spent for r in results)
    logger.info(
        "DCA finalizado | órdenes=%d/%d | total gastado=%.2f",
        len(results),
        len(config.active_purchases),
        total_gastado,
    )
    return results
