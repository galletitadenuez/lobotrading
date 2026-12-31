"""Agrupamiento: ¿qué ETF se comportan parecido? Guarda data/grupos.csv."""

from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from division import RAIZ, cargar_tabla
from variables import PISTAS

GRUPOS = RAIZ / "data" / "grupos.csv"
OPCIONES_K = range(2, 8)   # prueba de 2 a 7 grupos


def crear_perfiles(tabla):
    """Resume cada ETF en una fila: el promedio de sus pistas."""
    return tabla.groupby("simbolo")[PISTAS].mean()


def agrupar(escalados, k):
    return KMeans(k, n_init=10, random_state=42).fit_predict(escalados)


def main():
    perfiles = crear_perfiles(cargar_tabla())
    # Misma escala para todas las pistas, así ninguna pesa más por su tamaño
    escalados = StandardScaler().fit_transform(perfiles)

    etiquetas = {k: agrupar(escalados, k) for k in OPCIONES_K}
    siluetas = {k: silhouette_score(escalados, g) for k, g in etiquetas.items()}
    mejor = max(siluetas, key=siluetas.get)

    print("Silueta por número de grupos (más cerca de 1 es mejor):")
    for k, silueta in siluetas.items():
        print(f"  {k} grupos: {silueta:.3f}{'  <- mejor' if k == mejor else ''}")

    perfiles["grupo"] = etiquetas[mejor]
    perfiles.to_csv(GRUPOS)
    for grupo, datos in perfiles.groupby("grupo"):
        print(f"Grupo {grupo}: {', '.join(datos.index)}")
    print("Promedio de cada grupo:")
    print(perfiles.groupby("grupo").mean().map("{:.1%}".format).to_string())


if __name__ == "__main__":
    main()
