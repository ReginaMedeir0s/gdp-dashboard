import streamlit as st
import pandas as pd
import folium

from io import BytesIO
from xml.sax.saxutils import escape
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
from unidecode import unidecode
from rapidfuzz import process, fuzz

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

@st.cache_data(ttl=300)

def carregar_dados():

    sheet_id = "1eyMwdrL2WUV08I36Zw8LkAxDmmtiihU5Z1_Dc23xzPg"

    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"

    df = pd.read_csv(url)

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

    # Preservar o ano como texto, inclusive quando houver células vazias.
    df["Ano"] = df["Ano"].astype("string").fillna("").str.replace(r"^(\d{4})\.0+$", r"\1", regex=True)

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
            "Longitude",
            "Ano"
        ]
    ]


df = carregar_dados()

#=============
# Função para normalizar nomes
#=============

def normalizar(texto):
    if pd.isna(texto):
        return ""

    return (
        unidecode(str(texto))
        .lower()
        .strip()
    )

# Cria coluna normalizada
df["municipio_normalizado"] = df["Cidade"].apply(normalizar)

# =========================
# TÍTULOS
# =========================

st.title("Instituto de Cidadania Digital - Félix Pacheco")
st.subheader("Unidades de Serviços Digitais")


# =========================
# FILTROS
# =========================

col1, col2, col3, col4 = st.columns(4)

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

with col4:

    categoria_posto = st.selectbox(
        "Convênio",
        ["Todos"] + sorted(
            df["Posto"]
            .dropna()
            .astype(str)
            .unique()
        )
    )

#===============
# BUSCAR MUNICIPIO:
#===============

municipio_digitado = st.text_input("Pesquisar município")
if municipio_digitado:

    municipio_busca = normalizar(municipio_digitado)

    municipios_lista = df["municipio_normalizado"].unique()

    resultado = process.extractOne(
        municipio_busca,
        municipios_lista,
        scorer=fuzz.ratio
    )

    if resultado and resultado[1] >= 80:

        municipio_encontrado = resultado[0]

        df = df[
            df["municipio_normalizado"] == municipio_encontrado
        ]

    else:
        st.warning("Município não encontrado.")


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

if categoria_posto != "Todos":

    df = df.query(
        "`Posto` == @categoria_posto"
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
        "Territórios de Desenvolvimento",
        "Localização google maps"
    ]
]

st.subheader("Tabela de Postos")

st.dataframe(
    df_tabela,
    use_container_width=True,
    column_config={
        "Localização google maps": st.column_config.LinkColumn(
            "Localização",
            display_text="📍 Abrir no Google Maps"
        )
    }
)


# =========================
# DOWNLOAD PDF
# =========================

st.divider()

st.subheader("Relatório PDF")

campos_pdf = {
    "Nº": (None, 40),
    "Município": ("Cidade", 150),
    "Central de Emissão": ("Central de Emissão", 150),
    "Tipo de Coleta": ("Forma de coleta", 120),
    "Categoria": ("Posto", 120),
    "Ano": ("Ano", 60),
    "Território de Desenvolvimento": ("Territórios de Desenvolvimento", 160),
    "Localização google maps": ("Localização google maps", 180)
}

colunas_pdf = st.multiselect(
    "Escolha as colunas do relatório",
    options=list(campos_pdf),
    default=["Nº", "Município", "Central de Emissão", "Tipo de Coleta", "Categoria", "Ano"]
)

if not colunas_pdf:
    st.info("Selecione pelo menos uma coluna para gerar o relatório.")

if st.button("Gerar relatório PDF", disabled=not colunas_pdf):

    pdf_buffer = BytesIO()

    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=landscape(A4),
        rightMargin=20,
        leftMargin=20,
        topMargin=20,
        bottomMargin=20
    )

    styles = getSampleStyleSheet()

    elementos = []

    titulo = Paragraph(
        "Relatório de Postos de Identificação",
        styles["Title"]
    )

    elementos.append(titulo)

    elementos.append(Spacer(1, 12))

    filtros_texto = f"""
    Território: {territorio}<br/>
    Tipo de posto: {tipo_posto}<br/>
    Central de emissão: {central}<br/>
    Categoria do posto: {categoria_posto}<br/>
    Quantidade total de postos: {len(df)}<br/>
    Municípios com posto digital: {municipios_digitais} de {TOTAL_MUNICIPIOS_ESTADO}<br/>
    Cobertura digital estadual: {percentual_digital:.1f}%
    """

    filtros = Paragraph(
        filtros_texto,
        styles["BodyText"]
    )

    elementos.append(filtros)

    elementos.append(Spacer(1, 12))

    estilo_celula = styles["BodyText"].clone("CelulaPDF")
    estilo_celula.fontSize = 9
    estilo_celula.leading = 11
    estilo_celula.wordWrap = "CJK"

    estilo_cabecalho = estilo_celula.clone("CabecalhoPDF")
    estilo_cabecalho.fontName = "Helvetica-Bold"
    estilo_cabecalho.textColor = colors.whitesmoke

    dados_tabela = [[Paragraph(escape(c), estilo_cabecalho) for c in colunas_pdf]]

    for indice, row in df.iterrows():
        linha = []
        for coluna in colunas_pdf:
            campo = campos_pdf[coluna][0]
            valor = indice if campo is None else row[campo]
            texto = "" if pd.isna(valor) else str(valor)
            linha.append(Paragraph(escape(texto), estilo_celula))
        dados_tabela.append(linha)

    pesos = [campos_pdf[c][1] for c in colunas_pdf]
    largura = doc.width - 12
    tabela = Table(
        dados_tabela,
        colWidths=[largura * p / sum(pesos) for p in pesos],
        repeatRows=1
    )

    tabela.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),

        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),

        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),

        ("FONTSIZE", (0, 0), (-1, -1), 9),

        ("GRID", (0, 0), (-1, -1), 1, colors.black),

        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),

    ]))

    elementos.append(tabela)

    doc.build(elementos)

    st.download_button(
        label="Baixar PDF",
        data=pdf_buffer.getvalue(),
        file_name="relatorio_postos.pdf",
        mime="application/pdf"
    )

# =========================
# CRÉDITOS
# =========================

st.markdown(
    """
    <div style='text-align: left; color: gray; font-size: 14px;'>
        Desenvolvido pela Diretoria Administrativa<br>
        Gerência de Logística, Abastecimento e Serviços<br>
        Instituto de Cidadania Digital Félix Pacheco/SSP-PI
    </div>
    """,
    unsafe_allow_html=True
)
