"""Transformación y limpieza de los registros extraídos (fase CRISP-DM:
preparación de datos). Todas las funciones son puras para poder probarlas
sin conexión a internet."""
import re
from urllib.parse import quote, urljoin

import pandas as pd

from . import config

COLUMNAS = [
    "sku", "nombre", "modelo", "almacenamiento_gb", "color", "precio",
    "precio_final", "descuento_pct", "ahorro", "stock", "disponible", "url",
]

_RE_MODELO = re.compile(
    r"(iPhone\s+(?:Air|Duo|\d+[a-z]?(?:\s+(?:Pro\s+Max|Pro|Plus|Air|Mini))?))",
    re.IGNORECASE)
_RE_GB = re.compile(r"(\d+)\s*(GB|TB)", re.IGNORECASE)


def como_texto(v):
    """Devuelve el primer valor escalar como texto (Algolia mezcla str/list/dict)."""
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return como_texto(v[0]) if v else None
    if isinstance(v, dict):
        return como_texto(next(iter(v.values()), None))
    return str(v)


def como_lista(v):
    """Une listas en un texto separado por comas."""
    if v is None:
        return None
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v)


def limpiar_texto(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    return " ".join(str(v).replace("\xa0", " ").split()) or None


def hit_a_registro(h, pagina):
    """Convierte un 'hit' crudo de Algolia en el registro de la EA1."""
    url = h.get("url_es_string")
    return {
        "Pagina": pagina,
        "SKU": h.get("code_string") or h.get("objectID"),
        "Nombre": h.get("name_text_es"),
        "Marca": como_texto(h.get("brand_string_mv")) or h.get("marca_text"),
        "Precio (COP)": h.get("pricevalue_cop_double"),
        "Precio con descuento": h.get("discountprice_double"),
        "Descuento": h.get("percentagediscount_string"),
        "Almacenamiento": como_lista(h.get("memoria-interna_string_mv")),
        "Color": como_lista(h.get("color_string_mv")),
        "Disponibilidad": h.get("stocklevelstatus_string"),
        "Stock": h.get("stocklevel_int"),
        "Visible": h.get("visible_boolean"),
        "URL": urljoin(config.BASE_URL, url) if url else None,
    }


def extraer_modelo(nombre):
    if not nombre:
        return None
    texto = limpiar_texto(nombre)
    reacond = re.search(r"reacondicionad", texto, re.IGNORECASE)
    texto = re.sub(r"\s*reacondicionad[oa]s?", "", texto, flags=re.IGNORECASE)
    m = _RE_MODELO.search(texto)
    if not m:
        return None
    modelo = "iPhone" + " ".join(m.group(1).split())[6:]
    return modelo + " (Reacond.)" if reacond else modelo


def extraer_gb(texto):
    if not texto:
        return None
    m = _RE_GB.search(str(texto))
    if not m:
        return None
    valor = int(m.group(1))
    return valor * 1024 if m.group(2).upper() == "TB" else valor


def a_numero(v):
    try:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def limpiar_registro(r):
    """Normaliza un registro crudo a las columnas de análisis."""
    nombre = limpiar_texto(r.get("Nombre"))
    precio = a_numero(r.get("Precio (COP)"))
    desc = a_numero(r.get("Precio con descuento"))
    precio_final = desc if desc and precio and desc < precio else precio
    ahorro = (precio - precio_final) if precio and precio_final else 0.0
    pct = round(100 * ahorro / precio, 1) if precio else 0.0
    sku = limpiar_texto(r.get("SKU"))
    url = r.get("URL") or (f"{config.BASE_URL}/search?text={quote(sku)}" if sku else None)
    stock = a_numero(r.get("Stock"))
    return {
        "sku": sku,
        "nombre": nombre,
        "modelo": extraer_modelo(nombre),
        "almacenamiento_gb": extraer_gb(r.get("Almacenamiento")) or extraer_gb(nombre),
        "color": limpiar_texto(r.get("Color")),
        "precio": precio,
        "precio_final": precio_final,
        "descuento_pct": pct,
        "ahorro": ahorro,
        "stock": int(stock) if stock is not None else None,
        "disponible": r.get("Disponibilidad") == "inStock",
        "url": url,
    }


def a_dataframe(registros):
    """Limpia, deduplica por SKU y descarta filas sin precio."""
    filas = [limpiar_registro(r) for r in registros]
    df = pd.DataFrame(filas, columns=COLUMNAS)
    if df.empty:
        return df
    df = df.dropna(subset=["sku", "precio_final"])
    df = df.drop_duplicates(subset="sku", keep="first")
    return df.sort_values("precio_final").reset_index(drop=True)
