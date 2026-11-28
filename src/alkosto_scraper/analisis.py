"""Indicadores que muestra la aplicación web (fase CRISP-DM: evaluación)."""
import pandas as pd


def resumen(df):
    if df.empty:
        return {"productos": 0, "modelos": 0, "precio_min": None,
                "precio_max": None, "precio_promedio": None,
                "con_descuento": 0, "stock_total": 0}
    return {
        "productos": int(len(df)),
        "modelos": int(df["modelo"].nunique()),
        "precio_min": float(df["precio_final"].min()),
        "precio_max": float(df["precio_final"].max()),
        "precio_promedio": round(float(df["precio_final"].mean()), 0),
        "con_descuento": int((df["descuento_pct"] > 0).sum()),
        "stock_total": int(df["stock"].fillna(0).sum()),
    }


def por_modelo(df):
    if df.empty:
        return []
    g = (df.groupby("modelo", dropna=True)
           .agg(productos=("sku", "count"),
                precio_min=("precio_final", "min"),
                precio_promedio=("precio_final", "mean"),
                descuento_max=("descuento_pct", "max"))
           .reset_index()
           .sort_values("precio_min"))
    g["precio_promedio"] = g["precio_promedio"].round(0)
    return g.to_dict(orient="records")


def top_descuentos(df, n=5):
    if df.empty:
        return []
    d = df[df["descuento_pct"] > 0].sort_values("descuento_pct", ascending=False)
    return d.head(n)[["sku", "nombre", "precio", "precio_final",
                      "descuento_pct"]].to_dict(orient="records")


def variacion_historica(historico):
    """Precio promedio por fecha de extracción (para la gráfica de tendencia)."""
    if historico is None or historico.empty:
        return []
    h = (historico.groupby("fecha")["precio_final"].mean().round(0)
         .reset_index().sort_values("fecha"))
    return h.to_dict(orient="records")


def filtrar(df, modelo=None, max_precio=None, solo_descuento=False):
    out = df
    if modelo:
        out = out[out["modelo"].fillna("").str.lower() == modelo.lower()]
    if max_precio is not None:
        out = out[out["precio_final"] <= float(max_precio)]
    if solo_descuento:
        out = out[out["descuento_pct"] > 0]
    return out


def a_registros(df):
    return df.astype(object).where(pd.notna(df), None).to_dict(orient="records")
