import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO

# Configuración de la página web
st.set_page_config(page_title="Portal DAMEC - Gestión de Órdenes (Cloud)", layout="wide")

# --- ESTILOS CSS Y COLORES CORPORATIVOS ---
st.markdown("""
    <style>
    .main {
        background-color: #F8F9FA;
    }
    h1, h2, h3 {
        color: #005F73;
    }
    .stMetric {
        background-color: #FFFFFF;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    </style>
""", unsafe_allow_html=True)

MAPA_MESES = {
    1: "01 - Ene",
    2: "02 - Feb",
    3: "03 - Mar",
    4: "04 - Abr",
    5: "05 - May",
    6: "06 - Jun",
    7: "07 - Jul",
    8: "08 - Ago",
    9: "09 - Sep",
    10: "10 - Oct",
    11: "11 - Nov",
    12: "12 - Dic",
}

NORMALIZACION_ESTATUS = {
    "cancelado": "Cancelado",
    "cancelada": "Cancelado",
    "en proceso": "en proceso",
    "facturado": "facturado",
    "facturada": "facturado",
    "pendiente": "pendiente",
}

COLOR_ESTATUS_MAP = {
    "Cancelado": "#000000",   # Negro
    "en proceso": "#0096C7",  # Azul corporativo
    "facturado": "#1B4332",   # Verde oscuro
    "pendiente": "#E56B6F",   # Rojo suave
}


def normalizar_estatus(valor):
    if pd.isna(valor):
        return None
    texto = str(valor).strip()
    if not texto:
        return None
    return NORMALIZACION_ESTATUS.get(texto.lower(), texto)


# --- CARGA Y PREPARACIÓN DE DATOS DESDE GOOGLE SHEETS ---
@st.cache_data(ttl=60)
def cargar_datos():
    sheet_id = "1ltNCZkGh1LNNDepLPmaZG0eY9RJ3gIaLmfyQzy3WTHs"
    url_csv = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"
    df = pd.read_csv(url_csv)
    df = df.dropna(how="all")

    if "Horas" in df.columns:
        df["Horas"] = pd.to_numeric(df["Horas"], errors="coerce").fillna(0)

    for col_fecha in ["Fecha de Planificación", "Fecha de Ejecución"]:
        if col_fecha in df.columns:
            df[col_fecha] = pd.to_datetime(df[col_fecha], dayfirst=True, errors="coerce")

    if "Fecha de Planificación" in df.columns:
        df["Año_Plan"] = df["Fecha de Planificación"].dt.year.dropna().astype(int)
        df["Mes_Plan"] = df["Fecha de Planificación"].dt.month.map(MAPA_MESES)
        df["Periodo_Plan"] = df["Fecha de Planificación"].dt.to_period("M").astype(str)

    if "Fecha de Ejecución" in df.columns:
        df["Año_Ejec"] = df["Fecha de Ejecución"].dt.year.dropna().astype(int)
        df["Mes_Ejec"] = df["Fecha de Ejecución"].dt.month.map(MAPA_MESES)
        df["Periodo_Ejec"] = df["Fecha de Ejecución"].dt.to_period("M").astype(str)

    # Clasificación directa desde la columna "Estatus"
    if "Estatus" in df.columns:
        df["Clasificacion_Orden"] = df["Estatus"].apply(normalizar_estatus)
    else:
        df["Clasificacion_Orden"] = "Sin Estatus"

    return df


df_global = cargar_datos()
lista_responsables = sorted(df_global["Responsable"].dropna().unique().tolist())

# --- DICCIONARIO DE CREDENCIALES ESTABLECIDAS ---
credenciales = {
    "Administrador (Global)": "Admin2026*",
    "AC": "Damec1*",
    "LM": "Damec9*",
    "GN": "Damec5*",
    "DEC": "Damec11*",
    "DSC": "Damec12*",
    "LV": "Damec7*",
    "JCM": "Damec10*",
    "JSV": "Damec2*",
    "DCV": "Damec6*"
}


# --- GESTIÓN DE SESIÓN ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
if "usuario_actual" not in st.session_state:
    st.session_state.usuario_actual = ""

# --- PANTALLA DE LOGIN ---
if not st.session_state.autenticado:
    col_l1, col_l2, col_l3 = st.columns([1, 1.2, 1])
    with col_l2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        try:
            st.image("Logo DAMEC.png", width=220)
        except Exception:
            st.markdown("<h1>DAMEC SAS</h1>", unsafe_allow_html=True)

        st.subheader("🔐 Inicio de Sesión - Portal HSEQ")
        st.markdown("Ingrese sus credenciales corporativas para acceder a las órdenes.")

        with st.form("form_login"):
            perfiles_disponibles = ["Administrador (Global)"] + lista_responsables
            usuario_ingreso = st.selectbox("Seleccione su Usuario / Perfil", perfiles_disponibles)
            password_ingreso = st.text_input("Contraseña", type="password")

            btn_login = st.form_submit_button("Ingresar al Portal", use_container_width=True)

            if btn_login:
                if usuario_ingreso in credenciales and credenciales[usuario_ingreso] == password_ingreso:
                    st.session_state.autenticado = True
                    st.session_state.usuario_actual = usuario_ingreso
                    st.rerun()
                else:
                    st.error("Contraseña incorrecta. Por favor verifique sus datos.")
    st.stop()

# --- APLICACIÓN PRINCIPAL (UNA VEZ AUTENTICADO) ---
usuario_actual = st.session_state.usuario_actual

col_head1, col_head2 = st.columns([4, 1])
with col_head1:
    st.title("📊 Portal de Gestión de Órdenes - DAMEC SAS (Cloud)")
with col_head2:
    try:
        st.image("Logo DAMEC.png", width=160)
    except Exception:
        st.write("DAMEC SAS")

st.markdown("---")

# --- BARRA LATERAL: CONTROL DE SESIÓN Y FILTRADO EN CASCADA ---
st.sidebar.header(f"👤 Usuario: {usuario_actual}")
if st.sidebar.button("🚪 Cerrar Sesión"):
    st.session_state.autenticado = False
    st.session_state.usuario_actual = ""
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.header("🔍 Buscador y Filtros Avanzados")

columnas_fecha_disp = [c for c in ["Fecha de Planificación", "Fecha de Ejecución"] if c in df_global.columns]
tipo_fecha_sel = st.sidebar.selectbox(
    "Columna de fecha de referencia",
    columnas_fecha_disp if columnas_fecha_disp else ["Fecha de Planificación"],
)

col_anio = "Año_Plan" if tipo_fecha_sel == "Fecha de Planificación" else "Año_Ejec"
col_mes = "Mes_Plan" if tipo_fecha_sel == "Fecha de Planificación" else "Mes_Ejec"
col_periodo = "Periodo_Plan" if tipo_fecha_sel == "Fecha de Planificación" else "Periodo_Ejec"

busqueda_secuencia = st.sidebar.text_input("🔍 Buscar por Secuencia", "")

if usuario_actual == "Administrador (Global)":
    df_usuario = df_global.copy()
    resp_seleccionados = st.sidebar.multiselect(
        "Filtrar por Responsable",
        sorted(df_usuario["Responsable"].dropna().unique().tolist()),
    )
    if resp_seleccionados:
        df_usuario = df_usuario[df_usuario["Responsable"].isin(resp_seleccionados)]
else:
    df_usuario = df_global[df_global["Responsable"] == usuario_actual].copy()

if busqueda_secuencia.strip() != "":
    df_usuario = df_usuario[
        df_usuario["Secuencia"].astype(str).str.contains(busqueda_secuencia.strip(), case=False, na=False)
    ]

if col_anio in df_usuario.columns:
    anios_disp = sorted(df_usuario[col_anio].dropna().unique().tolist())
    anios_sel = st.sidebar.multiselect("Filtrar por Año", anios_disp)
    if anios_sel:
        df_usuario = df_usuario[df_usuario[col_anio].isin(anios_sel)]

if col_mes in df_usuario.columns:
    meses_disp = sorted(df_usuario[col_mes].dropna().unique().tolist())
    meses_sel = st.sidebar.multiselect("Filtrar por Mes", meses_disp)
    if meses_sel:
        df_usuario = df_usuario[df_usuario[col_mes].isin(meses_sel)]

arl_opciones = sorted(df_usuario["ARL"].dropna().unique().tolist())
arl_seleccionadas = st.sidebar.multiselect("Filtrar por ARL", arl_opciones)
if arl_seleccionadas:
    df_usuario = df_usuario[df_usuario["ARL"].isin(arl_seleccionadas)]

empresa_opciones = sorted(df_usuario["Empresa"].dropna().unique().tolist())
empresa_seleccionadas = st.sidebar.multiselect("Filtrar por Empresa", empresa_opciones)
if empresa_seleccionadas:
    df_usuario = df_usuario[df_usuario["Empresa"].isin(empresa_seleccionadas)]

estado_opciones = sorted(df_usuario["Estado de vencimiento"].dropna().unique().tolist())
estado_seleccionados = st.sidebar.multiselect("Filtrar por Estado de Vencimiento", estado_opciones)
if estado_seleccionados:
    df_usuario = df_usuario[df_usuario["Estado de vencimiento"].isin(estado_seleccionados)]

if st.sidebar.button("🔄 Sincronizar con Google Sheets"):
    st.cache_data.clear()
    st.rerun()

# --- VALIDACIÓN DE DATOS ---
if df_usuario.empty:
    st.warning("No hay registros que coincidan con los filtros o la búsqueda seleccionada.")
else:
    # --- PANEL 1: MÉTRICAS PRINCIPALES ---
    titulo_panel = (
        "Resumen Global (Administrador)"
        if usuario_actual == "Administrador (Global)"
        else f"Resumen de Gestión: {usuario_actual}"
    )
    st.subheader(f"📈 {titulo_panel}")

    def calcular_metricas(df, estado):
        sub_df = df[df["Estado de vencimiento"].astype(str).str.lower() == estado.lower()]
        return len(sub_df), sub_df["Horas"].sum()

    t_ordenes, t_horas = len(df_usuario), df_usuario["Horas"].sum()
    v_ordenes, v_horas = calcular_metricas(df_usuario, "Vencida")
    pv_ordenes, pv_horas = calcular_metricas(df_usuario, "Por vencerse")
    ep_ordenes, ep_horas = calcular_metricas(df_usuario, "en proceso")
    fac_ordenes, fac_horas = calcular_metricas(df_usuario, "Facturado")
    ent_ordenes, ent_horas = calcular_metricas(df_usuario, "En tiempos")
    can_ordenes, can_horas = calcular_metricas(df_usuario, "Cancelado")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Órdenes", t_ordenes, f"{t_horas:,.1f} hrs")
    col2.metric("Vencidas", v_ordenes, f"{v_horas:,.1f} hrs", delta_color="inverse")
    col3.metric("Por Vencerse", pv_ordenes, f"{pv_horas:,.1f} hrs")
    col4.metric("En Proceso", ep_ordenes, f"{ep_horas:,.1f} hrs")

    col5, col6, col7 = st.columns(3)
    col5.metric("Facturadas", fac_ordenes, f"{fac_horas:,.1f} hrs")
    col6.metric("En Tiempos", ent_ordenes, f"{ent_horas:,.1f} hrs")
    col7.metric("Canceladas", can_ordenes, f"{can_horas:,.1f} hrs")

    st.markdown("---")

    # --- PANEL 2: CONSOLIDADO POR ARL ---
    st.subheader("🏢 Consolidado por ARL")

    df_arl = (
        df_usuario.groupby("ARL", dropna=False)
        .agg(Total_Ordenes=("Secuencia", "count"), Total_Horas=("Horas", "sum"))
        .reset_index()
    )

    col_arl1, col_arl2 = st.columns(2)

    with col_arl1:
        st.markdown("##### Tabla de Resumen por ARL")
        st.dataframe(df_arl, use_container_width=True)

    with col_arl2:
        st.markdown("##### Distribución Porcentual de Órdenes por ARL")
        color_arl_map = {
            "ARL SURA": "#52B788",       # Verde Claro
            "ARL Colsanitas": "#F4A261", # Naranja
            "ARL Bolívar": "#ADB5BD",    # Gris claro
        }
        fig_arl_aro = px.pie(
