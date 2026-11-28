import json

import pandas as pd
import pytest

from alkosto_scraper import pipeline


def test_offline_genera_archivos(tmp_path):
    meta = pipeline.ejecutar(tmp_path, offline=True)
    assert meta["fuente"] == "snapshot_ea1"
    assert meta["productos"] == 59
    for f in ["productos.csv", "productos.json", "historico.csv", "metadata.json"]:
        assert (tmp_path / f).exists()


def test_usa_extractor(tmp_path, registros):
    meta = pipeline.ejecutar(tmp_path, extractor=lambda: registros[:10])
    assert meta["fuente"] == "api_algolia"
    assert meta["productos"] == 10


def test_fallback_si_la_api_falla(tmp_path):
    def roto():
        raise ConnectionError("sin red")
    assert pipeline.ejecutar(tmp_path, extractor=roto)["fuente"] == "snapshot_ea1"


def test_estricto_falla_sin_datos(tmp_path):
    with pytest.raises(RuntimeError):
        pipeline.ejecutar(tmp_path, estricto=True, extractor=lambda: [])


def test_historico_no_duplica_el_mismo_dia(tmp_path):
    pipeline.ejecutar(tmp_path, offline=True)
    pipeline.ejecutar(tmp_path, offline=True)
    h = pd.read_csv(tmp_path / "historico.csv")
    assert len(h) == 59 and h["fecha"].nunique() == 1


def test_main_cli(tmp_path, capsys):
    assert pipeline.main(["--offline", "--data-dir", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["productos"] == 59


def test_main_estricto_devuelve_error(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "ejecutar_spider", lambda: [])
    monkeypatch.setattr(pipeline.ejecutar, "__defaults__",
                        (None, False, False, lambda: []))
    assert pipeline.main(["--estricto", "--data-dir", str(tmp_path)]) == 1
