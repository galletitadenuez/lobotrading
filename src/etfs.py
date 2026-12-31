"""Lista única de los ETF del proyecto, organizados por tema.

No incluye ETF apalancados ni inversos, porque distorsionan los resultados.
"""


def _organizar(texto_por_nombre):
    return {nombre: texto.split() for nombre, texto in texto_por_nombre.items()}


# Tipo de bono: quién lo emite o qué lo respalda. Solo es una categoría
ETF_POR_TIPO_BONO = _organizar({
    "gobierno de EE. UU.": "TLT IEF SHY GOVT VGIT VGSH VGLT SHV BIL IEI TLH EDV",
    "gobierno, protegida de inflación": "TIP VTIP SCHP STIP",
    "corporativa": "LQD VCIT VCSH IGSB VCLT IGIB SPIB",
    "corporativa de alto riesgo": "HYG JNK USHY SJNK ANGL BKLN",
    "municipal": "MUB VTEB TFI HYD",
    "hipotecaria": "MBB VMBS",
    "internacional": "BNDX EMB PCY VWOB EMLC",
    "mixta": "BND AGG BSV BIV BLV",
})

ETF_POR_TEMA = _organizar({
    "mercado general": "SPY VOO VTI QQQ IWM DIA MDY IJR VTV VUG IWD IWF RSP "
                       "SCHD VIG VYM DVY SDY NOBL USMV SPLV MTUM QUAL VLUE",
    "tecnología": "XLK VGT IYW SMH SOXX IGV HACK CIBR SKYY FDN BOTZ ROBO",
    "comunicación": "XLC VOX IYZ SOCL",
    "salud": "XLV VHT IBB XBI IHI IHF XPH PPH",
    "finanzas": "XLF VFH KRE KBE KIE IAI",
    "consumo": "XLY XLP VCR VDC XRT ITB XHB PEJ",
    "industria": "XLI VIS ITA XAR PPA IYT JETS PAVE",
    "energía": "XLE VDE XOP OIH IXC AMLP",
    "energía limpia": "ICLN TAN QCLN PBW FAN",
    "electricidad": "XLU VPU IDU FUTY FXU JXI GRID",
    "metales": "GLD IAU SLV SIVR CPER PPLT PALL GLTR GDX GDXJ SIL COPX XME PICK LIT REMX SLX",
    "materiales": "XLB VAW MOO WOOD",
    "materias primas": "DBC PDBC GSG USO BNO UNG DBA DBB CORN WEAT SOYB",
    "monedas": "UUP USDU FXE FXY FXB FXC FXA FXF CEW",
    "otros países": "VEA VWO EWW EFA EEM VGK EZU EWJ EWG EWU EWC EWA EWZ EWY EWT EWH "
                    "EWS EWP EWI EWQ EWL EWD INDA FXI MCHI KWEB ILF ECH EPU EIDO THD "
                    "EZA TUR EWM KSA ACWI SCZ",
    "bienes raíces": "VNQ IYR SCHH XLRE REET VNQI REM REZ",
}) | {"bonos": [s for lista in ETF_POR_TIPO_BONO.values() for s in lista]}

TEMA = {simbolo: tema for tema, lista in ETF_POR_TEMA.items() for simbolo in lista}
TIPO_BONO = {simbolo: tipo for tipo, lista in ETF_POR_TIPO_BONO.items() for simbolo in lista}
SIMBOLOS = list(TEMA)
