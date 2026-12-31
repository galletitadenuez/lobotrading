"""Simulador de retiro: tres escenarios de cuánto se podría juntar."""

import numpy as np
import pandas as pd

from variables import PRECIOS

MAX_ETF = 5
SIMULACIONES = 5000
AVISO = "Herramienta educativa. No es asesoría financiera."


def cargar_precios():
    datos = pd.read_csv(PRECIOS, parse_dates=["fecha"])
    return datos.pivot(index="fecha", columns="simbolo", values="cierre")


def validar_etf(precios, elegidos):
    if not 1 <= len(elegidos) <= MAX_ETF:
        raise ValueError(f"Elige de 1 a {MAX_ETF} ETF.")
    if len(set(elegidos)) != len(elegidos):
        raise ValueError("No repitas ETF.")
    desconocidos = [s for s in elegidos if s not in precios.columns]
    if desconocidos:
        raise ValueError(f"No hay datos de: {', '.join(desconocidos)}.")


def validar(precios, elegidos, inicial, mensual, edad, retiro):
    validar_etf(precios, elegidos)
    if inicial < 0 or mensual < 0 or inicial + mensual == 0:
        raise ValueError("Escribe una inversión inicial o una aportación mayor que cero.")
    if not 18 <= edad < retiro <= 100:
        raise ValueError("Las edades deben ir de 18 a 100 y el retiro ser después de hoy.")


def rendimientos_mensuales(precios, elegidos):
    """Rendimiento de cada mes, con el dinero repartido en partes iguales."""
    fin_de_mes = precios[elegidos].resample("ME").last()
    return fin_de_mes.pct_change(fill_method=None).dropna().mean(axis=1)


def simular(precios, elegidos, inicial, mensual, edad, retiro, semilla=42):
    """Crea 5,000 futuros con meses del pasado elegidos al azar."""
    validar(precios, elegidos, inicial, mensual, edad, retiro)
    meses = (retiro - edad) * 12
    pasado = rendimientos_mensuales(precios, elegidos).to_numpy()
    azar = np.random.default_rng(semilla)
    futuros = azar.choice(pasado, size=(SIMULACIONES, meses))

    # Columna n: cuánto crece $1 invertido durante n+1 meses.
    # La inversión inicial crece todos los meses; cada aportación, los que le quedan.
    crecimiento = np.cumprod(1 + futuros, axis=1)
    final = inicial * crecimiento[:, -1] + mensual * crecimiento.sum(axis=1)

    pesimista, medio, optimista = np.percentile(final, [10, 50, 90])
    return {
        "aportado": inicial + mensual * meses,
        "pesimista": float(pesimista),
        "medio": float(medio),
        "optimista": float(optimista),
    }


def main():
    elegidos = ["SPY", "BND", "GLD", "XLU", "VEA"]
    resultado = simular(cargar_precios(), elegidos, inicial=5000, mensual=1000,
                        edad=22, retiro=60)
    print("ETF:", ", ".join(elegidos))
    for nombre, monto in resultado.items():
        print(f"{nombre.capitalize():<10} ${monto:>13,.0f}")
    print("En dólares, sin descontar inflación, comisiones ni impuestos.")
    print(AVISO)


if __name__ == "__main__":
    main()
