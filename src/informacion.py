"""Información de cada ETF para principiantes: qué contiene y cómo opera."""

import re

import pandas as pd
import requests

from descarga import RAIZ, leer_claves
from etfs import SIMBOLOS, TEMA, TIPO_BONO
from glosario import AVISOS

NOMBRES = RAIZ / "data" / "nombres.csv"
URL = "https://paper-api.alpaca.markets/v2/assets"

# Esta nota se quita solo cuando una persona del equipo revisa la descripción
NOTA = "Descripción educativa, no verificada con el emisor"
REVISADOS = set()   # símbolos ya revisados, por ejemplo {"SPY", "GLD"}

# Cómo funciona cada clase de ETF
OPERACION = {
    "acciones": {
        "titulo": "Compra acciones de empresas",
        "como_opera": "Reúne acciones de muchas empresas. Al comprar una parte del ETF, "
                      "inviertes un poco en todas.",
        "que_lo_mueve": "Las ganancias de esas empresas, la economía y el ánimo del mercado.",
        "cuidado": "Puede caer con fuerza en una crisis. Si se enfoca en un solo sector o "
                   "país, depende mucho de lo que pase ahí.",
    },
    "bonos": {
        "titulo": "Compra bonos",
        "como_opera": "Presta dinero a gobiernos o empresas y reparte los intereses que recibe.",
        "que_lo_mueve": "Las tasas de interés: cuando suben, los bonos suelen bajar de precio. "
                        "Los de plazo largo se mueven más.",
        "cuidado": "También puede perder valor si suben las tasas o si alguien no paga.",
    },
    "préstamos": {
        "titulo": "Compra préstamos bancarios a empresas",
        "como_opera": "Reúne préstamos hechos a empresas, con intereses que cambian según las tasas.",
        "que_lo_mueve": "La capacidad de pago de esas empresas y el nivel de las tasas.",
        "cuidado": "Son empresas con mayor probabilidad de no pagar.",
    },
    "metal guardado": {
        "titulo": "Guarda metal en bóvedas",
        "como_opera": "Compra y guarda metal físico. Su precio sigue al del metal, menos la "
                      "comisión del fondo.",
        "que_lo_mueve": "La oferta y demanda del metal, el dólar y las tasas de interés.",
        "cuidado": "No genera intereses ni dividendos: solo ganas si el precio sube.",
    },
    "futuros": {
        "titulo": "Usa contratos a futuro",
        "como_opera": "No guarda el producto. Usa contratos que fijan hoy un precio para más "
                      "adelante y los renueva antes de que venzan.",
        "que_lo_mueve": "El precio del producto, el clima, las cosechas y la economía mundial.",
        "cuidado": "Renovar los contratos puede costar dinero. A largo plazo puede rendir "
                   "distinto que el producto que sigue.",
    },
    "moneda guardada": {
        "titulo": "Guarda dinero de otro país",
        "como_opera": "Mantiene depósitos en una moneda extranjera. Sube cuando esa moneda "
                      "se fortalece frente al dólar.",
        "que_lo_mueve": "Las tasas de interés y la economía de ese país y de Estados Unidos.",
        "cuidado": "Las monedas no crecen como las empresas; a largo plazo pueden rendir poco.",
    },
    "contratos de divisas": {
        "titulo": "Usa contratos sobre monedas",
        "como_opera": "Usa contratos para seguir el valor de una moneda frente a otras.",
        "que_lo_mueve": "Las tasas de interés y la economía de los países comparados.",
        "cuidado": "Las monedas no crecen como las empresas; a largo plazo pueden rendir poco.",
    },
    "bienes raíces": {
        "titulo": "Compra empresas de bienes raíces",
        "como_opera": "Reúne empresas dueñas de inmuebles, como oficinas, bodegas o viviendas. "
                      "Reparten buena parte de las rentas que cobran.",
        "que_lo_mueve": "Las rentas, la ocupación de los inmuebles y las tasas de interés.",
        "cuidado": "Suele sufrir cuando suben las tasas, porque estas empresas usan préstamos.",
    },
    "hipotecas": {
        "titulo": "Compra empresas que invierten en hipotecas",
        "como_opera": "Reúne empresas que ganan con los intereses de hipotecas, no con rentas.",
        "que_lo_mueve": "Las tasas de interés y el pago de las hipotecas.",
        "cuidado": "Esas empresas usan mucho dinero prestado, así que pueden caer con fuerza.",
    },
}

# ETF que operan distinto a los demás de su tema
_ESPECIALES = {
    "metal guardado": "GLD IAU SLV SIVR PPLT PALL GLTR",
    "futuros": "CPER DBC PDBC GSG USO BNO UNG DBA DBB CORN WEAT SOYB",
    "moneda guardada": "FXE FXY FXB FXC FXA FXF",
    "contratos de divisas": "UUP USDU CEW",
    "préstamos": "BKLN",
    "hipotecas": "REM",
}
_TIPO_ESPECIAL = {s: tipo for tipo, lista in _ESPECIALES.items() for s in lista.split()}

# Qué contiene o sigue cada ETF
_CONTENIDO = """
SPY|Unas 500 empresas grandes de Estados Unidos
VOO|Unas 500 empresas grandes de Estados Unidos
VTI|Casi todas las empresas de la bolsa de Estados Unidos
QQQ|Las 100 empresas no financieras más grandes de la bolsa Nasdaq
IWM|Unas 2,000 empresas pequeñas de Estados Unidos
DIA|30 empresas grandes y conocidas de Estados Unidos
MDY|400 empresas medianas de Estados Unidos
IJR|600 empresas pequeñas de Estados Unidos
VTV|Empresas grandes de EE. UU. con precio bajo frente a su valor contable y ganancias
VUG|Empresas grandes de EE. UU. que crecen rápido
IWD|Empresas de EE. UU. con precio bajo frente a su valor contable y ganancias
IWF|Empresas de EE. UU. que crecen rápido
RSP|Las 500 empresas grandes de EE. UU., todas con el mismo peso
SCHD|100 empresas de EE. UU. con dividendos constantes
VIG|Empresas de EE. UU. que aumentan sus dividendos cada año
VYM|Empresas de EE. UU. con dividendos altos
DVY|Unas 100 empresas de EE. UU. con dividendos altos
SDY|Empresas de EE. UU. con muchos años aumentando dividendos
NOBL|Empresas grandes de EE. UU. con 25 años o más aumentando dividendos
USMV|Empresas de EE. UU. elegidas para que el conjunto se mueva poco
SPLV|100 empresas grandes de EE. UU. cuyo precio se mueve poco
MTUM|Empresas de EE. UU. cuyo precio ha subido más últimamente
QUAL|Empresas de EE. UU. rentables y con finanzas sanas
VLUE|Empresas de EE. UU. con precio bajo frente a sus ganancias
XLK|Empresas grandes de tecnología de EE. UU.
VGT|Empresas de tecnología de EE. UU., grandes y pequeñas
IYW|Empresas de tecnología de EE. UU.
SMH|Fabricantes de chips y de equipo para hacerlos
SOXX|Empresas de chips que cotizan en EE. UU.
IGV|Empresas de software
HACK|Empresas de ciberseguridad
CIBR|Empresas de ciberseguridad
SKYY|Empresas de servicios en la nube
FDN|Empresas de internet de EE. UU.
BOTZ|Empresas de robótica e inteligencia artificial
ROBO|Empresas de robótica y automatización
XLC|Empresas grandes de comunicación, medios e internet de EE. UU.
VOX|Empresas de comunicación, medios e internet de EE. UU.
IYZ|Empresas de telecomunicaciones de EE. UU.
SOCL|Empresas de redes sociales de varios países
XLV|Empresas grandes de salud de EE. UU.
VHT|Empresas de salud de EE. UU., grandes y pequeñas
IBB|Empresas de biotecnología
XBI|Empresas de biotecnología, con pesos parecidos
IHI|Fabricantes de equipo médico
IHF|Aseguradoras médicas, hospitales y clínicas
XPH|Farmacéuticas de EE. UU., con pesos parecidos
PPH|Farmacéuticas grandes de varios países
XLF|Bancos, aseguradoras y otras financieras grandes de EE. UU.
VFH|Empresas financieras de EE. UU., grandes y pequeñas
KRE|Bancos regionales de EE. UU.
KBE|Bancos de EE. UU.
KIE|Aseguradoras de EE. UU.
IAI|Casas de bolsa y bolsas de valores de EE. UU.
XLY|Empresas grandes de compras no esenciales, como autos, ropa y viajes
XLP|Empresas grandes de productos básicos, como comida y limpieza
VCR|Empresas de compras no esenciales, grandes y pequeñas
VDC|Empresas de productos básicos, grandes y pequeñas
XRT|Tiendas de EE. UU.
ITB|Constructoras de casas y sus proveedores
XHB|Constructoras de casas, muebles y mejoras del hogar
PEJ|Empresas de entretenimiento, restaurantes y viajes
XLI|Empresas industriales grandes de EE. UU.
VIS|Empresas industriales de EE. UU., grandes y pequeñas
ITA|Empresas de aviación y defensa de EE. UU.
XAR|Empresas de aviación y defensa, con pesos parecidos
PPA|Empresas de aviación y defensa
IYT|Empresas de transporte de EE. UU.
JETS|Aerolíneas y empresas relacionadas
PAVE|Empresas que construyen infraestructura en EE. UU.
XLE|Petroleras y empresas de energía grandes de EE. UU.
VDE|Petroleras y empresas de energía de EE. UU.
XOP|Empresas que buscan y extraen petróleo y gas
OIH|Empresas que dan servicios a las petroleras
IXC|Petroleras grandes de varios países
AMLP|Empresas de ductos y transporte de petróleo y gas
ICLN|Empresas de energía limpia de varios países
TAN|Empresas de energía solar
QCLN|Empresas de energía limpia y autos eléctricos
PBW|Empresas de energía limpia, con pesos parecidos
FAN|Empresas de energía eólica
XLU|Empresas grandes de electricidad, gas y agua de EE. UU.
VPU|Empresas de electricidad, gas y agua de EE. UU.
IDU|Empresas de electricidad, gas y agua de EE. UU.
FUTY|Empresas de electricidad, gas y agua de EE. UU.
FXU|Empresas de servicios públicos de EE. UU. elegidas con una fórmula
JXI|Empresas de electricidad, gas y agua de varios países
GRID|Empresas que modernizan las redes eléctricas
GLD|Oro
IAU|Oro
SLV|Plata
SIVR|Plata
CPER|Cobre
PPLT|Platino
PALL|Paladio
GLTR|Oro, plata, platino y paladio
GDX|Empresas mineras de oro
GDXJ|Empresas mineras de oro medianas y pequeñas
SIL|Empresas mineras de plata
COPX|Empresas mineras de cobre
XME|Empresas de metales y minería de EE. UU.
PICK|Empresas mineras de varios países, sin oro ni plata
LIT|Empresas de litio y baterías
REMX|Empresas de tierras raras y metales especiales
SLX|Empresas del acero
XLB|Empresas grandes de químicos, metales y materiales de EE. UU.
VAW|Empresas de químicos, metales y materiales de EE. UU.
MOO|Empresas del campo: maquinaria, semillas y alimentos
WOOD|Empresas de madera y bosques
DBC|Varias materias primas, con mucho peso en energía
PDBC|Varias materias primas, con mucho peso en energía
GSG|Varias materias primas, con mucho peso en energía
USO|Petróleo de Estados Unidos (WTI)
BNO|Petróleo Brent, referencia internacional
UNG|Gas natural
DBA|Productos del campo, como café, cacao, maíz y ganado
DBB|Aluminio, zinc y cobre
CORN|Maíz
WEAT|Trigo
SOYB|Soya
UUP|El dólar frente a seis monedas importantes
USDU|El dólar frente a un grupo amplio de monedas
FXE|Euros
FXY|Yenes japoneses
FXB|Libras esterlinas
FXC|Dólares canadienses
FXA|Dólares australianos
FXF|Francos suizos
CEW|Monedas de países emergentes
VEA|Empresas de países desarrollados, sin EE. UU.
VWO|Empresas de países emergentes, como China, India y Taiwán
EWW|Empresas de México
EFA|Empresas de países desarrollados, sin EE. UU. ni Canadá
EEM|Empresas de países emergentes
VGK|Empresas de Europa
EZU|Empresas de los países que usan el euro
EWJ|Empresas de Japón
EWG|Empresas de Alemania
EWU|Empresas del Reino Unido
EWC|Empresas de Canadá
EWA|Empresas de Australia
EWZ|Empresas de Brasil
EWY|Empresas de Corea del Sur
EWT|Empresas de Taiwán
EWH|Empresas de Hong Kong
EWS|Empresas de Singapur
EWP|Empresas de España
EWI|Empresas de Italia
EWQ|Empresas de Francia
EWL|Empresas de Suiza
EWD|Empresas de Suecia
INDA|Empresas de India
FXI|50 empresas grandes de China
MCHI|Empresas de China, grandes y medianas
KWEB|Empresas de internet de China
ILF|40 empresas grandes de Latinoamérica
ECH|Empresas de Chile
EPU|Empresas de Perú o con negocios ahí, muchas de ellas mineras
EIDO|Empresas de Indonesia
THD|Empresas de Tailandia
EZA|Empresas de Sudáfrica
TUR|Empresas de Turquía
EWM|Empresas de Malasia
KSA|Empresas de Arabia Saudita
ACWI|Empresas de todo el mundo, incluido EE. UU.
SCZ|Empresas pequeñas de países desarrollados, sin EE. UU. ni Canadá
VNQ|Empresas inmobiliarias de EE. UU.
IYR|Empresas inmobiliarias de EE. UU.
SCHH|Empresas de EE. UU. que rentan inmuebles
XLRE|Empresas inmobiliarias grandes de EE. UU.
REET|Empresas inmobiliarias de varios países, incluido EE. UU.
VNQI|Empresas inmobiliarias de varios países, sin EE. UU.
REM|Empresas de EE. UU. que invierten en hipotecas
REZ|Empresas de vivienda, salud y bodegas de EE. UU.
TLT|Bonos del gobierno de EE. UU. a 20 años o más
IEF|Bonos del gobierno de EE. UU. de 7 a 10 años
SHY|Bonos del gobierno de EE. UU. de 1 a 3 años
GOVT|Bonos del gobierno de EE. UU. de todos los plazos
VGIT|Bonos del gobierno de EE. UU. de plazo medio
VGSH|Bonos del gobierno de EE. UU. de plazo corto
VGLT|Bonos del gobierno de EE. UU. de plazo largo
SHV|Bonos del gobierno de EE. UU. a menos de 1 año
BIL|Bonos del gobierno de EE. UU. de 1 a 3 meses
IEI|Bonos del gobierno de EE. UU. de 3 a 7 años
TLH|Bonos del gobierno de EE. UU. de 10 a 20 años
EDV|Bonos del gobierno de EE. UU. de plazo muy largo, que se mueven mucho
TIP|Bonos del gobierno de EE. UU. ajustados por inflación
VTIP|Bonos de plazo corto del gobierno de EE. UU. ajustados por inflación
SCHP|Bonos del gobierno de EE. UU. ajustados por inflación
STIP|Bonos del gobierno de EE. UU. a menos de 5 años ajustados por inflación
LQD|Bonos de empresas con buena calificación
VCIT|Bonos de plazo medio de empresas con buena calificación
VCSH|Bonos de plazo corto de empresas con buena calificación
IGSB|Bonos de 1 a 5 años de empresas con buena calificación
VCLT|Bonos de plazo largo de empresas con buena calificación
IGIB|Bonos de 5 a 10 años de empresas con buena calificación
SPIB|Bonos de plazo medio de empresas con buena calificación
HYG|Bonos de empresas con más probabilidad de no pagar
JNK|Bonos de empresas con más probabilidad de no pagar
USHY|Bonos de empresas con más probabilidad de no pagar
SJNK|Bonos de plazo corto de empresas con más probabilidad de no pagar
ANGL|Bonos de empresas que perdieron su buena calificación
BKLN|Préstamos bancarios a empresas con más probabilidad de no pagar
MUB|Bonos de estados y ciudades de EE. UU.
VTEB|Bonos de estados y ciudades de EE. UU.
TFI|Bonos de estados y ciudades de EE. UU.
HYD|Bonos municipales de EE. UU. con más probabilidad de no pago
MBB|Bonos respaldados por hipotecas de EE. UU.
VMBS|Bonos respaldados por hipotecas de EE. UU.
BNDX|Bonos de gobiernos y empresas de otros países
EMB|Bonos en dólares de gobiernos de países emergentes
PCY|Bonos en dólares de gobiernos de países emergentes
VWOB|Bonos en dólares de gobiernos de países emergentes
EMLC|Bonos de países emergentes en sus propias monedas
BND|Miles de bonos de EE. UU.: gobierno, hipotecas y empresas
AGG|Miles de bonos de EE. UU.: gobierno, hipotecas y empresas
BSV|Bonos de plazo corto de EE. UU., de gobierno y empresas
BIV|Bonos de plazo medio de EE. UU., de gobierno y empresas
BLV|Bonos de plazo largo de EE. UU., de gobierno y empresas
"""
CONTENIDO = dict(linea.split("|") for linea in _CONTENIDO.strip().splitlines())


def tipo_operacion(simbolo):
    if simbolo in _TIPO_ESPECIAL:
        return _TIPO_ESPECIAL[simbolo]
    tema = TEMA[simbolo]
    return tema if tema in ("bonos", "bienes raíces") else "acciones"


def cargar_nombres():
    """Nombres completos. Si aún no se descargan, la página usa el símbolo."""
    if not NOMBRES.exists():
        return {}
    return pd.read_csv(NOMBRES, index_col="simbolo", keep_default_na=False)["nombre"].to_dict()


def obtener(simbolo, nombres):
    """Reúne lo que la página muestra al abrir un ETF."""
    if simbolo not in TEMA:
        raise ValueError(f"No conocemos el ETF {simbolo}.")
    alto_riesgo = TIPO_BONO.get(simbolo) == "corporativa de alto riesgo" or simbolo == "HYD"
    return {
        "simbolo": simbolo,
        "nombre": nombres.get(simbolo, simbolo),
        "tema": TEMA[simbolo],
        "tipo_bono": TIPO_BONO.get(simbolo),
        "contenido": CONTENIDO[simbolo],
        **OPERACION[tipo_operacion(simbolo)],
        "nota": None if simbolo in REVISADOS else NOTA,
        "aviso": AVISOS["bonos"] if alto_riesgo else None,
        "ficha": f"https://finance.yahoo.com/quote/{simbolo}/",
    }


def main():
    """Descarga los nombres completos y muestra un ejemplo."""
    respuesta = requests.get(URL, headers=leer_claves(),
                             params={"asset_class": "us_equity"}, timeout=60)
    print("Respuesta de Alpaca:", respuesta.status_code)   # 200 = bien
    respuesta.raise_for_status()
    nombres = {a["symbol"]: re.sub(r"\s+", " ", a["name"]).strip()
               for a in respuesta.json() if a["symbol"] in TEMA and a["name"]}
    tabla = pd.DataFrame({"simbolo": SIMBOLOS,
                          "nombre": [nombres.get(s, s) for s in SIMBOLOS]})
    NOMBRES.parent.mkdir(exist_ok=True)
    tabla.to_csv(NOMBRES, index=False)
    print("Nombres guardados:", len(nombres), "de", len(SIMBOLOS))
    for campo, valor in obtener("GLD", nombres).items():
        print(f"  {campo}: {valor}")


if __name__ == "__main__":
    main()
