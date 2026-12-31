"""Página de LoboTrading. Ábrela con: streamlit run pagina.py"""

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import altair as alt
import pandas as pd
import streamlit as st

import alertas
import clasificacion
import indicadores
import informacion
import noticias
import portafolio
import retiro
from agrupamiento import GRUPOS
from division import TABLA, cargar_tabla, dividir
from etfs import ETF_POR_TEMA
from glosario import AVISOS, GLOSARIO
from variables import PRECIOS

SECCIONES = ["Inicio", "ETF", "Retiro", "Mis alertas", "Glosario"]
PERIODOS = {
    "1 mes": pd.DateOffset(months=1),
    "6 meses": pd.DateOffset(months=6),
    "1 año": pd.DateOffset(years=1),
    "5 años": pd.DateOffset(years=5),
}
NIVELES = {"bajo": "🟢 Bajo", "medio": "🟡 Medio", "alto": "🔴 Alto"}
INFLACION = 0.03
AZUL = "#2a78d6"


# ---------- Datos ----------

@st.cache_data(show_spinner="Preparando los modelos. Tarda unos segundos la primera vez...")
def preparar(version):
    """Carga los datos y calcula riesgo y nivel. `version` cambia si cambian los archivos."""
    precios, tabla = retiro.cargar_precios(), cargar_tabla()
    limites = clasificacion.calcular_limites(dividir(tabla)[0])
    modelo = clasificacion.entrenar_modelo(tabla, clasificacion.etiquetar(tabla, limites))
    hoy = portafolio.pistas_de_hoy(precios)
    return {
        "precios": precios,
        "riesgos": portafolio.estimar_riesgos(precios, tabla),
        "niveles": dict(zip(hoy.index, modelo.predict(hoy))),
        "grupos": pd.read_csv(GRUPOS, index_col="simbolo")["grupo"].to_dict(),
        "nombres": informacion.cargar_nombres(),
    }


@st.cache_data(ttl=300, show_spinner="Buscando noticias...")
def buscar_noticias(simbolo):
    return noticias.obtener(simbolo)


@st.cache_data(ttl=50, show_spinner=False)
def precio_en_vivo(simbolos):
    """Precio actual de varios ETF. Se guarda unos segundos para no repetir consultas."""
    try:
        return alertas.precios_actuales(simbolos), None
    except alertas.ErrorAlerta as error:
        return {}, str(error)


def movimientos(precios, cuantos=10):
    """Los ETF que más subieron y los que más bajaron en el último día."""
    cambio = (precios.iloc[-1] / precios.iloc[-2] - 1).dropna().sort_values()
    return cambio[cambio > 0][::-1].head(cuantos), cambio[cambio < 0].head(cuantos)


def recortar(cierre, periodo):
    """Precios del periodo elegido, contando hacia atrás desde el último dato."""
    return cierre[cierre.index >= cierre.index[-1] - PERIODOS[periodo]]


# ---------- Ayudas para mostrar ----------

def escapar(texto):
    """Evita que símbolos como $ o [ ] cambien el formato del texto."""
    return re.sub(r"([\\`*_{}\[\]()#$<>~|:])", r"\\\1", texto)


def porcentaje(valor, decimales=1, signo=False):
    if valor is None or pd.isna(valor):
        return "Sin datos"
    return f"{valor:{'+' if signo else ''}.{decimales}%}"


def dinero(valor, decimales=2):
    return "Sin datos" if valor is None else f"${valor:,.{decimales}f}"


def abrir_etf(simbolo):
    """Lo usan los botones de las listas: abre la ficha de ese ETF."""
    st.session_state.etf = simbolo
    st.session_state.seccion = "ETF"


def buscar_etf():
    if st.session_state.etf:
        st.session_state.seccion = "ETF"


# ---------- Secciones ----------

def ver_inicio(datos):
    precios, nombres = datos["precios"], datos["nombres"]
    st.header("Movimientos del día")
    st.caption(f"Cierre del {precios.index[-1]:%d/%m/%Y}. {AVISOS['precios']}")
    st.write("Haz clic en un ETF para ver su gráfica.")
    suben, bajan = movimientos(precios)
    listas = (("Los que más suben", suben, "green", "▲"), ("Los que más bajan", bajan, "red", "▼"))
    for columna, (titulo, lista, color, flecha) in zip(st.columns(2), listas):
        with columna:
            st.subheader(titulo)
            if lista.empty:
                st.write("Ninguno en este día.")
            for simbolo, cambio in lista.items():
                nombre = escapar(nombres.get(simbolo, simbolo))
                st.button(f"**{simbolo}** :{color}[{flecha} {cambio:+.2%}] {nombre}",
                          key=f"lista_{simbolo}", on_click=abrir_etf, args=(simbolo,),
                          width="stretch")
    st.info(AVISOS["movimientos"])


def ver_grafica(simbolo, cierre):
    periodo = st.radio("Periodo", list(PERIODOS), index=2, horizontal=True, key="periodo")
    tramo = recortar(cierre, periodo)
    inicio_pedido = cierre.index[-1] - PERIODOS[periodo]
    # Una semana de margen por fines de semana y feriados
    if cierre.index[0] > inicio_pedido + pd.Timedelta(days=7):
        st.warning(f"Solo hay datos desde el {cierre.index[0]:%d/%m/%Y}.")
    if len(tramo) < 2:
        st.write("No hay suficientes precios para dibujar la gráfica.")
        return

    datos = tramo.rename("precio").rename_axis("fecha").reset_index()
    formato = "%m/%Y" if periodo in ("1 año", "5 años") else "%d/%m"
    eje_x = alt.X("fecha:T", title=None, axis=alt.Axis(format=formato, tickCount=6))
    base = alt.Chart(datos, title=f"{simbolo}: precio de cierre en dólares, {periodo}")
    cerca = alt.selection_point(nearest=True, on="pointerover", fields=["fecha"], empty=False)
    linea = base.mark_line(color=AZUL, strokeWidth=2).encode(
        eje_x, alt.Y("precio:Q", title=None, scale=alt.Scale(zero=False), axis=alt.Axis(format="$,.2f")))
    zona = base.mark_rule(strokeWidth=12, opacity=0).encode(
        eje_x, tooltip=[alt.Tooltip("fecha:T", title="Fecha", format="%d/%m/%Y"),
                        alt.Tooltip("precio:Q", title="Precio", format="$,.2f")]).add_params(cerca)
    punto = base.mark_point(color=AZUL, filled=True, size=70).encode(
        eje_x, y="precio:Q", opacity=alt.condition(cerca, alt.value(1), alt.value(0)))
    st.altair_chart(linea + zona + punto, width="stretch")

    cambio = tramo.iloc[-1] / tramo.iloc[0] - 1
    st.caption(f"Del {tramo.index[0]:%d/%m/%Y} al {tramo.index[-1]:%d/%m/%Y}: {cambio:+.1%}. "
               "La escala no empieza en cero. Precios ajustados por dividendos.")
    with st.expander("Ver los precios en una tabla"):
        st.dataframe(datos.sort_values("fecha", ascending=False), hide_index=True,
                     column_config={"fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                                    "precio": st.column_config.NumberColumn("Precio", format="$%.2f")})


def ver_indicadores(i):
    st.subheader("Indicadores")
    plazos = st.columns(4)
    for n, (plazo, valor) in enumerate(i["rendimientos"].items()):
        plazos[n % 4].metric(f"Rendimiento, {plazo.lower()}", porcentaje(valor, signo=True))
    rango = i["rango_52"] or {}
    a, b, c, d = st.columns(4)
    a.metric("Máximo de 52 semanas", dinero(rango.get("maximo")))
    b.metric("Mínimo de 52 semanas", dinero(rango.get("minimo")))
    c.metric("Desde el máximo", porcentaje(rango.get("desde_maximo"), signo=True))
    d.metric("Beta contra SPY", "Sin datos" if i["beta"] is None else f"{i['beta']:.2f}")
    a, b, c, d = st.columns(4)
    for columna, (dias, media) in zip((a, b, c), i["sma"].items()):
        columna.metric(f"SMA de {dias} días", dinero(media))
    d.metric("RSI", "Sin datos" if i["rsi"] is None else f"{i['rsi']:.0f}")
    a, b, _, _ = st.columns(4)
    a.metric("Volatilidad, 3 meses", porcentaje(i["vol_3m"]))
    b.metric("Volatilidad, 12 meses", porcentaje(i["vol_12m"]))
    if i["vol_3m"] is not None and i["vol_3m"] < 0.02:
        st.caption("Este ETF casi no se mueve, así que su RSI dice poco.")
    st.caption(AVISOS["indicadores"])


def ver_informacion(simbolo, datos):
    info = informacion.obtener(simbolo, datos["nombres"])
    st.subheader("¿Qué es y cómo opera?")
    if info["nota"]:
        st.caption(f"📝 {info['nota']}")
    st.markdown(f"**Contiene:** {info['contenido']}")
    st.markdown(f"**{info['titulo']}.** {info['como_opera']}")
    st.markdown(f"**Qué lo mueve:** {info['que_lo_mueve']}")
    st.markdown(f"**Cuidado:** {info['cuidado']}")
    if info["aviso"]:
        st.warning(info["aviso"])
    tipo = f" · Tipo de bono: {info['tipo_bono']}" if info["tipo_bono"] else ""
    st.markdown(f"Tema: {info['tema']}{tipo}")
    grupo = datos["grupos"].get(simbolo)
    parecidos = [s for s, g in datos["grupos"].items() if g == grupo and s != simbolo]
    if grupo is not None and parecidos:
        st.markdown(f"**Se ha comportado parecido a:** {', '.join(parecidos[:8])}")
        st.caption(AVISOS["grupos"])
    st.link_button("Ver ficha en Yahoo Finanzas", info["ficha"])


def ver_noticias(simbolo):
    st.subheader("Noticias")
    resultado = buscar_noticias(simbolo)
    if not resultado["disponible"]:
        st.warning("No se pudieron cargar las noticias. Puedes verlas en Yahoo Finanzas.")
    elif not resultado["noticias"]:
        st.write("No hay noticias recientes de este ETF.")
    for n in resultado["noticias"]:
        enlace = n["enlace"].replace("(", "%28").replace(")", "%29").replace(" ", "%20")
        st.markdown(f"[{escapar(n['titulo'])}]({enlace})  \n{n['fecha']} · {escapar(n['sitio'])}")
    st.link_button("Ver más noticias", resultado["ver_mas"])
    st.caption(AVISOS["noticias"])


def ver_etf(datos):
    simbolo = st.session_state.etf
    if not simbolo:
        st.info("Elige un ETF en el buscador de la izquierda o en las listas de Inicio.")
        return
    cierre = datos["precios"][simbolo].dropna()
    if cierre.empty:
        st.warning(f"No hay precios de {simbolo}.")
        return
    i = indicadores.calcular(datos["precios"], simbolo)
    st.header(simbolo)
    st.markdown(escapar(datos["nombres"].get(simbolo, simbolo)))
    a, b, c = st.columns(3)
    dia = i["rendimientos"]["1 día"]
    a.metric(f"Cierre del {cierre.index[-1]:%d/%m/%Y}", dinero(i["cierre"]),
             None if dia is None else f"{dia:+.2%}")
    b.metric("Riesgo estimado, 3 meses", porcentaje(datos["riesgos"].get(simbolo)))
    c.metric("Nivel de riesgo", NIVELES.get(datos["niveles"].get(simbolo), "Sin datos"))
    st.caption(f"{AVISOS['riesgo']} {AVISOS['nivel']}")
    ver_grafica(simbolo, cierre)
    ver_indicadores(i)
    ver_informacion(simbolo, datos)
    ver_noticias(simbolo)


def ver_retiro(datos):
    precios, riesgos = datos["precios"], datos["riesgos"]
    st.header("Ahorro para el retiro")
    st.warning(AVISOS["retiro"])

    st.subheader("1. Tus datos")
    a, b = st.columns(2)
    inicial = a.number_input("Inversión inicial (dólares)", 0, 10_000_000, 1000, 100, key="ret_inicial")
    mensual = b.number_input("Aportación mensual (dólares)", 0, 1_000_000, 100, 10, key="ret_mensual")
    edad = a.number_input("Edad actual", 18, 99, 22, key="ret_edad")
    edad_retiro = b.number_input("Edad de retiro", 19, 100, 60, key="ret_retiro")

    st.subheader("2. Tus preferencias")
    temas = st.multiselect("Temas que te interesan", list(ETF_POR_TEMA),
                           ["electricidad", "metales", "monedas"], key="ret_temas",
                           placeholder="Elige uno o más temas")
    perfil = st.radio("Perfil de riesgo", list(portafolio.PERFILES), index=1, horizontal=True,
                      key="ret_perfil", format_func=lambda p:
                      f"{p.capitalize()} (hasta {portafolio.PERFILES[p]:.0%} de riesgo)")
    if not temas:
        st.info("Elige al menos un tema para ver sugerencias.")
        return

    st.subheader("3. ETF sugeridos")
    lista = portafolio.sugerir(riesgos, temas)
    tabla = pd.DataFrame({
        "ETF": lista.index,
        "Nombre": [datos["nombres"].get(s, s) for s in lista.index],
        "Riesgo estimado": lista["riesgo"].to_numpy() * 100,
        "Nivel": [NIVELES.get(datos["niveles"].get(s), "Sin datos") for s in lista.index],
        "Tema": lista["tema"].to_numpy(),
        "Tipo de bono": lista["tipo_bono"].to_numpy(),
        "De tus temas": lista["preferido"].to_numpy(),
    })
    st.dataframe(tabla, hide_index=True, column_config={
        "Riesgo estimado": st.column_config.NumberColumn(format="%.1f %%")})
    st.caption(f"{AVISOS['sugerencias']} {AVISOS['riesgo']} {AVISOS['nivel']}")

    st.subheader("4. Tu portafolio")
    opciones = list(lista.index)
    # Si cambian los temas, quita los ETF que ya no están en la lista
    st.session_state.ret_elegidos = [s for s in st.session_state.get("ret_elegidos", []) if s in opciones]
    elegidos = st.multiselect(f"Elige hasta {retiro.MAX_ETF} ETF", opciones, key="ret_elegidos",
                              max_selections=retiro.MAX_ETF, placeholder="Elige tus ETF")
    if not elegidos:
        st.info("Elige al menos un ETF para ver tu estimación.")
        return
    try:
        resultado = retiro.simular(precios, elegidos, inicial, mensual, edad, edad_retiro)
        riesgo = portafolio.riesgo_portafolio(precios, riesgos, elegidos)
    except ValueError as error:
        st.error(str(error))
        return
    limite = portafolio.PERFILES[perfil]
    st.metric("Riesgo del portafolio", porcentaje(riesgo))
    if portafolio.revisar_perfil(riesgo, perfil):
        st.success(f"Respeta el límite de tu perfil {perfil} ({limite:.0%}).")
    else:
        st.warning(f"Supera el límite de tu perfil {perfil} ({limite:.0%}).")
    if any(informacion.obtener(s, {})["aviso"] for s in elegidos):
        st.warning(AVISOS["bonos"])

    st.subheader("5. Tu estimación")
    anios = edad_retiro - edad
    st.metric("Dinero que aportarías", dinero(resultado["aportado"], 0))
    for columna, nombre in zip(st.columns(3), ("pesimista", "medio", "optimista")):
        monto = resultado[nombre]
        columna.metric(f"Escenario {nombre}", dinero(monto, 0))
        columna.caption(f"En dólares de hoy: {escapar(dinero(monto / (1 + INFLACION) ** anios, 0))}")
    st.caption(f"Dólares de hoy: suponiendo una inflación de {INFLACION:.0%} al año. "
               "En 1 de cada 10 simulaciones se juntó menos que en el escenario pesimista.")


def hora_local(texto):
    return datetime.fromisoformat(texto).astimezone().strftime("%d/%m/%Y a las %H:%M:%S")


def describir(alerta):
    verbo = "suba a" if alerta["direccion"] == "sube" else "baje a"
    texto = f"{alerta['simbolo']}: avisar cuando {verbo} {dinero(alerta['limite'])}"
    if alerta["porcentaje"] is not None:
        signo = "+" if alerta["direccion"] == "sube" else "-"
        texto += f" ({signo}{alerta['porcentaje']:g} % desde {dinero(alerta['precio_inicial'])})"
    return texto


def agregar_aviso(alerta, precio, hora, simulado=False):
    st.session_state.setdefault("avisos", []).append(
        {"alerta": alerta, "precio": precio, "hora": hora, "simulado": simulado})


def quitar_aviso(numero):
    st.session_state.avisos.pop(numero)


def mostrar_avisos():
    """Avisos visibles en cualquier sección, hasta presionar Entendido."""
    for n, aviso in enumerate(st.session_state.get("avisos", [])):
        alerta = aviso["alerta"]
        verbo = "subió" if alerta["direccion"] == "sube" else "bajó"
        texto = (f"{alerta['simbolo']} {verbo} a {dinero(aviso['precio'])} el "
                 f"{hora_local(aviso['hora'])}. Tu límite era {dinero(alerta['limite'])}.")
        with st.container(border=True):
            if aviso["simulado"]:
                st.info(escapar(f"{texto} El precio es inventado y tu alerta no cambió."),
                        title="SIMULACIÓN: así se vería tu alerta", icon=":material/science:")
            else:
                st.error(escapar(texto), title="Se cumplió tu alerta",
                         icon=":material/notifications_active:")
            st.button("Entendido", key=f"entendido_{n}", on_click=quitar_aviso, args=(n,))


@st.fragment(run_every="60s")
def vigilar_alertas():
    """Cada minuto consulta los precios de las alertas activas."""
    try:
        simbolos = tuple(sorted({a["simbolo"] for a in alertas.cargar() if a["estado"] == "activa"}))
        if not simbolos:
            return
        precios, error = precio_en_vivo(simbolos)
        if error:
            st.warning(f"{error} Tus alertas no se revisaron.")
            return
        nuevas = alertas.revisar(precios)
    except alertas.ErrorAlerta as problema:
        st.warning(str(problema))
        return
    if nuevas:
        for alerta in nuevas:
            agregar_aviso(alerta, alerta["precio_cumplida"], alerta["cumplida"])
        st.rerun()


def _precio_de(simbolo):
    precios, error = precio_en_vivo((simbolo,))
    if error or simbolo not in precios:
        raise alertas.ErrorAlerta(error or f"Alpaca no tiene un precio reciente de {simbolo}.")
    return precios[simbolo]["precio"]


def hacer(accion, *datos):
    """Ejecuta lo que pide un botón y guarda el resultado para mostrarlo."""
    s = st.session_state
    try:
        if accion == "crear":
            if not s.al_etf:
                raise alertas.ErrorAlerta("Elige un ETF.")
            nueva = alertas.crear(s.al_etf, s.al_direccion, s.al_tipo, s.al_valor, _precio_de(s.al_etf))
            s.al_valor = None
            mensaje = f"Alerta creada. {describir(nueva)}."
        elif accion == "pausar":
            alertas.pausar(*datos)
            mensaje = "Alerta en pausa."
        elif accion == "reanudar":
            alertas.reanudar(datos[0], _precio_de(datos[1]))
            mensaje = "Alerta activa otra vez."
        elif accion == "borrar":
            alertas.borrar(*datos)
            mensaje = "Alerta borrada."
        else:
            mensaje = probar(s.al_probar, s.al_simulado)
        s.resultado = ("success", mensaje) if mensaje else None
    except alertas.ErrorAlerta as error:
        s.resultado = ("error", str(error))


def probar(id_alerta, precio):
    """Usa un precio inventado. No guarda nada ni cambia la alerta."""
    alerta = next((a for a in alertas.cargar() if a["id"] == id_alerta), None)
    if alerta is None:
        raise alertas.ErrorAlerta("Elige una alerta para probar.")
    if precio is None or precio <= 0:
        raise alertas.ErrorAlerta("El precio simulado debe ser mayor que cero.")
    if not alertas.se_cumple(alerta, precio):
        return f"SIMULACIÓN: con {dinero(precio)} la alerta no se activaría."
    agregar_aviso(alerta, precio, datetime.now(timezone.utc).isoformat(), simulado=True)
    return None


def ver_alertas(datos):
    nombres = datos["nombres"]
    st.header("Mis alertas")
    st.caption(AVISOS["alertas"])
    resultado = st.session_state.pop("resultado", None)
    if resultado:
        getattr(st, resultado[0])(escapar(resultado[1]))

    st.subheader("Crear una alerta")
    simbolos = sorted(datos["precios"].columns)
    actual = st.session_state.etf
    simbolo = st.selectbox("ETF", simbolos, key="al_etf", placeholder="Elige un ETF",
                           index=simbolos.index(actual) if actual else None,
                           format_func=lambda s: f"{s} · {nombres.get(s, s)}")
    if simbolo:
        precios, error = precio_en_vivo((simbolo,))
        if simbolo in precios:
            p = precios[simbolo]
            st.markdown(escapar(f"Precio actual de {simbolo}: {dinero(p['precio'])}, "
                                f"del {hora_local(p['hora'])}."))
        else:
            st.warning(error or f"Alpaca no tiene un precio reciente de {simbolo}.")
    a, b, c = st.columns(3)
    a.radio("Avisar cuando", ["sube", "baja"], horizontal=True, key="al_direccion",
            format_func={"sube": "Suba", "baja": "Baje"}.get)
    tipo = b.radio("Límite en", ["precio", "porcentaje"], horizontal=True, key="al_tipo",
                   format_func={"precio": "Precio", "porcentaje": "Porcentaje"}.get)
    c.number_input("Límite en dólares" if tipo == "precio" else "Porcentaje desde el precio actual",
                   value=None, step=1.0, format="%.2f", key="al_valor", placeholder="Ejemplo: 5")
    st.button("Crear alerta", type="primary", key="al_crear", on_click=hacer, args=("crear",))

    lista = alertas.cargar()
    pendientes = [x for x in lista if x["estado"] != "cumplida"]
    st.subheader("Tus alertas")
    if not pendientes:
        st.write("No tienes alertas activas ni en pausa.")
    for x in pendientes:
        activa = x["estado"] == "activa"
        with st.container(border=True):
            st.markdown(escapar(describir(x)))
            st.caption(f"{'Activa' if activa else 'En pausa'} · Creada el {hora_local(x['creada'])}")
            with st.container(horizontal=True):
                if activa:
                    st.button("Pausar", key=f"pausar_{x['id']}", on_click=hacer, args=("pausar", x["id"]))
                else:
                    st.button("Reanudar", key=f"reanudar_{x['id']}", on_click=hacer,
                              args=("reanudar", x["id"], x["simbolo"]))
                st.button("Borrar", key=f"borrar_{x['id']}", on_click=hacer, args=("borrar", x["id"]))

    if pendientes:
        st.subheader("Probar alerta")
        st.write("Para la presentación: escribe un precio inventado y mira cómo sería el aviso.")
        textos = {x["id"]: describir(x) for x in pendientes}
        a, b = st.columns(2)
        elegida = a.selectbox("Alerta", list(textos), key="al_probar", format_func=textos.get)
        limite = next((x["limite"] for x in pendientes if x["id"] == elegida), None)
        # Al cambiar de alerta, propone su límite como precio simulado
        if st.session_state.get("al_ultima") != elegida:
            st.session_state.al_ultima, st.session_state.al_simulado = elegida, limite
        b.number_input("Precio simulado en dólares", step=1.0, format="%.2f", key="al_simulado")
        st.button("Probar alerta", key="al_boton_probar", on_click=hacer, args=("probar",))

    cumplidas = [x for x in lista if x["estado"] == "cumplida"]
    if cumplidas:
        st.subheader("Historial de alertas cumplidas")
        for x in sorted(cumplidas, key=lambda x: x["cumplida"], reverse=True):
            with st.container(border=True):
                st.markdown(escapar(f"{describir(x)}. Se cumplió con {dinero(x['precio_cumplida'])} "
                                    f"el {hora_local(x['cumplida'])}."))
                st.button("Borrar", key=f"borrar_{x['id']}", on_click=hacer, args=("borrar", x["id"]))


def ver_glosario():
    st.header("Glosario")
    st.write("Palabras que aparecen en la página, explicadas para principiantes.")
    for palabra, (significado, ejemplo) in GLOSARIO.items():
        st.markdown(f"**{palabra}.** {escapar(significado)}  \n*{escapar(ejemplo)}*")


def main():
    st.set_page_config(page_title="LoboTrading", page_icon="🐺", layout="wide")
    faltan = [a.name for a in (PRECIOS, TABLA, GRUPOS) if not a.exists()]
    if faltan:
        st.error(f"Faltan archivos en data/: {', '.join(faltan)}. Sigue los pasos del README.")
        return
    datos = preparar(tuple(a.stat().st_mtime for a in (PRECIOS, TABLA, GRUPOS)))
    nombres = datos["nombres"]

    # Conserva lo escrito en Retiro al cambiar de sección
    for clave in list(st.session_state):
        if clave.startswith("ret_") or clave == "periodo":
            st.session_state[clave] = st.session_state[clave]

    st.sidebar.title("🐺 LoboTrading")
    st.sidebar.selectbox("Buscar un ETF", sorted(datos["precios"].columns), index=None, key="etf",
                         on_change=buscar_etf, placeholder="Escribe un símbolo o nombre",
                         format_func=lambda s: f"{s} · {nombres.get(s, s)}")
    seccion = st.sidebar.radio("Secciones", SECCIONES, key="seccion")
    st.sidebar.caption(AVISOS["general"])

    mostrar_avisos()
    vigilar_alertas()
    if seccion == "Inicio":
        ver_inicio(datos)
    elif seccion == "ETF":
        ver_etf(datos)
    elif seccion == "Retiro":
        ver_retiro(datos)
    elif seccion == "Mis alertas":
        try:
            ver_alertas(datos)
        except alertas.ErrorAlerta as error:
            st.error(str(error))
    else:
        ver_glosario()


main()
