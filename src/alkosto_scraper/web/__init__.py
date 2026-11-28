"""Aplicación web Flask: dashboard + API REST sobre los datos del scraper."""
import json
import os
import time
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request

from .. import __version__, analisis, config

INICIO = time.time()


def commit_actual():
    """SHA desplegado: Render lo expone como RENDER_GIT_COMMIT; Docker/CI como GIT_SHA."""
    return os.getenv("RENDER_GIT_COMMIT") or os.getenv("GIT_SHA", "local")


def _leer(data_dir):
    data_dir = Path(data_dir)
    csv = data_dir / config.CSV_PRODUCTOS
    df = pd.read_csv(csv, dtype={"sku": str}) if csv.exists() else pd.DataFrame(
        columns=["sku", "nombre", "modelo", "precio", "precio_final",
                 "descuento_pct", "stock"])
    hist_path = data_dir / config.CSV_HISTORICO
    hist = pd.read_csv(hist_path, dtype={"sku": str}) if hist_path.exists() else None
    meta_path = data_dir / config.METADATA
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    return df, hist, meta


def create_app(data_dir=None):
    app = Flask(__name__)
    app.config["DATA_DIR"] = data_dir or config.DATA_DIR
    app.config["JSON_SORT_KEYS"] = False

    @app.template_filter("cop")
    def cop(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "—"
        return "$ {:,.0f}".format(v).replace(",", ".")

    def datos():
        return _leer(app.config["DATA_DIR"])

    @app.get("/")
    def index():
        df, hist, meta = datos()
        modelo = request.args.get("modelo") or None
        solo_desc = request.args.get("descuento") == "1"
        vista = analisis.filtrar(df, modelo=modelo, solo_descuento=solo_desc)
        return render_template(
            "index.html",
            meta=meta,
            resumen=analisis.resumen(df),
            modelos=analisis.por_modelo(df),
            top=analisis.top_descuentos(df),
            productos=analisis.a_registros(vista),
            historico=analisis.variacion_historica(hist),
            modelo_sel=modelo,
            solo_desc=solo_desc,
            version=__version__,
            commit=commit_actual()[:7],
        )

    @app.get("/api/productos")
    def api_productos():
        df, _, _ = datos()
        max_precio = request.args.get("max_precio", type=float)
        vista = analisis.filtrar(df, modelo=request.args.get("modelo"),
                                 max_precio=max_precio,
                                 solo_descuento=request.args.get("descuento") == "1")
        return jsonify(total=len(vista), productos=analisis.a_registros(vista))

    @app.get("/api/resumen")
    def api_resumen():
        df, hist, meta = datos()
        return jsonify(metadata=meta, resumen=analisis.resumen(df),
                       por_modelo=analisis.por_modelo(df),
                       top_descuentos=analisis.top_descuentos(df),
                       historico=analisis.variacion_historica(hist))

    @app.get("/health")
    def health():
        df, _, meta = datos()
        ok = len(df) > 0
        cuerpo = {"status": "ok" if ok else "sin_datos", "productos": int(len(df)),
                  "fecha_datos": meta.get("fecha_extraccion"),
                  "fuente": meta.get("fuente"), "version": __version__,
                  "commit": commit_actual(),
                  "uptime_s": round(time.time() - INICIO, 1)}
        return jsonify(cuerpo), (200 if ok else 503)

    @app.errorhandler(404)
    def no_encontrado(_):
        return jsonify(error="ruta no encontrada"), 404

    return app
