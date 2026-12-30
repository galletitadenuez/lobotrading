"""Convierte los precios en variables para los modelos: data/tabla.csv."""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent   # carpeta principal del proyecto
PRECIOS = RAIZ / "data" / "precios.csv"
TABLA = RAIZ / "data" / "tabla.csv"

MES = 21           # días de bolsa en un mes
TRIMESTRE = 63     # días de bolsa en 3 meses
ANIO = 252         # días de bolsa en un año

# Pistas: lo que el modelo puede ver. Solo usan el pasado.
PISTAS = ["vol_3m", "vol_12m", "rend_3m", "rend_12m", "caida_12m"]
# Metas: lo que el modelo debe predecir. Son del futuro, nunca se usan como pista.
METAS = ["vol_futura", "caida_futura"]


def calcular(precios):
    """Recibe una columna de precios por ETF y devuelve todas las variables."""
    diario = precios.pct_change(fill_method=None)   # rendimiento de cada día
    # Volatilidad: cuánto se mueve el precio, expresada en términos anuales
    vol_3m = diario.rolling(TRIMESTRE).std() * ANIO ** 0.5
    vol_12m = diario.rolling(ANIO).std() * ANIO ** 0.5
    # Precio más bajo de los próximos 63 días, sin contar el día de hoy
    minimo_futuro = precios[::-1].rolling(TRIMESTRE).min()[::-1].shift(-1)

    return {
        "vol_3m": vol_3m,
        "vol_12m": vol_12m,
        "rend_3m": precios.pct_change(TRIMESTRE, fill_method=None),
        "rend_12m": precios.pct_change(ANIO, fill_method=None),
        # Distancia al precio más alto del último año (0 = está en su máximo)
        "caida_12m": precios / precios.rolling(ANIO).max() - 1,
        "vol_futura": vol_3m.shift(-TRIMESTRE),                      # meta de regresión
        "caida_futura": (minimo_futuro / precios - 1).clip(upper=0),  # meta de clasificación
    }


def crear_tabla(precios):
    """Toma un ejemplo por mes de cada ETF y descarta los incompletos."""
    columnas = {
        nombre: valores.iloc[::MES].stack()
        for nombre, valores in calcular(precios).items()
    }
    return pd.concat(columnas, axis=1)[PISTAS + METAS].dropna().reset_index()


def main():
    datos = pd.read_csv(PRECIOS, parse_dates=["fecha"])
    precios = datos.pivot(index="fecha", columns="simbolo", values="cierre")
    tabla = crear_tabla(precios)
    tabla.to_csv(TABLA, index=False)
    print("Ejemplos para entrenar:", len(tabla))


if __name__ == "__main__":
    main()
