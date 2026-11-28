"""Configuración central del proyecto (fuente, rutas y parámetros)."""
import os
from pathlib import Path

# --- Fuente de datos: índice Algolia público que usa alkosto.com ---
APP_ID = "QX5IPS1B1Q"
# Llave de búsqueda pública (solo lectura) que el sitio expone en el navegador.
API_KEY = os.getenv(
    "ALGOLIA_API_KEY",
    "ODNiNzFhOTg5MWEyNWYxZGIyMmMyODFjYjNkMWU3NjVhNjUzYzgzZWUwMjkwODI3NmM4MDli"
    "NTY4OTEzODc5NCZmaWx0ZXJzPWF2YWlsYWJsZUJ1eUJ1dE5vdFZpc2libGVfYm9vbGVhbiUz"
    "QWZhbHNl",
)
INDICE = "alkostoIndexAlgoliaPRD"
ENDPOINT = f"https://{APP_ID.lower()}-dsn.algolia.net/1/indexes/{INDICE}/query"
BASE_URL = "https://www.alkosto.com"

# Categoría iPhone usada desde la EA1
FILTRO_CATEGORIA = "allcategories_string_mv:BI_M009_ALKOS"
PAGINAS = int(os.getenv("SCRAPER_PAGINAS", "3"))
HITS_POR_PAGINA = int(os.getenv("SCRAPER_HITS", "25"))

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# --- Rutas ---
RAIZ = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", RAIZ / "data"))
SNAPSHOT = DATA_DIR / "snapshot_ea1.json"
# Fecha real en que se extrajo el snapshot (EA1, Colab)
SNAPSHOT_FECHA = "2026-10-19T22:51:00+00:00"
CSV_PRODUCTOS = "productos.csv"
JSON_PRODUCTOS = "productos.json"
CSV_HISTORICO = "historico.csv"
METADATA = "metadata.json"
