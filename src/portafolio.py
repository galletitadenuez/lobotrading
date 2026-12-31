"""Portafolio: sugiere ETF según los temas elegidos y calcula su riesgo."""

import numpy as np
import pandas as pd

from division import cargar_tabla
from etfs import ETF_POR_TEMA, TEMA, TIPO_BONO
from regresion import entrenar_modelo
from retiro import AVISO, cargar_precios, validar_etf
from variables import ANIO, PISTAS, calcular

MIN_SUGERENCIAS, MAX_SUGERENCIAS = 10, 20

# Volatilidad anual máxima de cada perfil. Son límites elegidos por el equipo.
PERFILES = {"conservador": 0.10, "moderado": 0.15, "arriesgado": 0.25}


def pistas_de_hoy(precios):
    """Las pistas más recientes de cada ETF. Omite los que tienen poca historia."""
    variables = calcular(precios)
    return pd.DataFrame({pista: variables[pista].iloc[-1] for pista in PISTAS}).dropna()


def estimar_riesgos(precios, tabla):
    """Volatilidad anual que la regresión espera para los próximos 3 meses."""
    modelo = entrenar_modelo(tabla)   # ya evaluado: ahora aprende de todos los ejemplos
    hoy = pistas_de_hoy(precios)
    return pd.Series(modelo.predict(hoy), index=hoy.index, name="riesgo")


def sugerir(riesgos, temas):
    """Hasta 20 ETF de los temas elegidos, del menor al mayor riesgo estimado.

    Si hay menos de 10, completa con los de menor riesgo de otros temas.
    """
    desconocidos = [t for t in temas if t not in ETF_POR_TEMA]
    if desconocidos or not temas:
        raise ValueError(f"Elige temas de esta lista: {', '.join(ETF_POR_TEMA)}.")
    lista = riesgos.sort_values().to_frame()
    lista["tema"] = lista.index.map(TEMA)
    # Solo los bonos llevan tipo de bono; los demás quedan vacíos
    lista["tipo_bono"] = [TIPO_BONO.get(s, "") for s in lista.index]
    lista["preferido"] = lista["tema"].isin(temas)
    # Reparte los lugares: primero el más estable de cada tema, luego el segundo...
    lista["lugar"] = lista.groupby("tema").cumcount()
    preferidos = lista[lista["preferido"]].sort_values(["lugar", "riesgo"])
    preferidos = preferidos.head(MAX_SUGERENCIAS).sort_values("riesgo")
    faltan = max(0, MIN_SUGERENCIAS - len(preferidos))
    otros = lista[~lista["preferido"]].head(faltan)
    return pd.concat([preferidos, otros]).drop(columns="lugar")


def riesgo_portafolio(precios, riesgos, elegidos):
    """Riesgo conjunto, en partes iguales, según cuánto se mueven juntos los ETF."""
    validar_etf(precios, elegidos)
    correlacion = precios[elegidos].pct_change(fill_method=None).tail(ANIO).corr()
    aporte = riesgos[elegidos].to_numpy() / len(elegidos)
    return float(np.sqrt(aporte @ correlacion.to_numpy() @ aporte))


def revisar_perfil(riesgo, perfil):
    """Indica si el riesgo respeta el límite del perfil elegido."""
    if perfil not in PERFILES:
        raise ValueError(f"Elige un perfil: {', '.join(PERFILES)}.")
    return riesgo <= PERFILES[perfil]


def main():
    precios = cargar_precios()
    riesgos = estimar_riesgos(precios, cargar_tabla())
    temas, perfil = ["electricidad", "metales", "monedas", "bonos"], "moderado"

    print("Temas:", ", ".join(temas))
    for simbolo, etf in sugerir(riesgos, temas).iterrows():
        nota = f" ({etf['tipo_bono']})" if etf["tipo_bono"] else ""
        nota += "" if etf["preferido"] else "  [de otro tema]"
        print(f"  {simbolo:<5} riesgo {etf['riesgo']:>6.1%}  {etf['tema']}{nota}")

    elegidos = ["XLU", "GLD", "UUP", "FXE", "BND"]
    riesgo = riesgo_portafolio(precios, riesgos, elegidos)
    print("Portafolio:", ", ".join(elegidos))
    print(f"Riesgo del portafolio: {riesgo:.1%} (promedio de sus ETF: {riesgos[elegidos].mean():.1%})")
    respeta = "respeta" if revisar_perfil(riesgo, perfil) else "supera"
    print(f"Perfil {perfil}: {respeta} el límite de {PERFILES[perfil]:.0%}")
    print(AVISO)


if __name__ == "__main__":
    main()
