"""Indicadores técnicos de cada ETF. Son informativos: los modelos no los usan."""

import pandas as pd

from retiro import cargar_precios
from variables import ANIO, TRIMESTRE

MERCADO = "SPY"   # con quién se compara la beta
DIAS_RSI = 14
MEDIAS = (20, 50, 200)
PLAZOS = {"1 día": 1, "1 semana": 5, "1 mes": 21, "3 meses": 63, "6 meses": 126, "1 año": 252}


def rendimientos(cierre):
    """Cuánto ganó o perdió en cada plazo. None si faltan datos."""
    resultado = {
        nombre: float(cierre.iloc[-1] / cierre.iloc[-1 - dias] - 1) if len(cierre) > dias else None
        for nombre, dias in PLAZOS.items()
    }
    anteriores = cierre[cierre.index.year < cierre.index[-1].year]
    resultado["En el año"] = (
        float(cierre.iloc[-1] / anteriores.iloc[-1] - 1) if len(anteriores) else None
    )
    return resultado


def rango_52_semanas(cierre):
    """Máximo y mínimo del último año, y qué tan lejos está el precio de cada uno."""
    if len(cierre) < ANIO:
        return None
    ultimo, anio = cierre.iloc[-1], cierre.tail(ANIO)
    return {
        "maximo": float(anio.max()),
        "minimo": float(anio.min()),
        "desde_maximo": float(ultimo / anio.max() - 1),
        "desde_minimo": float(ultimo / anio.min() - 1),
    }


def media_movil(cierre, dias):
    """SMA: precio promedio de los últimos días, para cada fecha."""
    return cierre.rolling(dias).mean()


def rsi(cierre, dias=DIAS_RSI):
    """RSI de Wilder, de 0 a 100: compara las subidas con las bajadas recientes."""
    if len(cierre) <= dias:
        return None
    cambio = cierre.diff()

    def promedio(valores):
        # Empieza con un promedio simple y luego da más peso a lo reciente
        valores = valores.copy()
        valores.iloc[dias] = valores.iloc[1:dias + 1].mean()
        return valores.iloc[dias:].ewm(alpha=1 / dias, adjust=False).mean().iloc[-1]

    subidas, bajadas = promedio(cambio.clip(lower=0)), promedio(-cambio.clip(upper=0))
    if subidas + bajadas == 0:
        return 50.0   # el precio no se movió
    return float(100 * subidas / (subidas + bajadas))


def volatilidad(cierre, dias):
    """Cuánto se movió el precio, en términos anuales, igual que en los modelos."""
    if len(cierre) <= dias:
        return None
    return float(cierre.pct_change(fill_method=None).tail(dias).std() * ANIO ** 0.5)


def beta(cierre, mercado):
    """Cuánto se mueve el ETF cuando el mercado se mueve 1 %, en el último año."""
    diario = pd.concat([cierre, mercado], axis=1, keys=["etf", "mercado"])
    diario = diario.dropna().pct_change(fill_method=None).dropna().tail(ANIO)
    if len(diario) < ANIO:
        return None
    return float(diario["etf"].cov(diario["mercado"]) / diario["mercado"].var())


def calcular(precios, simbolo):
    """Reúne todos los indicadores de un ETF. Usa None cuando faltan datos."""
    cierre = precios[simbolo].dropna()
    medias = {dias: media_movil(cierre, dias).iloc[-1] for dias in MEDIAS}
    return {
        "fecha": cierre.index[-1].date().isoformat(),
        "cierre": float(cierre.iloc[-1]),
        "rendimientos": rendimientos(cierre),
        "rango_52": rango_52_semanas(cierre),
        "sma": {dias: None if pd.isna(m) else float(m) for dias, m in medias.items()},
        "rsi": rsi(cierre),
        "vol_3m": volatilidad(cierre, TRIMESTRE),
        "vol_12m": volatilidad(cierre, ANIO),
        "beta": beta(cierre, precios[MERCADO]),
    }


def main():
    precios = cargar_precios()
    for simbolo in ("SPY", "GLD", "BND"):
        i = calcular(precios, simbolo)
        print(f"{simbolo} al {i['fecha']}: ${i['cierre']:.2f}")
        print("  Rendimientos:", ", ".join(f"{n} {r:+.1%}" for n, r in i["rendimientos"].items()))
        r = i["rango_52"]
        print(f"  52 semanas: ${r['minimo']:.2f} a ${r['maximo']:.2f} "
              f"({r['desde_maximo']:+.1%} desde el máximo)")
        print("  SMA:", ", ".join(f"{d} días ${m:.2f}" for d, m in i["sma"].items()))
        print(f"  RSI {i['rsi']:.0f} | volatilidad 3m {i['vol_3m']:.1%}, 12m {i['vol_12m']:.1%} "
              f"| beta {i['beta']:.2f}")


if __name__ == "__main__":
    main()
