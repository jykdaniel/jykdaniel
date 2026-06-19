"""Configuración del logging: a consola y a un archivo rotativo por día."""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path


def setup_logging(log_dir: str | Path) -> logging.Logger:
    """Crea un logger que escribe en consola y en logs/dca-AAAA-MM-DD.log."""
    logger = logging.getLogger("dca")
    logger.setLevel(logging.INFO)

    # Evita duplicar handlers si se llama más de una vez.
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(
        log_path / f"dca-{date.today().isoformat()}.log", encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
