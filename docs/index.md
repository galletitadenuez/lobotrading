# LoboTrading: entender el riesgo de los ETF antes de ahorrar para el retiro

**Equipo 10:** Sonia Celeste Loyo Uchino, Aline Hortensia Fernández Bravo y Gustavo De Leon Cruz

**Código:** [github.com/galletitadenuez/lobotrading](https://github.com/galletitadenuez/lobotrading)

> Herramienta educativa. No es asesoría financiera.

## 1. Introducción

Un ETF es un fondo que se compra como una acción y reúne muchas inversiones. Es una forma sencilla de empezar a invertir, pero dos ETF pueden tener riesgos muy distintos, y esa diferencia no siempre es clara para quien empieza.

LoboTrading es una página educativa para jóvenes que quieren entender ese riesgo antes de ahorrar para su retiro. Usa tres modelos de aprendizaje automático sobre una misma base de datos:

| Problema | Pregunta |
|---|---|
| Regresión | ¿Cuánto se moverá este ETF en los próximos 3 meses? |
| Clasificación | ¿Su riesgo de caída es bajo, medio o alto? |
| Agrupamiento | ¿Qué ETF se comportan de forma parecida? |

### Por qué importa a los jóvenes

En México, 42.2 % de las personas de 18 a 70 años tenía en 2024 una cuenta de ahorro para el retiro o afore. Entre los jóvenes de 18 a 29 años, la proporción baja a **30.0 %**. De esos jóvenes con cuenta, solo 7.5 % hacía aportaciones voluntarias (INEGI, 2025).

Parte de la diferencia puede deberse a que muchos jóvenes aún estudian o no tienen un empleo formal, que es como suele abrirse una afore. Aun así, empezar pronto da más años para ahorrar, y quien decide invertir por su cuenta necesita entender el riesgo que toma.

*Las cifras de jóvenes son un cálculo propio con los datos abiertos de la ENIF 2024 (preguntas 9.1 y 9.3, con el factor de expansión por persona). El mismo cálculo reproduce las cifras que publica el INEGI para toda la población: 42.2 % con cuenta y 7.9 % con aportaciones voluntarias.*

### Revisión de literatura

- **Markowitz (1952)** propuso evaluar las inversiones en conjunto, tomando en cuenta cómo se mueven unas respecto a otras. Es la base de nuestro cálculo del riesgo del portafolio.
- **Breiman (2001)** presentó Random Forest, que combina muchos árboles de decisión. Es el algoritmo de nuestros modelos de regresión y clasificación.
- **Poon y Granger (2003)** revisaron estudios sobre la predicción de la volatilidad en los mercados financieros, el tema de nuestra regresión.
- **Rousseeuw (1987)** propuso la silueta, la medida con la que elegimos el número de grupos.

**PENDIENTE (equipo):** leer los artículos y agregar qué encontró cada uno y en qué se parece o se distingue de este proyecto.

## 2. Metodología

### Datos

Usamos precios de cierre diarios de 219 ETF, obtenidos de Alpaca, del 4 de enero de 2021 al 29 de diciembre de 2026. Son 1,504 días por ETF, ajustados por dividendos y divisiones. No hay fechas faltantes, valores vacíos ni duplicados. Excluimos los ETF apalancados e inversos.

Los ETF se organizan en 17 temas, como mercado general, metales, monedas, bonos, electricidad y otros países.

### Variables

Tomamos un ejemplo de cada ETF cada 21 días de bolsa, cerca de un mes. En total son 12,483 ejemplos.

| Variable | Qué mide | Uso |
|---|---|---|
| Volatilidad de 3 y 12 meses | Cuánto se movió el precio | Pista |
| Rendimiento de 3 y 12 meses | Cuánto ganó o perdió | Pista |
| Caída de 12 meses | Distancia al máximo del último año | Pista |
| Volatilidad futura | Cuánto se moverá en los siguientes 63 días de bolsa | Meta de la regresión |
| Caída futura | Mayor caída en los siguientes 63 días de bolsa | Meta de la clasificación |

Las pistas usan solo información del pasado. Lo comprobamos alterando los precios futuros: las pistas no cambiaron.

### División por fechas

| Parte | Ejemplos | Periodo |
|---|---|---|
| Entrenamiento | 8,541 | Enero de 2022 a marzo de 2025 |
| Prueba | 3,285 | Julio de 2025 a septiembre de 2026 |

Dejamos 100 días libres entre ambas partes, porque las metas miran 3 meses hacia adelante. No ajustamos los modelos con los datos de prueba.

### Modelos y referencias

- **Regresión:** Random Forest con 300 árboles. La referencia supone que los próximos 3 meses serán como los últimos 3.
- **Clasificación:** Random Forest con 300 árboles. Los límites entre niveles dividen los datos de entrenamiento en tres partes iguales: bajo, menos de 2.5 % de caída; medio, de 2.5 % a 7.8 %; alto, 7.8 % o más. Hay dos referencias: responder siempre lo mismo y una regla simple que usa solo la volatilidad reciente.
- **Agrupamiento:** K-Means sobre el promedio de las cinco pistas de cada ETF, en la misma escala. Probamos de 2 a 7 grupos y elegimos el de mayor silueta.

### Portafolio y simulador de retiro

El riesgo de un portafolio de hasta 5 ETF combina la volatilidad estimada por la regresión con las correlaciones del último año, en partes iguales.

El simulador crea 5,000 futuros eligiendo al azar rendimientos mensuales del pasado. Muestra tres escenarios: pesimista (percentil 10), medio (percentil 50) y optimista (percentil 90).

## 3. Resultados

### Regresión

| | MAE | RMSE | R² |
|---|---|---|---|
| Random Forest | 0.0391 | **0.0634** | **0.765** |
| Referencia | 0.0391 | 0.0666 | 0.741 |

El modelo empata con la referencia en error medio y la supera por poco en RMSE y R². Su error es menor en 87 de los 219 ETF. La pista más importante es la volatilidad de 3 meses, con 82 % del peso.

![Gráfica de puntos: volatilidad estimada contra volatilidad real, con la línea de estimación perfecta](imagenes/regresion.png)

Cada punto es un ETF en una fecha de prueba. Los puntos sobre la línea se movieron más de lo que estimó el modelo. Los casos con más movimiento son los que más se alejan: en los de volatilidad real mayor a 80 %, el modelo se quedó corto.

### Clasificación

| | F1 macro | Aciertos |
|---|---|---|
| Random Forest | 0.469 | 47.5 % |
| Responder siempre "alto" | 0.115 | 20.9 % |
| Regla simple | **0.528** | **54.2 %** |

| Real / Modelo | Bajo | Medio | Alto |
|---|---|---|---|
| **Bajo** | 707 | 462 | 363 |
| **Medio** | 270 | 387 | 409 |
| **Alto** | 73 | 147 | 467 |

El modelo detecta 467 de los 687 casos de riesgo alto (68 %). En 73 casos de riesgo alto respondió "bajo", su error más delicado. La regla simple obtuvo mejores resultados que el modelo.

![Gráfica de barras del F1: regla simple 0.528, Random Forest 0.469 y responder siempre lo mismo 0.115](imagenes/clasificacion.png)

### Agrupamiento

| Grupos | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| Silueta | 0.376 | 0.430 | 0.423 | 0.427 | 0.422 | **0.458** |

Elegimos 7 grupos. Los nombres son una interpretación del equipo:

| Grupo | ETF | Volatilidad de 12 meses | Rendimiento de 12 meses | Ejemplos |
|---|---|---|---|---|
| Muy tranquilos | 46 | 5.7 % | 1.9 % | BND, HYG, UUP |
| Moderados | 64 | 17.0 % | 10.0 % | SPY, VEA, XLU |
| Moderados sin ganancia | 29 | 17.5 % | 0.3 % | TLT, VNQ, INDA |
| Movidos con ganancia alta | 33 | 22.4 % | 18.2 % | QQQ, GLD, EWW |
| Movidos con ganancia baja | 23 | 28.0 % | 6.8 % | CPER, KRE, XBI |
| Muy movidos con ganancia alta | 16 | 33.7 % | 27.2 % | SLV, SMH, GDX |
| Muy movidos con pérdida | 8 | 42.6 % | -3.4 % | TAN, UNG, KWEB |

![Gráfica de puntos: volatilidad y rendimiento de cada ETF y promedio de los 7 grupos](imagenes/agrupamiento.png)

La gráfica muestra dos de las cinco variables que usa el modelo, por eso algunos grupos parecen mezclarse.

### Riesgo del portafolio

Lo probamos con 1,500 portafolios de 5 ETF elegidos al azar en 15 fechas del periodo de prueba, usando solo la información disponible en cada fecha.

| Forma de estimar | Error medio (MAE) |
|---|---|
| Con correlaciones | **0.0247** |
| Repetir los últimos 3 meses | 0.0267 |
| Promedio simple de los ETF | 0.0603 |

El riesgo real fue mayor que el estimado en 36 % de los casos.

### Simulador de retiro

Ejemplo: $5,000 iniciales y $1,000 al mes, de los 22 a los 60 años, con SPY, BND, GLD, XLU y VEA.

| | Dólares |
|---|---|
| Aportado | 461,000 |
| Escenario pesimista | 2,007,625 |
| Escenario medio | 3,845,142 |
| Escenario optimista | 7,719,753 |

Con una inflación de 3 % anual, el escenario medio equivale a cerca de 1.25 millones de dólares de hoy.

### Página

La página, hecha con Streamlit, muestra los ETF que más suben y bajan, una ficha de cada uno con gráfica, riesgo, indicadores, información y noticias, el simulador de retiro, alertas de precio y un glosario.

**Sugerencias para el retiro.** La persona elige temas y la página ordena los ETF del menor al mayor riesgo estimado. También explica qué significa ese riesgo.

![Tabla de ETF sugeridos con su riesgo estimado, nivel y tema](imagenes/pagina_sugerencias.png)

**Portafolio y tres escenarios.** Ejemplo con UUP, FXE, XLU y GLD: $1,000 iniciales y $100 al mes, de los 22 a los 60 años. Cada escenario se muestra también en dólares de hoy, suponiendo una inflación de 3 % anual.

![Riesgo del portafolio de 10.6 % y escenarios pesimista, medio y optimista](imagenes/pagina_retiro.png)

**Alertas de precio.** La página avisa cuando un ETF llega a un límite. Esta captura es una simulación con precios inventados.

![Aviso de simulación de una alerta y lista de alertas creadas](imagenes/pagina_alertas.png)

**Glosario.** Explica con ejemplos las palabras que aparecen en la página.

![Glosario con definiciones y ejemplos para principiantes](imagenes/pagina_glosario.png)

## 4. Discusión y conclusiones

**La volatilidad reciente ya dice mucho.** Suponer que todo seguirá igual fue una referencia difícil de superar. La regresión mejora poco, y la clasificación pierde contra una regla que usa solo ese dato.

**Predecir caídas fue más difícil que predecir movimiento.** La volatilidad suele mantenerse por periodos, mientras que una caída puede depender de noticias que no aparecen en los precios pasados. El modelo de clasificación acierta en cerca de la mitad de los casos, así que la página advierte que no debe usarse como única razón para decidir.

**Combinar ETF distintos redujo el riesgo estimado.** Tomar en cuenta las correlaciones dio un error mucho menor que promediar los riesgos, en línea con la idea de Markowitz.

### Limitaciones

- Seis años de historia son pocos, sobre todo para proyectar casi 40 años de ahorro.
- El simulador repite meses del pasado: no incluye crisis distintas a las ya vistas, comisiones ni impuestos.
- Varios ETF son casi iguales entre sí, como SPY y VOO, así que los ejemplos no son del todo independientes.
- Solo incluimos ETF que existen hoy. Los que cerraron no aparecen, y eso puede hacer que los resultados se vean mejores.
- El riesgo mide cuánto se mueve el precio. En los bonos no refleja la posibilidad de que el emisor no pague.
- Los grupos comparan volatilidad, rendimiento y caídas, no si los precios suben y bajan juntos.
- Los límites de los perfiles de riesgo (10 %, 15 % y 25 %) son una propuesta del equipo.
- Las descripciones de los ETF no se han verificado con sus emisores.

### Trabajo futuro

- Analizar la deuda de las empresas que componen cada ETF. No se incluyó porque este proyecto estudia los ETF a partir de sus precios históricos, y ese análisis requiere los datos financieros de cada empresa.
- Probar otros modelos y variables, comparándolos solo con datos de entrenamiento.
- Usar más años de historia, que incluyan otras crisis.

**PENDIENTE (equipo):** conclusión propia: qué aprendieron y qué harían distinto.

## 5. Trabajo en equipo

| Integrante | Qué hizo |
|---|---|
| Sonia Celeste Loyo Uchino | PENDIENTE |
| Aline Hortensia Fernández Bravo | PENDIENTE |
| Gustavo De Leon Cruz | PENDIENTE |

## 6. Referencias

- Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5-32. <https://doi.org/10.1023/A:1010933404324>
- Instituto Nacional de Estadística y Geografía [INEGI]. (2025). *Encuesta Nacional de Inclusión Financiera (ENIF) 2024. Reporte de resultados 7/25*. <https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/enif/ENIF2024_RR.pdf>. Datos abiertos: <https://www.inegi.org.mx/programas/enif/2024/>
- Markowitz, H. (1952). Portfolio selection. *The Journal of Finance, 7*(1), 77-91. <https://doi.org/10.1111/j.1540-6261.1952.tb01525.x>
- Poon, S.-H., y Granger, C. W. J. (2003). Forecasting volatility in financial markets: A review. *Journal of Economic Literature, 41*(2), 478-539. <https://doi.org/10.1257/jel.41.2.478>
- Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. *Journal of Computational and Applied Mathematics, 20*, 53-65. <https://doi.org/10.1016/0377-0427(87)90125-7>
- Alpaca. Market Data API. <https://docs.alpaca.markets>
- Bibliotecas de Python: pandas, scikit-learn, Streamlit y Altair.
