"""Separa los ejemplos por fecha: el pasado para entrenar y lo reciente para probar."""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta principal del proyecto
TABLA = RAIZ / "data" / "tabla.csv"

PARTE_ENTRENAR = 0.75   # el corte deja cerca del 25 % más reciente para probar
DIAS_LIBRES = 100       # las metas miran 3 meses adelante; este hueco evita mezclas


def cargar_tabla():
    return pd.read_csv(TABLA, parse_dates=["fecha"])


def dividir(tabla):
    """Devuelve (entrenar, probar) sin que sus fechas se mezclen."""
    corte = tabla["fecha"].quantile(PARTE_ENTRENAR)
    entrenar = tabla[tabla["fecha"] < corte - pd.Timedelta(days=DIAS_LIBRES)]
    probar = tabla[tabla["fecha"] >= corte]
    return entrenar, probar
