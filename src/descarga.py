"""Descarga precios diarios de Alpaca y los guarda en data/precios.csv."""

import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

from etfs import SIMBOLOS

RAIZ = Path(__file__).resolve().parent.parent   # carpeta principal del proyecto
ARCHIVO = RAIZ / "data" / "precios.csv"

URL = "https://data.alpaca.markets/v2/stocks/bars"
LOTE = 50   # cuántos ETF se piden juntos
OPCIONES = {
    "timeframe": "1Day",     # un precio por día
    "start": "2021-01-01",
    "end": "2026-12-29",
    "adjustment": "all",     # corrige divisiones de acciones y dividendos
    "feed": "sip",           # si aparece 403, cambia "sip" por "iex"
    "limit": 10000,
}
AYUDA = {
    401: "Revisa las claves en .env, sin espacios ni comillas.",
    403: 'Revisa las claves o cambia "sip" por "iex" en OPCIONES.',
    429: "Hiciste demasiadas peticiones. Espera un minuto.",
}


def leer_claves():
    """Lee las claves de .env sin mostrarlas."""
    load_dotenv(RAIZ / ".env")
    clave = os.environ.get("ALPACA_KEY")
    secreta = os.environ.get("ALPACA_SECRET")
    if not clave or not secreta:
        sys.exit("Faltan ALPACA_KEY o ALPACA_SECRET en el archivo .env")
    return {"APCA-API-KEY-ID": clave, "APCA-API-SECRET-KEY": secreta}


def descargar(simbolos, claves):
    """Devuelve una tabla con los precios diarios de varios ETF."""
    barras, pagina = [], None
    while True:
        respuesta = requests.get(
            URL, headers=claves, timeout=60,
            params={**OPCIONES, "symbols": ",".join(simbolos), "page_token": pagina},
        )
        if respuesta.status_code != 200:   # 200 = bien
            print("Respuesta de Alpaca:", respuesta.status_code)
            sys.exit(AYUDA.get(respuesta.status_code, "Alpaca no aceptó la petición."))
        datos = respuesta.json()
        for simbolo, filas in (datos.get("bars") or {}).items():
            barras += [(f["t"][:10], simbolo, f["c"]) for f in filas]   # solo año-mes-día
        pagina = datos.get("next_page_token")   # Alpaca reparte los datos en páginas
        if not pagina:
            return pd.DataFrame(barras, columns=["fecha", "simbolo", "cierre"])


def main():
    claves = leer_claves()
    lotes = [SIMBOLOS[i:i + LOTE] for i in range(0, len(SIMBOLOS), LOTE)]
    tablas = []
    for numero, lote in enumerate(lotes, 1):
        tablas.append(descargar(lote, claves))
        print(f"Lote {numero} de {len(lotes)} descargado")
    precios = pd.concat(tablas)

    sin_datos = sorted(set(SIMBOLOS) - set(precios["simbolo"]))
    if sin_datos:
        sys.exit(f"Alpaca no tiene datos de: {', '.join(sin_datos)}")
    ARCHIVO.parent.mkdir(exist_ok=True)
    precios.to_csv(ARCHIVO, index=False)
    print(f"ETF: {precios['simbolo'].nunique()} | filas guardadas: {len(precios)}")


if __name__ == "__main__":
    main()
