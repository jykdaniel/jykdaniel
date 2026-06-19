"""Punto de entrada del bot. Pensado para ejecutarse una vez por cron."""

from __future__ import annotations

import argparse
import sys

from .config import ConfigError, load_config
from .dca import run_dca
from .logging_setup import setup_logging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bot de inversión automática programada (DCA) para Binance."
    )
    parser.add_argument(
        "-c",
        "--config",
        default="config.yaml",
        help="Ruta al archivo de configuración (por defecto: config.yaml).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Fuerza la ejecución real, ignorando dry_run del archivo de config. "
        "Úsalo con cuidado: enviará órdenes reales si la cuenta no es testnet.",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Error de configuración: {exc}", file=sys.stderr)
        return 2

    if args.live:
        config.dry_run = False

    logger = setup_logging(config.log_dir)
    try:
        run_dca(config, logger)
    except Exception as exc:  # noqa: BLE001 - registrar cualquier fallo inesperado
        logger.exception("Fallo inesperado durante el DCA: %s", exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
