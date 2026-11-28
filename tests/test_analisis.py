import pandas as pd

from alkosto_scraper import analisis
from alkosto_scraper.transform import a_dataframe


def test_resumen(registros):
    r = analisis.resumen(a_dataframe(registros))
    assert r["productos"] == 59
    assert r["precio_min"] <= r["precio_promedio"] <= r["precio_max"]
    assert r["con_descuento"] > 0


def test_resumen_vacio():
    assert analisis.resumen(pd.DataFrame())["productos"] == 0
    assert analisis.por_modelo(pd.DataFrame()) == []
    assert analisis.top_descuentos(pd.DataFrame()) == []


def test_por_modelo(registros):
    modelos = analisis.por_modelo(a_dataframe(registros))
    nombres = [m["modelo"] for m in modelos]
    assert "iPhone 18 Pro Max" in nombres
    assert sum(m["productos"] for m in modelos) <= 59


def test_top_descuentos_ordenado(registros):
    top = analisis.top_descuentos(a_dataframe(registros), n=3)
    assert len(top) <= 3
    pcts = [p["descuento_pct"] for p in top]
    assert pcts == sorted(pcts, reverse=True)


def test_filtrar(registros):
    df = a_dataframe(registros)
    assert (analisis.filtrar(df, modelo="iphone 15")["modelo"] == "iPhone 15").all()
    assert (analisis.filtrar(df, max_precio=4_000_000)["precio_final"] <= 4_000_000).all()
    assert (analisis.filtrar(df, solo_descuento=True)["descuento_pct"] > 0).all()


def test_variacion_historica():
    h = pd.DataFrame({"fecha": ["2026-11-02", "2026-11-02", "2026-11-09"],
                      "precio_final": [10, 20, 30]})
    assert analisis.variacion_historica(h) == [
        {"fecha": "2026-11-02", "precio_final": 15.0},
        {"fecha": "2026-11-09", "precio_final": 30.0}]
    assert analisis.variacion_historica(None) == []
