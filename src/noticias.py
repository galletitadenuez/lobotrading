"""Noticias recientes de cada ETF, tomadas del canal público de Yahoo Finanzas."""

import re
import time
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

import requests

from etfs import TEMA

URL = "https://feeds.finance.yahoo.com/rss/2.0/headline"
MAXIMO = 5
MINUTOS_GUARDADAS = 30   # evita pedir lo mismo a cada rato
# Empresas canadienses que usan las mismas letras que un ETF, como CPER
OTRA_BOLSA = re.compile(r"\b(TSX|TSXV|TSX-V|CSE)\s*:", re.IGNORECASE)

_guardadas = {}   # símbolo: (hora, noticias)


def leer_canal(contenido):
    """Convierte el texto de Yahoo en una lista, de la más nueva a la más antigua."""
    noticias = {}
    for nota in ET.fromstring(contenido).iter("item"):
        titulo = (nota.findtext("title") or "").strip()
        enlace = (nota.findtext("link") or "").strip()
        sitio = urlparse(enlace)
        if not titulo or sitio.scheme not in ("http", "https") or OTRA_BOLSA.search(titulo):
            continue
        try:
            fecha = parsedate_to_datetime(nota.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        noticias[titulo] = {"titulo": titulo, "enlace": enlace, "fecha": fecha,
                            "sitio": sitio.netloc.removeprefix("www.")}
    ordenadas = sorted(noticias.values(), key=lambda n: n["fecha"], reverse=True)
    return [{**n, "fecha": n["fecha"].date().isoformat()} for n in ordenadas]


def obtener(simbolo, maximo=MAXIMO):
    """Noticias de un ETF. Si Yahoo falla, la página aún puede mostrar el enlace."""
    if simbolo not in TEMA:
        raise ValueError(f"No conocemos el ETF {simbolo}.")
    resultado = {"simbolo": simbolo, "disponible": True, "noticias": [],
                 "ver_mas": f"https://finance.yahoo.com/quote/{simbolo}/news/"}
    hora, noticias = _guardadas.get(simbolo, (0, None))
    if noticias is None or time.time() - hora > MINUTOS_GUARDADAS * 60:
        try:
            respuesta = requests.get(URL, params={"s": simbolo, "region": "US", "lang": "en-US"},
                                     headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
            respuesta.raise_for_status()
            noticias = leer_canal(respuesta.content)
        except (requests.RequestException, ET.ParseError):
            return {**resultado, "disponible": False}
        _guardadas[simbolo] = (time.time(), noticias)
    return {**resultado, "noticias": noticias[:maximo]}


def main():
    for simbolo in ("SPY", "GLD"):
        print(f"Noticias de {simbolo}:")
        for n in obtener(simbolo)["noticias"]:
            print(f"  {n['fecha']}  {n['titulo'][:80]}  ({n['sitio']})")


if __name__ == "__main__":
    main()
