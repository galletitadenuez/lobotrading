"""Lista única de los ETF del proyecto, organizados por tema."""

ETF_POR_TEMA = {
    "mercado general": ["SPY", "VOO", "QQQ", "IWM"],
    "tecnología": ["XLK"],
    "salud": ["XLV"],
    "finanzas": ["XLF"],
    "energía": ["XLE"],
    "electricidad": ["XLU"],
    "metales": ["GLD", "SLV", "CPER"],
    "monedas": ["UUP", "FXE", "FXY"],
    "bonos": ["BND", "TLT"],
    "otros países": ["VEA", "VWO", "EWW"],
    "bienes raíces": ["VNQ"],
}

TEMA = {simbolo: tema for tema, lista in ETF_POR_TEMA.items() for simbolo in lista}
SIMBOLOS = list(TEMA)
