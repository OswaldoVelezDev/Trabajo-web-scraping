# Monitor de precios de iPhone en Alkosto

[![CI](https://github.com/OswaldoVelezDev/Trabajo-web-scraping/actions/workflows/ci.yml/badge.svg)](https://github.com/OswaldoVelezDev/Trabajo-web-scraping/actions/workflows/ci.yml)
[![CD](https://github.com/OswaldoVelezDev/Trabajo-web-scraping/actions/workflows/cd.yml/badge.svg)](https://github.com/OswaldoVelezDev/Trabajo-web-scraping/actions/workflows/cd.yml)

Proyecto del curso **Programación para Análisis de Datos** (IU Digital de Antioquia).

| Evidencia | Qué se construyó |
|---|---|
| EA1 | Spider **Scrapy** contra el índice Algolia de alkosto.com (categoría iPhone) – `notebooks/` |
| EA2 | Refactor a paquete Python, pruebas `pytest`, `flake8`, flujo Git/GitHub |
| **EA3** | **Aplicación web Flask + Docker + pipeline CI/CD con GitHub Actions + despliegue en Render** |

## Arquitectura

```
alkosto.com (Algolia) ──Scrapy──► pipeline ETL ──► data/productos.csv ──► App Flask (Docker) ──► Render
                                   (limpieza)        historico.csv          /  /api/*  /health
```

```
.
├── src/alkosto_scraper/
│   ├── config.py        # fuente, rutas y parámetros
│   ├── spider.py        # spider Scrapy (EA1)
│   ├── transform.py     # limpieza y normalización
│   ├── analisis.py      # indicadores
│   ├── pipeline.py      # ETL: extrae -> limpia -> CSV/JSON/histórico
│   └── web/             # app Flask (dashboard + API REST)
├── tests/               # pruebas unitarias + tests/e2e (prueba de humo)
├── data/                # datos versionados (actualizados por el bot de Actions)
├── Dockerfile · render.yaml · wsgi.py
└── .github/workflows/   # ci.yml · cd.yml
```

## Flujo de trabajo DevOps

1. **Plan / código** – cada cambio se hace en una rama `feature/*` y se abre un *Pull Request* hacia `main`.
2. **CI (`ci.yml`)** – en cada push y PR: `flake8` → `pytest` en Python 3.11 y 3.12 con cobertura mínima de 85 % → `docker build` → prueba de humo E2E contra el contenedor. La regla de protección de `main` exige que CI pase antes de fusionar.
3. **CD (`cd.yml`)** – al fusionar en `main`, cada lunes 12:00 UTC (cron) o manualmente:
   1. `test` – repite lint y pruebas.
   2. `scrape` – ejecuta el spider, valida y guarda `data/*.csv`, los publica como *artifact* y los versiona con un commit del bot.
   3. `build` – construye la imagen y la publica en **GitHub Container Registry** (`latest` y `<sha>`).
   4. `deploy` – entorno `produccion`: dispara el *deploy hook* de **Render**, espera a que `/health` reporte el nuevo commit y corre las pruebas E2E sobre la URL pública.
4. **Operación / monitoreo** – `/health` (estado, nº de productos, fecha de datos, commit, uptime), health check de Render y `HEALTHCHECK` de Docker; si la API de Alkosto falla, el pipeline usa el snapshot de la EA1 y deja una advertencia en el resumen de la ejecución.

## Ejecución local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && pip install -e .
python -m alkosto_scraper.pipeline            # scraping real (usa --offline para el snapshot)
flake8 && pytest --cov
python wsgi.py                                # http://localhost:8000
# o con Docker
docker build -t alkosto-monitor . && docker run -p 8000:8000 alkosto-monitor
```

## Configuración del despliegue (una sola vez)

1. En [Render](https://render.com): **New → Blueprint** → conectar este repositorio (usa `render.yaml`; plan gratuito, `autoDeploy: false`).
2. En Render → servicio → *Settings* → **Deploy Hook**: copiar la URL.
3. En GitHub → *Settings → Secrets and variables → Actions*:
   - Secreto `RENDER_DEPLOY_HOOK_URL` = URL del deploy hook.
   - Variable `RENDER_APP_URL` = `https://alkosto-iphone-monitor.onrender.com` (la URL que asigne Render).
4. GitHub → *Settings → Environments* → crear `produccion` (opcional: revisores requeridos).
5. GitHub → *Settings → Branches* → regla para `main`: requerir PR y los checks `Lint`, `Pruebas` y `Build y prueba del contenedor`.

## API

| Ruta | Descripción |
|---|---|
| `GET /` | Dashboard (filtros `?modelo=` y `?descuento=1`) |
| `GET /api/productos` | Productos (`modelo`, `max_precio`, `descuento=1`) |
| `GET /api/resumen` | KPIs, resumen por modelo, top descuentos e histórico |
| `GET /health` | Estado del servicio (200 / 503) |

Autor: _(nombre del estudiante)_
