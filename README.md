# LoboTrading

Página web educativa que ayuda a jóvenes a entender el riesgo de los ETF antes de ahorrar para su retiro.

Un ETF es un fondo que se compra como una acción y reúne muchas inversiones.

## Qué hace

Usa precios históricos de Alpaca de 219 ETF y tres modelos de inteligencia artificial:

- **Regresión:** estima cuánto se moverá un ETF en los próximos 3 meses.
- **Clasificación:** indica si su riesgo de caída es bajo, medio o alto.
- **Agrupamiento:** encuentra ETF que se comportan de forma parecida.

La página muestra los ETF que más suben y bajan, una ficha con gráfica, indicadores y noticias de cada uno, un simulador de retiro con tres escenarios, alertas de precio y un glosario. Las alertas solo avisan mientras la página está abierta.

## Cómo usarlo en Linux o Mac

1. Descarga el proyecto e instala lo necesario:

   ```bash
   git clone https://github.com/galletitadenuez/lobotrading.git
   cd lobotrading
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

   En Windows, activa el entorno con `.venv\Scripts\activate`.

2. Crea un archivo `.env` con tus claves gratuitas de Alpaca (Paper Trading). Nunca lo subas a GitHub:

   ```
   ALPACA_KEY=tu_clave
   ALPACA_SECRET=tu_clave_secreta
   ```

3. Descarga los datos y prepara los modelos, en este orden:

   ```bash
   python src/descarga.py
   python src/variables.py
   python src/agrupamiento.py
   python src/informacion.py
   ```

4. Abre la página:

   ```bash
   streamlit run pagina.py
   ```

Para ver las métricas: `python src/regresion.py` y `python src/clasificacion.py`.

## Tecnologías

Python, pandas, scikit-learn y Streamlit.

## Aviso

Herramienta educativa. No es asesoría financiera.
