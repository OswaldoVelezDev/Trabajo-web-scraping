import pytest

from alkosto_scraper import transform as t


@pytest.mark.parametrize("valor,esperado", [
    (None, None), ("a", "a"), (["x", "y"], "x"), ([], None), ({"k": "v"}, "v"), (5, "5"),
])
def test_como_texto(valor, esperado):
    assert t.como_texto(valor) == esperado


def test_como_lista():
    assert t.como_lista(["a", "b"]) == "a, b"
    assert t.como_lista(None) is None
    assert t.como_lista(3) == "3"


def test_hit_a_registro(hit):
    r = t.hit_a_registro(hit, 0)
    assert r["SKU"] == "123"
    assert r["Marca"] == "APPLE"
    assert r["URL"] == "https://www.alkosto.com/iphone-17/p/123"


@pytest.mark.parametrize("nombre,modelo", [
    ("iPhone 18 Pro Max 256GB 5G Negro", "iPhone 18 Pro Max"),
    ("iPhone\xa017 Pro\xa0Max 256GB", "iPhone 17 Pro Max"),
    ("iPhone 17e 256GB 5G Rosa", "iPhone 17e"),
    ("iPhone 15 128 GB 5G Azul", "iPhone 15"),
    ("iPhone Air 512GB 5G Azul Cielo", "iPhone Air"),
    ("iPhone Reacondicionado 16 128GB 5G Rosa", "iPhone 16 (Reacond.)"),
    ("Cargador USB-C", None), (None, None),
])
def test_extraer_modelo(nombre, modelo):
    assert t.extraer_modelo(nombre) == modelo


@pytest.mark.parametrize("texto,gb", [
    ("256 GB", 256), ("1 TB", 1024), ("sin dato", None), (None, None),
])
def test_extraer_gb(texto, gb):
    assert t.extraer_gb(texto) == gb


def test_limpiar_registro_con_descuento(hit):
    r = t.limpiar_registro(t.hit_a_registro(hit, 0))
    assert r["precio_final"] == 4800000.0
    assert r["descuento_pct"] == 20.0
    assert r["ahorro"] == 1200000.0
    assert r["disponible"] is True
    assert r["almacenamiento_gb"] == 256


def test_limpiar_registro_sin_url_usa_busqueda():
    r = t.limpiar_registro({"SKU": "999", "Nombre": "iPhone 15", "Precio (COP)": 10})
    assert r["url"].endswith("search?text=999")
    assert r["descuento_pct"] == 0.0


def test_descuento_invalido_se_ignora():
    r = t.limpiar_registro({"SKU": "1", "Precio (COP)": 100, "Precio con descuento": 150})
    assert r["precio_final"] == 100


def test_a_numero():
    assert t.a_numero("12") == 12.0
    assert t.a_numero("abc") is None
    assert t.a_numero(float("nan")) is None


def test_a_dataframe_deduplica_y_ordena(registros):
    df = t.a_dataframe(registros + registros[:3])
    assert len(df) == 59
    assert df["sku"].is_unique
    assert df["precio_final"].is_monotonic_increasing
    assert list(df.columns) == t.COLUMNAS


def test_a_dataframe_vacio():
    assert t.a_dataframe([]).empty
