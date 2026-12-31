"""Alertas de precio: se guardan en data/alertas.json y avisan una sola vez."""

import json
import math
import os
import threading
import uuid
from datetime import datetime, timezone

import requests

from descarga import RAIZ, leer_claves
from etfs import TEMA

ARCHIVO = RAIZ / "data" / "alertas.json"
URL = "https://data.alpaca.markets/v2/stocks/trades/latest"
_candado = threading.RLock()   # evita que dos pestañas escriban a la vez


class ErrorAlerta(ValueError):
    """Problema que se le explica al usuario."""


# ---------- Precio actual ----------

def precios_actuales(simbolos):
    """Último precio de cada ETF en la bolsa IEX, con la hora de esa operación."""
    try:
        respuesta = requests.get(URL, headers=leer_claves(), timeout=6,
                                 params={"symbols": ",".join(simbolos), "feed": "iex"})
        respuesta.raise_for_status()
        datos = respuesta.json().get("trades") or {}
        return {s: {"precio": float(d["p"]), "hora": d["t"][:19] + "+00:00"}
                for s, d in datos.items()}
    except (requests.RequestException, ValueError, KeyError, TypeError, SystemExit) as error:
        raise ErrorAlerta("No se pudo consultar el precio actual. Revisa tu conexión "
                          "y las claves en .env.") from error


# ---------- Archivo ----------

def cargar():
    if not ARCHIVO.exists():
        return []
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        if not isinstance(datos, list):
            raise ValueError
        return datos
    except (OSError, ValueError) as error:
        raise ErrorAlerta("No se pudo leer data/alertas.json. No se modificó: "
                          "revísalo o cámbiale el nombre para empezar de nuevo.") from error


def _guardar(alertas):
    """Escribe en un archivo temporal y lo cambia al final, para no dejarlo a medias."""
    ARCHIVO.parent.mkdir(exist_ok=True)
    temporal = ARCHIVO.with_suffix(".tmp")
    temporal.write_text(json.dumps(alertas, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporal, ARCHIVO)


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _buscar(alertas, id_alerta):
    for alerta in alertas:
        if alerta["id"] == id_alerta:
            return alerta
    raise ErrorAlerta("Esa alerta ya no existe.")


# ---------- Reglas ----------

def se_cumple(alerta, precio):
    if alerta["direccion"] == "sube":
        return precio >= alerta["limite"]
    return precio <= alerta["limite"]


def calcular_limite(direccion, tipo, valor, precio_actual):
    """Valida lo que escribió el usuario y lo convierte en un precio."""
    if direccion not in ("sube", "baja") or tipo not in ("precio", "porcentaje"):
        raise ErrorAlerta("Elige si quieres avisar cuando suba o baje, y el tipo de límite.")
    if valor is None:
        raise ErrorAlerta("Escribe un límite.")
    if not math.isfinite(valor) or valor <= 0:
        raise ErrorAlerta("El límite debe ser mayor que cero.")
    if tipo == "porcentaje":
        if direccion == "baja" and valor >= 100:
            raise ErrorAlerta("Un precio no puede bajar 100 % o más.")
        valor = precio_actual * (1 + (valor if direccion == "sube" else -valor) / 100)
    limite = round(valor, 2)
    if limite <= 0:
        raise ErrorAlerta("El límite debe ser mayor que cero.")
    if se_cumple({"direccion": direccion, "limite": limite}, precio_actual):
        raise ErrorAlerta(f"Ese límite ya se cumple: el precio actual es ${precio_actual:,.2f} "
                          f"y el límite sería ${limite:,.2f}.")
    return limite


def crear(simbolo, direccion, tipo, valor, precio_actual):
    if simbolo not in TEMA:
        raise ErrorAlerta("Elige un ETF de la lista.")
    limite = calcular_limite(direccion, tipo, valor, precio_actual)
    with _candado:
        alertas = cargar()
        if any(a["estado"] != "cumplida" and (a["simbolo"], a["direccion"], a["limite"])
               == (simbolo, direccion, limite) for a in alertas):
            raise ErrorAlerta("Ya tienes una alerta igual.")
        ahora = _ahora()
        alerta = {
            "id": uuid.uuid4().hex, "simbolo": simbolo, "direccion": direccion, "limite": limite,
            "porcentaje": valor if tipo == "porcentaje" else None,
            "precio_inicial": precio_actual, "creada": ahora,
            "vigila_desde": ahora,   # solo cuentan los precios posteriores a esta hora
            "estado": "activa", "cumplida": None, "precio_cumplida": None,
        }
        _guardar(alertas + [alerta])
    return alerta


def pausar(id_alerta):
    with _candado:
        alertas = cargar()
        alerta = _buscar(alertas, id_alerta)
        if alerta["estado"] == "activa":
            alerta["estado"] = "pausada"
            _guardar(alertas)


def reanudar(id_alerta, precio_actual):
    """Vuelve a vigilar, salvo que el límite se haya cumplido durante la pausa."""
    with _candado:
        alertas = cargar()
        alerta = _buscar(alertas, id_alerta)
        if alerta["estado"] != "pausada":
            return
        if se_cumple(alerta, precio_actual):
            raise ErrorAlerta(f"No se puede reanudar: su límite ya se cumple con el precio "
                              f"actual, ${precio_actual:,.2f}. Bórrala y crea otra.")
        alerta.update(estado="activa", vigila_desde=_ahora())
        _guardar(alertas)


def borrar(id_alerta):
    with _candado:
        alertas = cargar()
        _guardar([a for a in alertas if a["id"] != id_alerta])


def revisar(precios):
    """Marca las alertas que se cumplen y las devuelve. Cada una sale una sola vez."""
    with _candado:
        alertas, nuevas = cargar(), []
        for alerta in alertas:
            actual = precios.get(alerta["simbolo"])
            if alerta["estado"] != "activa" or not actual:
                continue
            reciente = (datetime.fromisoformat(actual["hora"])
                        > datetime.fromisoformat(alerta["vigila_desde"]))
            if reciente and se_cumple(alerta, actual["precio"]):
                alerta.update(estado="cumplida", cumplida=actual["hora"],
                              precio_cumplida=actual["precio"])
                nuevas.append(dict(alerta))
        if nuevas:
            _guardar(alertas)
    return nuevas
