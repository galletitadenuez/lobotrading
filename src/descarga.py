"""Descarga precios diarios de Alpaca y los guarda en data/precios.csv."""

import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent   # carpeta principal del proyecto
ARCHIVO = RAIZ / "data" / "precios.csv"

SIMBOLOS = [
    "SPY", "VOO", "QQQ", "IWM",   # mercado general
    "XLK", "XLV", "XLF", "XLE",   # tecnología, salud, finanzas, energía
    "XLU",                        # electricidad
    "GLD", "SLV", "CPER",         # oro, plata, cobre
    "UUP", "FXE", "FXY",          # dólar, euro, yen
    "BND", "TLT",                 # bonos
    "VEA", "VWO", "EWW", "VNQ",   # otros países y bienes raíces
]
URL = "https://data.alpaca.markets/v2/stocks/bars"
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


def descargar(simbolo, claves):
    """Devuelve una tabla con los precios diarios de un ETF."""
    respuesta = requests.get(
        URL, headers=claves, params={**OPCIONES, "symbols": simbolo}, timeout=30
    )
    print(f"{simbolo}: respuesta de Alpaca {respuesta.status_code}")   # 200 = bien
    if respuesta.status_code != 200:
        sys.exit(AYUDA.get(respuesta.status_code, "Alpaca no aceptó la petición."))

    datos = respuesta.json()
    barras = (datos.get("bars") or {}).get(simbolo)
    if not barras:
        sys.exit(f"Alpaca no tiene datos de {simbolo} en esas fechas.")
    if datos.get("next_page_token"):
        sys.exit(f"Los datos de {simbolo} llegaron incompletos: hay más páginas.")
    return pd.DataFrame(barras).assign(simbolo=simbolo)


def main():
    claves = leer_claves()
    precios = pd.concat([descargar(s, claves) for s in SIMBOLOS])
    precios = precios.rename(columns={"t": "fecha", "c": "cierre"})
    precios["fecha"] = precios["fecha"].str[:10]   # solo año-mes-día

    ARCHIVO.parent.mkdir(exist_ok=True)
    precios[["fecha", "simbolo", "cierre"]].to_csv(ARCHIVO, index=False)
    print("Filas guardadas:", len(precios))


if __name__ == "__main__":
    main()
