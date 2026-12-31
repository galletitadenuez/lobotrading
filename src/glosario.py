"""Textos para principiantes: glosario y avisos que muestra la página."""

# Palabra: (qué significa, ejemplo)
GLOSARIO = {
    "ETF": ("Fondo que se compra como una acción y reúne muchas inversiones.",
            "SPY reúne unas 500 empresas grandes de Estados Unidos."),
    "Símbolo": ("Letras cortas que identifican a un ETF en la bolsa.",
                "GLD es el símbolo de un ETF de oro."),
    "Acción": ("Una parte pequeña de una empresa.",
               "Si compras una acción, eres dueño de un pedacito de esa empresa."),
    "Bono": ("Préstamo que haces a un gobierno o empresa a cambio de intereses.",
             "BND reúne miles de bonos."),
    "Tipo de bono": ("Indica quién pidió el préstamo o qué lo respalda.",
                     "Gobierno, empresas, municipios o hipotecas."),
    "Precio de cierre": ("El último precio del día en la bolsa.",
                         "La página usa estos precios; no son en vivo."),
    "Cambio": ("Cuánto subió o bajó el precio desde el día anterior.",
               "De $100 a $102 es un cambio de +2 %."),
    "Rendimiento": ("Lo que ganó o perdió una inversión, en porcentaje.",
                    "Si $100 se vuelven $108, el rendimiento es 8 %."),
    "Volatilidad": ("Cuánto se mueve un precio, hacia arriba y hacia abajo.",
                    "Un ETF con 30 % se mueve mucho más que uno con 5 %."),
    "Riesgo estimado": ("Volatilidad anual que nuestro modelo espera para los próximos 3 meses.",
                        "Un riesgo de 20 % no significa 20 % de probabilidad de perder."),
    "Nivel de riesgo": ("Etiqueta bajo, medio o alto según la caída que el modelo espera en 3 meses.",
                        "Es una estimación y puede equivocarse."),
    "Caída": ("Cuánto baja el precio desde un punto anterior.",
              "De $100 a $90 es una caída de 10 %."),
    "52 semanas": ("El precio más alto y el más bajo del último año.",
                   "Estar cerca del máximo no significa que ya no pueda subir o bajar."),
    "SMA": ("Media móvil: el precio promedio de los últimos días. Suaviza los altibajos.",
            "La SMA de 50 días promedia los últimos 50 cierres."),
    "RSI": ("Número de 0 a 100 que compara las subidas y bajadas recientes.",
            "Más de 70 indica que subió mucho en poco tiempo; menos de 30, que bajó mucho."),
    "Beta": ("Cuánto suele moverse un ETF cuando el mercado (SPY) se mueve 1 %.",
             "Con beta 1.5 suele moverse 1.5 %; con beta cercana a 0, casi no lo sigue."),
    "Grupo": ("ETF que se han comportado de forma parecida, reunidos por un modelo.",
              "Los más tranquilos suelen quedar juntos."),
    "Portafolio": ("El conjunto de inversiones que eliges.",
                   "Aquí puedes combinar hasta 5 ETF."),
    "Diversificar": ("Repartir el dinero en inversiones distintas para no depender de una sola.",
                     "Combinar bonos, oro y empresas."),
    "Perfil de riesgo": ("Cuánto movimiento estás dispuesto a aceptar en tu dinero.",
                         "Conservador, moderado o arriesgado."),
    "Simulación": ("Cálculo de muchos futuros posibles usando lo que pasó antes.",
                   "El simulador de retiro crea 5,000."),
    "Escenario pesimista": ("Solo 1 de cada 10 simulaciones terminó con menos dinero.",
                            "No es un mínimo garantizado: podrías juntar menos."),
    "Escenario medio": ("La mitad de las simulaciones terminó con más y la mitad con menos.",
                        "No es una promesa ni lo más seguro."),
    "Escenario optimista": ("Solo 1 de cada 10 simulaciones terminó con más dinero.",
                            "No conviene hacer planes contando con él."),
    "Inflación": ("Aumento general de los precios: el mismo dinero compra menos.",
                  "Con 3 % al año, lo que hoy cuesta $100 costaría $103 en un año."),
    "Comisión": ("Lo que cobra un fondo o una plataforma por su servicio.",
                 "Pagar 1 % cada año reduce mucho el ahorro a largo plazo."),
    "Alerta": ("Aviso que tú configuras para cuando un precio llegue a cierto límite.",
               "Avisarme si SPY baja 5 % desde su precio actual."),
    "Modelo de IA": ("Programa que aprende patrones de datos pasados para hacer estimaciones.",
                     "Puede equivocarse, sobre todo ante hechos nuevos."),
}

# Un aviso por cada parte de la página
AVISOS = {
    "general": "Herramienta educativa. No es asesoría financiera. "
               "Toda inversión puede perder valor.",
    "precios": "Son precios de cierre guardados, no precios en vivo. Revisa la fecha.",
    "movimientos": "Que un ETF haya subido hoy no significa que seguirá subiendo.",
    "indicadores": "Describen lo que ya pasó. No son señales de compra ni de venta. "
                   "Usan cierres ajustados por dividendos y pueden diferir de otras páginas.",
    "riesgo": "El riesgo mide cuánto se mueve el precio, no la probabilidad de perder. "
              "Un riesgo bajo no significa que sea seguro.",
    "nivel": "En nuestras pruebas, esta etiqueta acertó en cerca de la mitad de los casos. "
             "No la uses como única razón para decidir. Viene de un modelo distinto al del "
             "riesgo estimado, así que a veces no coinciden.",
    "bonos": "Los bonos de alto riesgo pueden moverse poco y aun así "
             "perder valor si quienes los emitieron no pagan.",
    "grupos": "Elegir ETF de grupos distintos ayuda a variar, "
              "pero no garantiza que estés diversificado.",
    "sugerencias": "Son los ETF de menor riesgo estimado de tus temas. "
                   "No son una recomendación de compra.",
    "retiro": "Son futuros simulados con unos 6 años de historia, no promesas. "
              "Los montos están en dólares y no descuentan inflación, comisiones ni impuestos.",
    "alertas": "Solo avisan mientras esta página está abierta. El precio viene de una sola "
               "bolsa (IEX) y puede diferir un poco del de otras páginas. "
               "Una alerta no significa que debas comprar o vender.",
    "noticias": "Las noticias son de otros sitios y la mayoría está en inglés. "
                "Un título llamativo no es un consejo de inversión.",
}
