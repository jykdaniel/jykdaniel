# Planificador de Inversiones Automáticas

Una herramienta sencilla (sin dependencias externas) para **invertir
automáticamente según un calendario**, al estilo *dollar-cost averaging* (DCA):
defines cuánto, en qué activo y con qué frecuencia, y el planificador ejecuta
las órdenes cuando corresponde.

## ¿Qué hace?

- Define **planes de inversión recurrentes**: monto fijo, activo y frecuencia
  (diaria, semanal o mensual).
- Calcula automáticamente la **próxima fecha de ejecución** de cada plan.
- Ejecuta las órdenes que están **pendientes** (`run`) o corre de forma
  **continua** revisando en un intervalo (`loop`).
- Lleva un **historial** de cada ejecución (precio, cantidad, estado).
- Persiste todo en un archivo JSON legible (`investments.json`).

El motor de ejecución habla con un **broker** a través de una interfaz
(`Broker`). Se incluye un `SimulatedBroker` (broker de papel) para que el
sistema funcione de extremo a extremo sin una cuenta real. Para operar de
verdad, implementa `Broker.buy()` contra tu API real (Alpaca, IBKR, un exchange
cripto, etc.) sin tocar la lógica de planificación.

## Uso rápido

```bash
# Crear un plan: 100 USD en VOO cada lunes
python -m investing add --symbol VOO --amount 100 --frequency weekly --day-of-week 0

# Crear un plan: 50 USD en BTC el día 1 de cada mes
python -m investing add --symbol BTC --amount 50 --frequency monthly --day-of-month 1

# Ver los planes y su próxima ejecución
python -m investing list

# Ejecutar ahora todo lo que esté pendiente
python -m investing run

# Correr en segundo plano revisando cada hora
python -m investing loop --interval 3600

# Ver el historial de ejecuciones
python -m investing history
```

Otros comandos: `pause <id>`, `resume <id>`, `remove <id>`.
Usa `--db ruta.json` para elegir dónde guardar el estado.

### Frecuencias

| Frecuencia | Parámetro relevante                    |
|------------|----------------------------------------|
| `daily`    | —                                      |
| `weekly`   | `--day-of-week` (0=lunes … 6=domingo)  |
| `monthly`  | `--day-of-month` (1..31, se ajusta al último día en meses cortos) |

## Automatización real

`run` es **idempotente por día**: un plan que ya se ejecutó no se vuelve a
ejecutar hasta su próxima fecha (porque `last_run` avanza y se persiste). Por
eso puedes invocarlo con seguridad desde un cron sin riesgo de duplicar
órdenes:

```cron
# Revisar planes pendientes todos los días a las 9:00
0 9 * * *  cd /ruta/al/proyecto && python -m investing run >> scheduler.log 2>&1
```

O dejarlo corriendo como proceso con `python -m investing loop`.

## Diseño

```
investing/
├── models.py      # InvestmentPlan, Execution, Frequency
├── schedule.py    # cálculo de próxima ejecución / "¿toca ahora?"
├── broker.py      # interfaz Broker + SimulatedBroker (papel)
├── store.py       # persistencia JSON atómica
├── scheduler.py   # motor que ejecuta los planes pendientes
└── cli.py         # interfaz de línea de comandos
```

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Aviso

El `SimulatedBroker` usa precios simulados y **no** ejecuta operaciones reales.
Esto es software educativo/de ejemplo, no asesoría financiera. Antes de conectar
un broker real, prueba exhaustivamente en su entorno *paper/sandbox*.
