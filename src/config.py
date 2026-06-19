"""Carga y validación de la configuración del bot."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv


@dataclass
class Purchase:
    """Una compra programada de un activo."""

    symbol: str
    amount: float
    enabled: bool = True


@dataclass
class Credentials:
    """Credenciales y entorno de la API de Binance."""

    api_key: str
    api_secret: str
    testnet: bool


@dataclass
class Config:
    """Configuración completa del bot."""

    dry_run: bool
    purchases: list[Purchase]
    log_dir: str
    credentials: Credentials = field(repr=False)

    @property
    def active_purchases(self) -> list[Purchase]:
        """Devuelve solo las compras habilitadas."""
        return [p for p in self.purchases if p.enabled]


class ConfigError(Exception):
    """Error de configuración (archivo ausente o valores inválidos)."""


def _load_yaml(config_path: Path) -> dict:
    if not config_path.exists():
        raise ConfigError(
            f"No se encontró el archivo de configuración: {config_path}\n"
            "Copia 'config.example.yaml' a 'config.yaml' y edítalo."
        )
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ConfigError("El archivo de configuración debe ser un mapa YAML.")
    return data


def _parse_purchases(raw_purchases: object) -> list[Purchase]:
    if not isinstance(raw_purchases, list) or not raw_purchases:
        raise ConfigError("La clave 'purchases' debe ser una lista no vacía.")

    purchases: list[Purchase] = []
    for index, item in enumerate(raw_purchases):
        if not isinstance(item, dict):
            raise ConfigError(f"La compra #{index + 1} debe ser un mapa YAML.")

        symbol = item.get("symbol")
        amount = item.get("amount")

        if not isinstance(symbol, str) or not symbol.strip():
            raise ConfigError(f"La compra #{index + 1} no tiene un 'symbol' válido.")

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            raise ConfigError(
                f"La compra '{symbol}' tiene un 'amount' inválido: {amount!r}."
            )
        if amount <= 0:
            raise ConfigError(f"La compra '{symbol}' debe tener un 'amount' mayor que 0.")

        purchases.append(
            Purchase(
                symbol=symbol.strip().upper(),
                amount=amount,
                enabled=bool(item.get("enabled", True)),
            )
        )
    return purchases


def _load_credentials() -> Credentials:
    """Lee las credenciales desde variables de entorno (.env)."""
    load_dotenv()

    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    testnet = os.getenv("BINANCE_TESTNET", "true").strip().lower() in {"1", "true", "yes"}

    if not api_key or not api_secret:
        raise ConfigError(
            "Faltan BINANCE_API_KEY o BINANCE_API_SECRET.\n"
            "Copia '.env.example' a '.env' y rellena tus credenciales."
        )

    return Credentials(api_key=api_key, api_secret=api_secret, testnet=testnet)


def load_config(config_path: str | Path = "config.yaml") -> Config:
    """Carga la configuración desde YAML y las credenciales desde el entorno."""
    data = _load_yaml(Path(config_path))

    return Config(
        dry_run=bool(data.get("dry_run", True)),
        purchases=_parse_purchases(data.get("purchases")),
        log_dir=str(data.get("log_dir", "logs")),
        credentials=_load_credentials(),
    )
