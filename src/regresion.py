"""Regresión: ¿cuánto se moverá cada ETF en los próximos 3 meses?"""

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from division import cargar_tabla, dividir
from variables import PISTAS

META = "vol_futura"


def entrenar_modelo(entrenar):
    """Entrena 300 árboles de decisión y promedia sus respuestas."""
    modelo = RandomForestRegressor(300, min_samples_leaf=5, random_state=42, n_jobs=-1)
    return modelo.fit(entrenar[PISTAS], entrenar[META])


def medir(real, prediccion):
    return {
        "MAE": mean_absolute_error(real, prediccion),
        "RMSE": root_mean_squared_error(real, prediccion),
        "R2": r2_score(real, prediccion),
    }


def main():
    entrenar, probar = dividir(cargar_tabla())
    modelo = entrenar_modelo(entrenar)

    resultados = {
        "Modelo": medir(probar[META], modelo.predict(probar[PISTAS])),
        # Referencia: suponer que los próximos 3 meses serán como los últimos 3
        "Referencia": medir(probar[META], probar["vol_3m"]),
    }

    for nombre, datos in (("Entrenar", entrenar), ("Probar", probar)):
        print(f"{nombre}: {len(datos)} ejemplos, "
              f"{datos['fecha'].min():%Y-%m-%d} a {datos['fecha'].max():%Y-%m-%d}")
    for nombre, m in resultados.items():
        print(f"{nombre:<11} MAE {m['MAE']:.4f} | RMSE {m['RMSE']:.4f} | R2 {m['R2']:.3f}")

    print("Importancia de cada pista:")
    pesos = zip(PISTAS, modelo.feature_importances_)
    for pista, peso in sorted(pesos, key=lambda x: -x[1]):
        print(f"  {pista:<10} {peso:.0%}")


if __name__ == "__main__":
    main()
