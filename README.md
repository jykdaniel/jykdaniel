# Bot de inversión automática programada (DCA) para Binance

Automatiza tus compras recurrentes en Binance con la estrategia **DCA**
(*Dollar-Cost Averaging*): invertir un monto fijo de forma periódica, sin
intentar adivinar el mejor momento del mercado. El bot se ejecuta una vez por
corrida y está pensado para programarse con **cron** (Linux/Mac) o el
**Programador de tareas** (Windows).

> ⚠️ **Aviso**: este software opera con dinero real si lo conectas a una cuenta
> real de Binance. Empieza siempre en **testnet** y en **modo simulación
> (`dry_run`)**. Tú eres responsable de tus operaciones. Esto no es asesoría
> financiera.

## Cómo funciona

1. Lees tus credenciales de la API de Binance desde un archivo `.env`.
2. Defines qué comprar y cuánto en `config.yaml` (p. ej. 15 USDT de BTC y
   10 USDT de ETH).
3. Cada vez que se ejecuta, el bot coloca una orden de compra a mercado por el
   monto fijo indicado (usando `quoteOrderQty`, así gastas exactamente esa
   cantidad).
4. Cron se encarga de ejecutarlo "según lo programado".

## Instalación

```bash
# 1. Crear y activar un entorno virtual
python3 -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Crear los archivos de configuración a partir de las plantillas
cp .env.example .env
cp config.example.yaml config.yaml
```

## Configuración

### Credenciales (`.env`)

1. En Binance, ve a **Perfil → Gestión de API** y crea una clave.
2. Habilita **solo** *Enable Spot & Margin Trading*. **No** habilites retiros.
3. Restringe el acceso por IP siempre que puedas.
4. Pega `BINANCE_API_KEY` y `BINANCE_API_SECRET` en `.env`.
5. Deja `BINANCE_TESTNET=true` mientras pruebas.

> Para la testnet de Binance (spot), genera claves específicas en
> <https://testnet.binance.vision>. Las claves de la cuenta real **no**
> funcionan en testnet y viceversa.

### Qué comprar (`config.yaml`)

```yaml
dry_run: true          # true = solo simula; ponlo en false para operar
purchases:
  - symbol: BTCUSDT    # par de trading
    amount: 15         # cuánto gastar, en la moneda "quote" (USDT)
    enabled: true
  - symbol: ETHUSDT
    amount: 10
    enabled: true
log_dir: logs
```

## Uso manual

```bash
# Simulación (no envía órdenes), respeta dry_run del config:
python -m src.main

# Forzar ejecución real (envía órdenes si la cuenta no es testnet):
python -m src.main --live

# Usar otro archivo de configuración:
python -m src.main --config mi_config.yaml
```

Empieza siempre con `dry_run: true`. Cuando los logs muestren lo que esperas,
cambia a `dry_run: false` (o usa `--live`) primero en **testnet** y, solo
después, en real.

## Programarlo con cron (Linux/Mac)

El script `run_dca.sh` activa el entorno virtual y ejecuta el bot desde la
carpeta del proyecto.

```bash
# Editar la tabla de cron
crontab -e
```

Añade una línea según la frecuencia que quieras. Ejemplos:

```cron
# Todos los días a las 09:00
0 9 * * * /ruta/al/proyecto/run_dca.sh >> /ruta/al/proyecto/logs/cron.log 2>&1

# Todos los lunes a las 08:30 (DCA semanal)
30 8 * * 1 /ruta/al/proyecto/run_dca.sh >> /ruta/al/proyecto/logs/cron.log 2>&1

# El día 1 de cada mes a las 10:00 (DCA mensual)
0 10 1 * * /ruta/al/proyecto/run_dca.sh >> /ruta/al/proyecto/logs/cron.log 2>&1
```

Para operar en real desde cron, edita `config.yaml` (`dry_run: false`) o pasa
`--live` al final de la línea de cron.

> Ayuda para crear expresiones cron: <https://crontab.guru>

## Programarlo en Windows (Programador de tareas)

1. Abre el **Programador de tareas** → *Crear tarea básica*.
2. Define el desencadenador (diario, semanal, etc.).
3. En *Acción*, ejecuta:
   `C:\ruta\al\proyecto\.venv\Scripts\python.exe`
   con argumentos: `-m src.main --config config.yaml`
   e *Iniciar en*: `C:\ruta\al\proyecto`.

## Logs

Cada ejecución escribe en consola y en `logs/dca-AAAA-MM-DD.log`, con el monto
gastado, la cantidad recibida, el precio y el ID de la orden (o `SIMULADO` en
dry-run).

## Pruebas

```bash
pip install pytest
pytest
```

Las pruebas usan un bróker falso, así que **no** se conectan a Binance ni
ejecutan órdenes reales.

## Estructura del proyecto

```
.
├── src/
│   ├── config.py          # Carga/valida config.yaml y credenciales .env
│   ├── broker.py          # Adaptador de Binance (precios y órdenes)
│   ├── dca.py             # Orquesta las compras programadas
│   ├── logging_setup.py   # Logging a consola y archivo
│   └── main.py            # Punto de entrada (CLI), una corrida por ejecución
├── tests/
│   └── test_dca.py        # Pruebas con bróker simulado
├── config.example.yaml    # Plantilla de configuración
├── .env.example           # Plantilla de credenciales
├── run_dca.sh             # Lanzador para cron
└── requirements.txt
```

## Seguridad

- Nunca subas `.env` ni `config.yaml` al repositorio (ya están en
  `.gitignore`).
- Usa claves de API **sin** permiso de retiro y con restricción por IP.
- Prueba siempre en testnet y en modo simulación antes de usar dinero real.
