"""Gráficas del reporte: guarda tres imágenes en docs/imagenes."""

import matplotlib

matplotlib.use("Agg")   # guarda imágenes sin abrir ventanas

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter
from sklearn.dummy import DummyClassifier
from sklearn.metrics import f1_score

import clasificacion
import regresion
from agrupamiento import GRUPOS
from division import RAIZ, cargar_tabla, dividir
from variables import PISTAS

CARPETA = RAIZ / "docs" / "imagenes"
AZUL, GRIS, TINTA, SUAVE = "#2a78d6", "#b4b2ab", "#1f1f1d", "#6b6a64"

# Cada grupo se reconoce por uno de sus ETF, porque su número puede cambiar
NOMBRES_GRUPO = {
    "BND": "Muy tranquilos",
    "SPY": "Moderados",
    "TLT": "Moderados sin ganancia",
    "QQQ": "Movidos con ganancia alta",
    "CPER": "Movidos con ganancia baja",
    "SLV": "Muy movidos con ganancia alta",
    "TAN": "Muy movidos con pérdida",
}

plt.rcParams.update({
    "font.size": 11, "text.color": TINTA, "axes.labelcolor": SUAVE,
    "xtick.color": SUAVE, "ytick.color": SUAVE, "axes.edgecolor": "#d9d8d2",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def guardar(figura, nombre):
    CARPETA.mkdir(parents=True, exist_ok=True)
    figura.savefig(CARPETA / nombre, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(figura)
    print("Guardada:", nombre)


def grafica_regresion(entrenar, probar):
    real = probar[regresion.META]
    estimada = regresion.entrenar_modelo(entrenar).predict(probar[PISTAS])
    r2 = regresion.medir(real, estimada)["R2"]
    tope = max(real.max(), estimada.max()) * 1.03

    figura, eje = plt.subplots(figsize=(7, 6.2))
    eje.plot([0, tope], [0, tope], color=SUAVE, lw=1.2, ls="--")
    eje.scatter(estimada, real, s=12, color=AZUL, alpha=0.3, linewidths=0)
    eje.text(tope * 0.98, tope * 0.74, "Estimación\nperfecta", ha="right", va="center", color=SUAVE)
    eje.set(xlim=(0, tope), ylim=(0, tope), aspect="equal",
            xlabel="Volatilidad estimada por el modelo", ylabel="Volatilidad real",
            title=f"Regresión: estimado contra real (R² = {r2:.3f})")
    for lado in (eje.xaxis, eje.yaxis):
        lado.set_major_formatter(PercentFormatter(1, decimals=0))
    guardar(figura, "regresion.png")


def grafica_clasificacion(entrenar, probar):
    limites = clasificacion.calcular_limites(entrenar)
    y_entrenar = clasificacion.etiquetar(entrenar, limites)
    y_probar = clasificacion.etiquetar(probar, limites)
    fija = DummyClassifier(strategy="most_frequent").fit(entrenar[PISTAS], y_entrenar)
    predicciones = {
        "Responder siempre lo mismo": fija.predict(probar[PISTAS]),
        "Random Forest (nuestro modelo)":
            clasificacion.entrenar_modelo(entrenar, y_entrenar).predict(probar[PISTAS]),
        "Regla simple: volatilidad reciente": clasificacion.regla_simple(entrenar, probar),
    }
    notas = {n: f1_score(y_probar, p, average="macro") for n, p in predicciones.items()}

    figura, eje = plt.subplots(figsize=(8, 2.8))
    colores = [AZUL if "modelo" in n else GRIS for n in notas]
    barras = eje.barh(list(notas), list(notas.values()), height=0.55, color=colores)
    eje.bar_label(barras, fmt="%.3f", padding=5, color=TINTA)
    eje.set(xlim=(0, 1), xlabel="F1 macro (1 es perfecto)",
            title="Clasificación: la regla simple supera al modelo"
            if notas["Regla simple: volatilidad reciente"] > notas["Random Forest (nuestro modelo)"]
            else "Clasificación: el modelo supera a sus referencias")
    eje.spines["left"].set_visible(False)
    eje.tick_params(axis="y", length=0, labelcolor=TINTA)
    guardar(figura, "clasificacion.png")


def grafica_grupos():
    etf = pd.read_csv(GRUPOS, index_col="simbolo")
    centros = etf.groupby("grupo")[["vol_12m", "rend_12m"]].mean()
    nombres = {etf.loc[s, "grupo"]: nombre for s, nombre in NOMBRES_GRUPO.items()}
    if set(nombres) != set(centros.index):
        raise SystemExit("Los grupos cambiaron: actualiza NOMBRES_GRUPO en src/graficas.py")

    figura, eje = plt.subplots(figsize=(9, 5.8))
    eje.axhline(0, color="#d9d8d2", lw=1)
    eje.scatter(etf["vol_12m"], etf["rend_12m"], s=16, color=GRIS, alpha=0.7, linewidths=0,
                label="Cada ETF")
    eje.scatter(centros["vol_12m"], centros["rend_12m"], s=110, color=AZUL, edgecolors="white",
                linewidths=2, zorder=3, label="Promedio del grupo")
    for grupo, (x, y) in centros.iterrows():
        eje.annotate(nombres[grupo], (x, y), xytext=(10, 0), textcoords="offset points",
                     va="center", weight="bold", fontsize=10, zorder=4,
                     bbox={"facecolor": "white", "alpha": 0.45, "edgecolor": "none", "pad": 1})
    eje.set(xlabel="Volatilidad de 12 meses, promedio", ylabel="Rendimiento de 12 meses, promedio",
            title=f"Agrupamiento: {len(centros)} grupos de ETF")
    eje.margins(x=0.08)
    eje.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    eje.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    eje.legend(frameon=False, loc="upper left")
    guardar(figura, "agrupamiento.png")


def main():
    entrenar, probar = dividir(cargar_tabla())
    grafica_regresion(entrenar, probar)
    grafica_clasificacion(entrenar, probar)
    grafica_grupos()


if __name__ == "__main__":
    main()
