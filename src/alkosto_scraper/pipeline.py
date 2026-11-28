"""Pipeline ETL: extrae (Scrapy) -> transforma -> guarda CSV/JSON + histórico.

Uso:
    python -m alkosto_scraper.pipeline                # scraping real
    python -m alkosto_scraper.pipeline --offline      # usa el snapshot de la EA1
    python -m alkosto_scraper.pipeline --estricto     # falla si la API no responde
"""
import argparse
import json
import logging
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config
from .transform import a_dataframe

log = logging.getLogger("pipeline")


def ejecutar_spider():
    """Corre el spider en un proceso Scrapy y devuelve la lista de registros."""
    from scrapy.crawler import CrawlerProcess

    from .spider import AlgoliaSpider

    with tempfile.TemporaryDirectory() as tmp:
        salida = Path(tmp) / "crudo.json"
        proceso = CrawlerProcess(settings={
            "FEEDS": {str(salida): {"format": "json", "encoding": "utf8"}},
            "LOG_LEVEL": "INFO",
        })
        proceso.crawl(AlgoliaSpider)
        proceso.start()
        if not salida.exists():
            return []
        return json.loads(salida.read_text(encoding="utf-8") or "[]")


def cargar_snapshot(ruta=None):
    ruta = Path(ruta or config.SNAPSHOT)
    return json.loads(ruta.read_text(encoding="utf-8"))


def guardar(df, data_dir, fuente, ahora=None):
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    ahora = ahora or datetime.now(timezone.utc)
    fecha = ahora.strftime("%Y-%m-%d")

    df.to_csv(data_dir / config.CSV_PRODUCTOS, index=False, encoding="utf-8")
    df.to_json(data_dir / config.JSON_PRODUCTOS, orient="records",
               force_ascii=False, indent=1)

    # Histórico: una fila por SKU y fecha (se reemplaza si se corre dos veces el mismo día)
    hist_path = data_dir / config.CSV_HISTORICO
    nuevo = df[["sku", "modelo", "precio_final"]].assign(fecha=fecha)
    if hist_path.exists():
        previo = pd.read_csv(hist_path, dtype={"sku": str})
        previo = previo[previo["fecha"] != fecha]
        nuevo = pd.concat([previo, nuevo], ignore_index=True)
    nuevo.to_csv(hist_path, index=False)

    meta = {"fecha_extraccion": ahora.isoformat(timespec="seconds"),
            "fuente": fuente, "productos": int(len(df))}
    (data_dir / config.METADATA).write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta


def ejecutar(data_dir=None, offline=False, estricto=False, extractor=ejecutar_spider):
    data_dir = data_dir or config.DATA_DIR
    fuente = "snapshot_ea1"
    registros = []
    if not offline:
        try:
            registros = extractor()
            fuente = "api_algolia"
        except Exception as exc:  # red caída, cambios en la API, etc.
            log.warning("Fallo la extracción: %s", exc)
            registros = []
    if not registros:
        if estricto and not offline:
            raise RuntimeError("La API no devolvió productos (modo estricto)")
        log.warning("Usando snapshot de respaldo de la EA1")
        registros = cargar_snapshot()
        fuente = "snapshot_ea1"
    df = a_dataframe(registros)
    if df.empty:
        raise RuntimeError("No hay productos válidos después de la limpieza")
    ahora = (datetime.fromisoformat(config.SNAPSHOT_FECHA)
             if fuente == "snapshot_ea1" else None)
    meta = guardar(df, data_dir, fuente, ahora)
    log.info("Guardados %s productos (%s) en %s", meta["productos"], fuente, data_dir)
    return meta


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--estricto", action="store_true")
    p.add_argument("--data-dir", default=None)
    a = p.parse_args(argv)
    try:
        meta = ejecutar(a.data_dir, offline=a.offline, estricto=a.estricto)
    except RuntimeError as exc:
        log.error(str(exc))
        return 1
    print(json.dumps(meta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
