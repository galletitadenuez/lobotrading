"""Clasificación: ¿el riesgo de caída de cada ETF es bajo, medio o alto?"""

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from division import cargar_tabla, dividir
from variables import PISTAS

META = "caida_futura"
NIVELES = ["bajo", "medio", "alto"]


def calcular_limites(entrenar):
    """Divide las caídas en tres partes iguales, usando solo el entrenamiento."""
    return entrenar[META].quantile([1 / 3, 2 / 3]).tolist()


def etiquetar(datos, limites):
    """Las caídas son negativas: cuanto más negativa, mayor es el riesgo."""
    grave, moderada = limites
    caida = datos[META]
    return np.select([caida <= grave, caida <= moderada], ["alto", "medio"], "bajo")


def entrenar_modelo(entrenar, etiquetas):
    """Entrena 300 árboles de decisión que votan por un nivel de riesgo."""
    modelo = RandomForestClassifier(300, min_samples_leaf=5, random_state=42, n_jobs=-1)
    return modelo.fit(entrenar[PISTAS], etiquetas)


def regla_simple(entrenar, datos):
    """Clasifica solo por la volatilidad reciente: más movimiento, más riesgo."""
    tercio_1, tercio_2 = entrenar["vol_3m"].quantile([1 / 3, 2 / 3])
    vol = datos["vol_3m"]
    return np.select([vol >= tercio_2, vol >= tercio_1], ["alto", "medio"], "bajo")


def main():
    entrenar, probar = dividir(cargar_tabla())
    limites = calcular_limites(entrenar)
    y_entrenar, y_probar = etiquetar(entrenar, limites), etiquetar(probar, limites)

    modelo = entrenar_modelo(entrenar, y_entrenar)
    # Referencia fija: responder siempre lo mismo
    fija = DummyClassifier(strategy="most_frequent").fit(entrenar[PISTAS], y_entrenar)

    print(f"Riesgo alto: caída de {-limites[0]:.1%} o más")
    print(f"Riesgo medio: caída de {-limites[1]:.1%} a {-limites[0]:.1%}")
    print(f"Riesgo bajo: caída menor que {-limites[1]:.1%}")

    prediccion = modelo.predict(probar[PISTAS])
    comparar = {
        "Modelo": prediccion,
        "Siempre igual": fija.predict(probar[PISTAS]),
        "Regla simple": regla_simple(entrenar, probar),
    }
    for nombre, p in comparar.items():
        print(f"{nombre:<14} F1 {f1_score(y_probar, p, average='macro'):.3f} | "
              f"aciertos {accuracy_score(y_probar, p):.1%}")

    print("Matriz de confusión (filas: real, columnas: modelo)")
    print(f"{'':>7}" + "".join(f"{n:>7}" for n in NIVELES))
    for nivel, fila in zip(NIVELES, confusion_matrix(y_probar, prediccion, labels=NIVELES)):
        print(f"{nivel:>7}" + "".join(f"{n:>7}" for n in fila))
    print(classification_report(y_probar, prediccion, labels=NIVELES, digits=3))


if __name__ == "__main__":
    main()
