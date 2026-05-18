
import streamlit as st
import pandas as pd
import folium

from io import BytesIO
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import landscape, A4


# =========================
# CONFIGURAÇÃO DA PÁGINA
# =========================

st.set_page_config(
    page_title="Mapa de Postos",
    layout="wide"
)


# =========================
# LEITURA DOS DADOS
# =========================

@st.cache_data
def carregar_dados():

    df = pd.read_excel("mapa_global_atualizado.xlsx")

    # =========================
    # PADRONIZAR COORDENADAS
    # =========================

    df["Latitude"] = (
        df["Latitude"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )

    df["Longitude"] = (
        df["Longitude"]
        .astype(str)
        .str.replace(",", ".", regex=False)
    )

    # Converter para float
    df["Latitude"] = pd.to_numeric(
        df["Latitude"],
        errors="coerce"
    )

    df["Longitude"] = pd.to_numeric(
        df["Longitude"],
        errors="coerce"
    )

    return df[
        [
            "Cidade",
            "Posto",
            "Endereço",
            "Localização google maps",
            "Forma de coleta",
            "TD",
            "Territórios de Desenvolvimento",
            "Central de Emissão",
            "Latitude",
            "Longitude"
        ]
    ]


df = carregar_dados()


# =========================
# TÍTULOS
# =========================

st.title("Instituto de Cidadania Digital - Félix Pacheco")
st.subheader("Unidades de Serviços Digitais")


# =========================
# FILTROS
# =========================

col1, col2, col3 = st.columns(3)

with col1:

    territorio = st.selectbox(
        "Território de Desenvolvimento",
        ["Todos"] + sorted(
            df["Territórios de Desenvolvimento"]
            .dropna()
            .astype(str)
            .unique()
        )
    )

with col2:

    tipo_posto = st.selectbox(
        "Tipo de Posto",
        ["Todos"] + sorted(
            df["Forma de coleta"]
            .dropna()
            .astype(str)
            .unique()
        )
    )

with col3:

    central = st.selectbox(
        "Central de Emissão",
        ["Todos"] + sorted(
            df["Central de Emissão"]
            .dropna()
            .astype(str)
            .unique()
        )
    )


# =========================
# APLICAR FILTROS
# =========================

if territorio != "Todos":

    df = df.query(
        "`Territórios de Desenvolvimento` == @territorio"
    )

if tipo_posto != "Todos":

    df = df.query(
        "`Forma de coleta` == @tipo_posto"
    )

if central != "Todos":

    df = df.query(
        "`Central de Emissão` == @central"
    )


# =========================
# INDICADORES
# =========================

TOTAL_MUNICIPIOS_ESTADO = 224

municipios_digitais = (
    df[
        df["Forma de coleta"]
        .astype(str)
        .str.contains("digital", case=False, na=False)
    ]["Cidade"]
    .nunique()
)

postos_digitais = len(
    df[
        df["Forma de coleta"]
        .astype(str)
        .str.contains("digital", case=False, na=False)
    ]
)

municipios_filtrados = df["Cidade"].nunique()

meta_atual = df["Cidade"].nunique()

if meta_atual == 0:
    meta_atual = 1

municipios_sem_digital = (
    meta_atual - municipios_digitais
)

percentual_digital = (
    municipios_digitais / meta_atual
) * 100


# =========================
# MÉTRICAS
# =========================

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Postos digitais",
    postos_digitais
)

col2.metric(
    "Municípios digitais",
    municipios_digitais
)

col3.metric(
    "Municípios sem digital",
    municipios_sem_digital
)

col4.metric(
    "Cobertura digital",
    f"{percentual_digital:.1f}%"
)

st.progress(percentual_digital / 100)

st.caption(
    f"{municipios_digitais} de "
    f"{meta_atual} municípios "
    f"com posto digital"
)

st.divider()


# =========================
# MAPA
# =========================

st.subheader("Mapa dos Postos")

mapa = folium.Map(
    location=[-5.20, -42.75],
    zoom_start=7
)

marker_cluster = MarkerCluster().add_to(mapa)

for _, row in df.iterrows():

    lat = row["Latitude"]
    lon = row["Longitude"]

    # Ignorar coordenadas inválidas
    if pd.isna(lat) or pd.isna(lon):
        continue

    forma = str(row["Forma de coleta"]).lower()

    if "digital" in forma:
        cor = "green"

    elif "manual" in forma:
        cor = "blue"

    else:
        cor = "red"

    popup = f"""
    <b>{row['Cidade']}</b><br>
    <b>Posto:</b> {row['Posto']}<br>
    <b>Coleta:</b> {row['Forma de coleta']}<br>
    <b>Central:</b> {row['Central de Emissão']}
    """

    folium.Marker(
        location=[lat, lon],
        popup=popup,
        tooltip=row["Cidade"],
        icon=folium.Icon(color=cor)
    ).add_to(marker_cluster)

st_folium(
    mapa,
    width="100%",
    height=600
)

st.divider()


# =========================
# TABELA
# =========================

df = df.reset_index(drop=True)

df.index = df.index + 1

df_tabela = df[
    [
        "Cidade",
        "Posto",
        "Forma de coleta",
        "Central de Emissão",
        "Territórios de Desenvolvimento"
    ]
]

st.header('GDP over time', divider='gray')

''

st.line_chart(
    filtered_gdp_df,
    x='Year',
    y='GDP',
    color='Country Code',
)

''
''


first_year = gdp_df[gdp_df['Year'] == from_year]
last_year = gdp_df[gdp_df['Year'] == to_year]

st.header(f'GDP in {to_year}', divider='gray')

''

cols = st.columns(4)

for i, country in enumerate(selected_countries):
    col = cols[i % len(cols)]

    with col:
        first_gdp = first_year[first_year['Country Code'] == country]['GDP'].iat[0] / 1000000000
        last_gdp = last_year[last_year['Country Code'] == country]['GDP'].iat[0] / 1000000000

        if math.isnan(first_gdp):
            growth = 'n/a'
            delta_color = 'off'
        else:
            growth = f'{last_gdp / first_gdp:,.2f}x'
            delta_color = 'normal'

        st.metric(
            label=f'{country} GDP',
            value=f'{last_gdp:,.0f}B',
            delta=growth,
            delta_color=delta_color
        )
