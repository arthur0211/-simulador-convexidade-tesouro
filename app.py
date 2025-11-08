"""Simulador de Convexidade - Tesouro Direto

Aplicação Streamlit para análise de marcação a mercado e estratégias de swap.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from typing import List

from src.data_loader import carregar_titulos, filtrar_por_tipo, obter_tipos_disponiveis
from src.market_simulator import (
    preparar_dados_grafico,
    criar_tabela_metricas,
    gerar_range_variacoes,
    analisar_oportunidades
)
from src.swap_analyzer import (
    simular_swap, 
    gerar_relatorio_swap,
    simular_swap_multiplo,
    gerar_relatorio_swap_multiplo,
    MetaTitulo,
    calcular_quantidade_origem_necessaria_multiplo
)
from src.convexity_calc import calcular_metricas_risco
from utils.formatters import (
    formatar_brl,
    formatar_percentual,
    formatar_variacao_percentual
)

# Configuração da página
st.set_page_config(
    page_title="Simulador de Convexidade - Tesouro Direto",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilo customizado
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: bold;
        color: #2ca02c;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border-left: 5px solid #28a745;
        padding: 1rem;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3cd;
        border-left: 5px solid #ffc107;
        padding: 1rem;
        margin: 1rem 0;
    }
    .danger-box {
        background-color: #f8d7da;
        border-left: 5px solid #dc3545;
        padding: 1rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def carregar_dados():
    """Carrega dados dos títulos (com cache)."""
    return carregar_titulos()


def criar_grafico_sensibilidade(df_grafico: pd.DataFrame, titulos_selecionados: List[str]):
    """Cria gráfico de curvas de sensibilidade.
    
    Args:
        df_grafico: DataFrame com dados preparados
        titulos_selecionados: Lista de títulos para mostrar
    """
    # Filtra apenas títulos selecionados
    df_filtrado = df_grafico[df_grafico["Título"].isin(titulos_selecionados)]
    
    # Cria figura
    fig = go.Figure()
    
    # Adiciona linha para cada título
    for titulo in titulos_selecionados:
        df_titulo = df_filtrado[df_filtrado["Título"] == titulo]
        
        fig.add_trace(go.Scatter(
            x=df_titulo["Variação Taxa (%)"],
            y=df_titulo["Variação Preço (%)"],
            mode="lines+markers",
            name=titulo,
            line=dict(width=2),
            marker=dict(size=6),
            hovertemplate="<b>%{fullData.name}</b><br>" +
                         "Var. Taxa: %{x:.1f}%<br>" +
                         "Var. Preço: %{y:.1f}%<br>" +
                         "<extra></extra>"
        ))
    
    # Layout
    fig.update_layout(
        title="Sensibilidade dos Títulos à Variação na Taxa Real",
        xaxis_title="Variação na Taxa Real (%)",
        yaxis_title="Variação no Preço (%)",
        hovermode="closest",
        template="plotly_white",
        height=600,
        legend=dict(
            orientation="v",
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor="rgba(255, 255, 255, 0.8)"
        )
    )
    
    # Grid
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor="LightGray")
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="LightGray")
    
    # Linha de referência em y=0
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    return fig


def criar_grafico_duration_vs_convexidade(titulos):
    """Cria gráfico scatter Duration vs Convexidade."""
    dados = []
    for bond in titulos:
        duration_mod, convex = calcular_metricas_risco(bond)
        dados.append({
            "Título": bond.nome,
            "Tipo": bond.tipo,
            "Duration Modificada": duration_mod,
            "Convexidade": convex,
            "Duration (anos)": bond.duration_anos
        })
    
    df = pd.DataFrame(dados)
    
    fig = px.scatter(
        df,
        x="Duration Modificada",
        y="Convexidade",
        color="Tipo",
        size="Duration (anos)",
        hover_data=["Título"],
        title="Duration Modificada vs Convexidade",
        template="plotly_white",
        height=500
    )
    
    return fig


# ============================================================================
# INTERFACE PRINCIPAL
# ============================================================================

# Header
st.markdown('<div class="main-header">📈 Simulador de Convexidade - Tesouro Direto</div>', 
            unsafe_allow_html=True)
st.markdown("**Análise de marcação a mercado e estratégias de swap entre títulos**")
st.markdown("---")

# Carrega dados
try:
    titulos = carregar_dados()
    tipos_disponiveis = obter_tipos_disponiveis(titulos)
except Exception as e:
    st.error(f"Erro ao carregar dados: {e}")
    st.stop()

# ============================================================================
# SIDEBAR - Configurações Globais
# ============================================================================

st.sidebar.header("⚙️ Configurações")

# Parâmetros econômicos
st.sidebar.subheader("Projeções Econômicas")
ipca_projetado = st.sidebar.slider(
    "IPCA Projetado (%)",
    min_value=2.0,
    max_value=8.0,
    value=4.5,
    step=0.25,
    help="Projeção anual do IPCA"
) / 100

selic_projetada = st.sidebar.slider(
    "Selic Projetada (%)",
    min_value=8.0,
    max_value=15.0,
    value=11.75,
    step=0.25,
    help="Projeção anual da Selic"
) / 100

st.sidebar.markdown("---")

# Modo de cálculo (avançado)
st.sidebar.subheader("⚙️ Modo de Cálculo")
modo_calculo = st.sidebar.radio(
    "Método de Cálculo",
    options=["Analítico (Preciso)", "Aproximado (Educacional)"],
    index=0,
    help=(
        "**Analítico**: Usa fórmulas teóricas corretas (Macaulay Duration, "
        "Convexidade analítica). Recomendado para uso profissional.\n\n"
        "**Aproximado**: Usa aproximações simplificadas (Duration ≈ T × fator). "
        "Apenas para fins educacionais e comparação."
    )
)
usar_analitico = (modo_calculo == "Analítico (Preciso)")

if not usar_analitico:
    st.sidebar.warning("⚠️ Modo aproximado ativo. Resultados podem ter erros de até 30%.")

st.sidebar.markdown("---")

# ============================================================================
# SEÇÃO 1: ANÁLISE DE CONVEXIDADE COMPARATIVA
# ============================================================================

st.markdown('<div class="section-header">📊 1. Análise de Convexidade Comparativa</div>', 
            unsafe_allow_html=True)

# Filtros
col1, col2 = st.columns([1, 2])

with col1:
    tipos_filtro = st.multiselect(
        "Tipos de Título",
        options=tipos_disponiveis,
        default=["IPCA+", "Renda+"],
        help="Filtre por tipo de título"
    )

# Filtra títulos por tipo
titulos_filtrados = []
for tipo in tipos_filtro:
    titulos_filtrados.extend(filtrar_por_tipo(titulos, tipo))

if not titulos_filtrados:
    st.warning("Selecione pelo menos um tipo de título")
    st.stop()

with col2:
    titulos_para_comparar = st.multiselect(
        "Selecione Títulos para Comparar",
        options=[t.nome for t in titulos_filtrados],
        default=[t.nome for t in titulos_filtrados[:5]],
        help="Escolha até 10 títulos"
    )

if len(titulos_para_comparar) > 10:
    st.warning("⚠️ Selecione no máximo 10 títulos para melhor visualização")
    titulos_para_comparar = titulos_para_comparar[:10]

# Filtra bonds selecionados
bonds_selecionados = [t for t in titulos_filtrados if t.nome in titulos_para_comparar]

if bonds_selecionados:
    # Prepara dados para gráfico
    variacoes = gerar_range_variacoes()
    df_grafico = preparar_dados_grafico(
        bonds_selecionados,
        variacoes,
        ipca_projetado,
        selic_projetada
    )
    
    # Gráfico principal
    fig_sensibilidade = criar_grafico_sensibilidade(df_grafico, titulos_para_comparar)
    st.plotly_chart(fig_sensibilidade, use_container_width=True)
    
    # Tabela de métricas
    st.subheader("📋 Tabela de Sensibilidade")
    df_metricas = criar_tabela_metricas(
        bonds_selecionados,
        [-0.04, -0.02, 0.0, 0.02, 0.04],
        ipca_projetado,
        selic_projetada
    )
    
    # Formata tabela
    st.dataframe(
        df_metricas.style.format({
            "P.U. Base": lambda x: formatar_brl(x),
            "Duration (anos)": "{:.2f}",
            "Duration Modificada": "{:.2f}",
            "Convexidade": "{:.4f}",
            "Δ -4%": lambda x: f"{x:+.2f}%",
            "Δ -2%": lambda x: f"{x:+.2f}%",
            "Δ +0%": lambda x: f"{x:+.2f}%",
            "Δ +2%": lambda x: f"{x:+.2f}%",
            "Δ +4%": lambda x: f"{x:+.2f}%",
        }),
        use_container_width=True,
        height=400
    )
    
    # Gráfico Duration vs Convexidade
    with st.expander("📈 Ver Análise Duration vs Convexidade"):
        fig_duration_conv = criar_grafico_duration_vs_convexidade(bonds_selecionados)
        st.plotly_chart(fig_duration_conv, use_container_width=True)

st.markdown("---")

# ============================================================================
# SEÇÃO 2: SIMULADOR DE ESTRATÉGIA DE SWAP
# ============================================================================

st.markdown('<div class="section-header">🔄 2. Simulador de Estratégia de Swap</div>', 
            unsafe_allow_html=True)

st.markdown("""
Simule estratégias de troca entre títulos. Por exemplo: vender títulos de vencimento 
mais longo após marcação a mercado favorável e comprar títulos de vencimento desejado.
""")

col1, col2 = st.columns(2)

with col1:
    st.subheader("📤 Posição Atual (Venda)")
    
    titulo_origem_nome = st.selectbox(
        "Título que Você Possui",
        options=[t.nome for t in titulos],
        help="Título que será vendido após marcação a mercado"
    )
    
    qtd_origem = st.number_input(
        "Quantidade de Títulos",
        min_value=1,
        value=10,
        step=1,
        help="Quantos títulos você possui"
    )

with col2:
    st.subheader("📥 Meta (Compra)")
    
    titulo_destino_nome = st.selectbox(
        "Título Desejado",
        options=[t.nome for t in titulos],
        help="Título que você quer comprar"
    )
    
    qtd_destino_meta = st.number_input(
        "Quantidade Desejada",
        min_value=1,
        value=15,
        step=1,
        help="Quantos títulos você quer ter"
    )

# Cenário
st.subheader("📊 Cenário de Mercado")
variacao_taxa_swap = st.slider(
    "Variação Esperada na Taxa Real (%)",
    min_value=-4.0,
    max_value=4.0,
    value=-2.0,
    step=0.5,
    help="Cenário de variação nas taxas de mercado"
) / 100

# Executa simulação
bond_origem = next(t for t in titulos if t.nome == titulo_origem_nome)
bond_destino = next(t for t in titulos if t.nome == titulo_destino_nome)

resultado_swap = simular_swap(
    bond_origem,
    bond_destino,
    qtd_origem,
    qtd_destino_meta,
    variacao_taxa_swap,
    ipca_projetado,
    selic_projetada
)

relatorio = gerar_relatorio_swap(resultado_swap)

# Exibe resultados
st.subheader("📊 Resultados da Simulação")

# Métricas principais
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Valor da Venda",
        formatar_brl(relatorio["posicao_origem"]["valor_venda"]),
        delta=None
    )

with col2:
    st.metric(
        "Lucro na Marcação",
        formatar_brl(relatorio["resultado"]["lucro_marcacao"]),
        delta=f'{relatorio["resultado"]["taxa_retorno_pct"]:.2f}%'
    )

with col3:
    st.metric(
        "Títulos Comprados",
        f'{relatorio["titulo_destino"]["quantidade_comprada"]:.2f}',
        delta=None
    )

with col4:
    faltam = resultado_swap.faltam_para_meta
    if faltam <= 0:
        delta_text = "Meta atingida! ✓"
        delta_color = "normal"
    else:
        delta_text = f"Faltam {faltam:.2f}"
        delta_color = "inverse"
    
    st.metric(
        "Status da Meta",
        f'{qtd_destino_meta} títulos',
        delta=delta_text
    )

# Detalhes
col1, col2 = st.columns(2)

with col1:
    st.markdown("**🔹 Título Origem (Venda)**")
    st.write(f"**{bond_origem.nome}**")
    st.write(f"P.U. Inicial: {formatar_brl(resultado_swap.pu_origem_inicial)}")
    st.write(f"P.U. após Marcação: {formatar_brl(resultado_swap.pu_origem_pos)}")
    var_origem = relatorio["posicao_origem"]["variacao_pct"]
    st.write(f"Variação: {formatar_variacao_percentual(var_origem)}")

with col2:
    st.markdown("**🔹 Título Destino (Compra)**")
    st.write(f"**{bond_destino.nome}**")
    st.write(f"P.U. Inicial: {formatar_brl(resultado_swap.pu_destino_inicial)}")
    st.write(f"P.U. após Marcação: {formatar_brl(resultado_swap.pu_destino_pos)}")
    var_destino = relatorio["titulo_destino"]["variacao_pct"]
    st.write(f"Variação: {formatar_variacao_percentual(var_destino)}")

# Recomendação
recomendacao = relatorio["analise"]["recomendacao"]
if "EXECUTAR" in recomendacao:
    st.markdown(f'<div class="success-box"><strong>✅ {recomendacao}</strong></div>', 
                unsafe_allow_html=True)
elif "CONSIDERAR" in recomendacao:
    st.markdown(f'<div class="warning-box"><strong>⚠️ {recomendacao}</strong></div>', 
                unsafe_allow_html=True)
else:
    st.markdown(f'<div class="danger-box"><strong>❌ {recomendacao}</strong></div>', 
                unsafe_allow_html=True)

st.markdown(f"**Detalhes:** {relatorio['resultado']['detalhes_meta']}")

if resultado_swap.valor_sobra > 0:
    st.info(f"💰 Valor restante após compra: {formatar_brl(resultado_swap.valor_sobra)}")

st.markdown("---")

# ============================================================================
# SEÇÃO 2.2: SWAP PARA CARTEIRA (MÚLTIPLOS TÍTULOS)
# ============================================================================

st.markdown('<div class="section-header">🎯 2.2. Swap para Carteira (Múltiplos Títulos)</div>', 
            unsafe_allow_html=True)

st.markdown("""
Simule a **venda de um título para comprar múltiplos títulos** (montagem de carteira).  
**Exemplo:** Vender Renda+ 2065 e comprar IPCA+ 2030, 2035 e 2045 no fechamento da curva.
""")

# Título origem
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📤 Posição para Vender")
    
    titulo_origem_mult = st.selectbox(
        "Título que Você Possui",
        options=[t.nome for t in titulos],
        key="swap_mult_origem",
        help="Título que será vendido (geralmente vencimento mais longo)"
    )
    
    qtd_origem_mult = st.number_input(
        "Quantidade de Títulos",
        min_value=1,
        value=50,
        step=1,
        key="swap_mult_qtd_origem",
        help="Quantos títulos você quer vender"
    )

with col2:
    st.subheader("📊 Cenário de Mercado")
    
    variacao_taxa_mult = st.slider(
        "Variação Esperada na Taxa Real (%)",
        min_value=-4.0,
        max_value=4.0,
        value=-2.0,
        step=0.5,
        key="swap_mult_variacao",
        help="Cenário de fechamento da curva (geralmente negativo)"
    ) / 100
    
    st.info(f"""
    **💡 Dica:** No fechamento da curva (taxas caem), títulos longos se valorizam mais.  
    Isso permite vender o título longo com lucro e montar uma carteira diversificada.
    """)

# Definição das metas (carteira desejada)
st.subheader("📥 Carteira Desejada (Metas)")

st.markdown("**Adicione os títulos que deseja comprar:**")

# Número de títulos na carteira
num_metas = st.number_input(
    "Quantos títulos diferentes deseja comprar?",
    min_value=1,
    max_value=10,
    value=3,
    step=1,
    key="num_metas",
    help="Exemplo: 3 títulos (2030, 2035, 2045)"
)

# Cria inputs para cada meta
metas_input = []
for i in range(num_metas):
    col1, col2 = st.columns([2, 1])
    
    with col1:
        titulo_meta = st.selectbox(
            f"Título {i+1}",
            options=[t.nome for t in titulos],
            index=min(i, len(titulos)-1),
            key=f"meta_titulo_{i}",
            help=f"Selecione o {i+1}º título para comprar"
        )
    
    with col2:
        qtd_meta = st.number_input(
            f"Quantidade",
            min_value=1,
            value=10,
            step=1,
            key=f"meta_qtd_{i}",
            help=f"Quantos títulos do {i+1}º você quer"
        )
    
    metas_input.append((titulo_meta, qtd_meta))

# Botão para simular
if st.button("🔄 Simular Swap para Carteira", type="primary", key="btn_swap_mult"):
    # Busca bond origem
    bond_origem_mult = next(t for t in titulos if t.nome == titulo_origem_mult)
    
    # Cria lista de metas
    metas_destino = []
    titulos_unicos = set()
    
    for titulo_nome, qtd in metas_input:
        if titulo_nome not in titulos_unicos:  # Evita duplicatas
            bond_dest = next(t for t in titulos if t.nome == titulo_nome)
            metas_destino.append(MetaTitulo(bond=bond_dest, quantidade_meta=qtd))
            titulos_unicos.add(titulo_nome)
    
    # Simula swap múltiplo
    resultado_mult = simular_swap_multiplo(
        bond_origem_mult,
        qtd_origem_mult,
        metas_destino,
        variacao_taxa_mult,
        ipca_projetado,
        selic_projetada
    )
    
    relatorio_mult = gerar_relatorio_swap_multiplo(resultado_mult)
    
    # ========================================================================
    # EXIBE RESULTADOS
    # ========================================================================
    
    st.markdown("---")
    st.markdown("### 📊 Resultados da Simulação - Swap para Carteira")
    
    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Valor da Venda",
            formatar_brl(resultado_mult.valor_venda_total),
            delta=None
        )
    
    with col2:
        st.metric(
            "Lucro na Marcação",
            formatar_brl(resultado_mult.lucro_marcacao_origem),
            delta=f"{resultado_mult.taxa_retorno_origem:.2f}%"
        )
    
    with col3:
        metas_ok = len([m for m in resultado_mult.metas if m["meta_atingida"]])
        total_metas = len(resultado_mult.metas)
        st.metric(
            "Metas Atingidas",
            f"{metas_ok}/{total_metas}",
            delta="Todas ✓" if resultado_mult.todas_metas_atingidas else f"Faltam {total_metas - metas_ok}"
        )
    
    with col4:
        st.metric(
            "Valor Sobrando",
            formatar_brl(resultado_mult.valor_sobrando),
            delta=None
        )
    
    # Detalhes da venda
    st.markdown("---")
    st.markdown("#### 📤 Venda do Título Origem")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Título:** {resultado_mult.titulo_origem}")
        st.write(f"**Quantidade vendida:** {resultado_mult.quantidade_origem} títulos")
        st.write(f"**P.U. Inicial:** {formatar_brl(resultado_mult.pu_origem_inicial)}")
        st.write(f"**P.U. após Marcação:** {formatar_brl(resultado_mult.pu_origem_pos)}")
    
    with col2:
        var_pct = relatorio_mult["venda"]["variacao_pct"]
        st.write(f"**Variação no P.U.:** {formatar_variacao_percentual(var_pct)}")
        st.write(f"**Valor Investido:** {formatar_brl(resultado_mult.valor_investido_inicial)}")
        st.write(f"**Valor Obtido:** {formatar_brl(resultado_mult.valor_venda_total)}")
        st.write(f"**Lucro/Prejuízo:** {formatar_brl(resultado_mult.lucro_marcacao_origem)}")
    
    # Tabela de compras (carteira)
    st.markdown("---")
    st.markdown("#### 📥 Compras da Carteira Desejada")
    
    import pandas as pd
    df_metas = pd.DataFrame(resultado_mult.metas)
    
    # Formata DataFrame
    df_display = df_metas[[
        "titulo", "tipo", "quantidade_meta", "quantidade_comprada", 
        "meta_atingida", "pu_pos_marcacao", "custo_total"
    ]].copy()
    
    df_display.columns = [
        "Título", "Tipo", "Meta", "Comprado", 
        "Status", "P.U. Pós-Marcação", "Custo Total"
    ]
    
    # Formata status
    df_display["Status"] = df_display["Status"].apply(lambda x: "✅ Atingida" if x else "❌ Não atingida")
    
    st.dataframe(
        df_display.style.format({
            "Meta": "{:.0f}",
            "Comprado": "{:.2f}",
            "P.U. Pós-Marcação": lambda x: formatar_brl(x),
            "Custo Total": lambda x: formatar_brl(x),
        }),
        use_container_width=True,
        height=min(400, 50 + len(df_metas) * 35)
    )
    
    # Resumo final
    st.markdown("---")
    st.markdown("#### 📊 Resumo Consolidado")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total de Metas", resultado_mult.metas.__len__())
        st.metric("Metas Atingidas", sum(1 for m in resultado_mult.metas if m["meta_atingida"]))
    
    with col2:
        st.metric("Valor Total Gasto", formatar_brl(resultado_mult.valor_total_gasto))
        st.metric("Valor Sobrando", formatar_brl(resultado_mult.valor_sobrando))
    
    with col3:
        percentual_usado = (resultado_mult.valor_total_gasto / resultado_mult.valor_venda_total * 100) if resultado_mult.valor_venda_total > 0 else 0
        st.metric("% Recursos Usados", f"{percentual_usado:.1f}%")
        st.metric("Taxa Retorno", f"{resultado_mult.taxa_retorno_origem:+.2f}%")
    
    # Recomendação
    st.markdown("---")
    status = relatorio_mult["resultado"]["status"]
    recomendacao_mult = relatorio_mult["resultado"]["recomendacao"]
    
    if status == "EXCELENTE":
        st.markdown(f'<div class="success-box"><strong>✅ {recomendacao_mult}</strong></div>', 
                    unsafe_allow_html=True)
    elif status == "BOM":
        st.markdown(f'<div class="success-box"><strong>✓ {recomendacao_mult}</strong></div>', 
                    unsafe_allow_html=True)
    elif status == "PARCIAL":
        st.markdown(f'<div class="warning-box"><strong>⚠️ {recomendacao_mult}</strong></div>', 
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="danger-box"><strong>❌ {recomendacao_mult}</strong></div>', 
                    unsafe_allow_html=True)
    
    # Dicas adicionais
    if not resultado_mult.todas_metas_atingidas:
        qtd_necessaria = calcular_quantidade_origem_necessaria_multiplo(
            bond_origem_mult, metas_destino, variacao_taxa_mult, ipca_projetado, selic_projetada
        )
        st.info(f"""
        💡 **Para atingir todas as metas**, você precisaria vender **{qtd_necessaria:.2f} títulos** 
        do {bond_origem_mult.nome} neste cenário (atualmente vendendo {qtd_origem_mult}).
        """)
    
    if resultado_mult.valor_sobrando > 0 and resultado_mult.todas_metas_atingidas:
        st.success(f"""
        🎉 **Excelente!** Todas as metas foram atingidas e ainda sobrou {formatar_brl(resultado_mult.valor_sobrando)}!
        """)

st.markdown("---")

# ============================================================================
# SEÇÃO 3: INSIGHTS AUTOMÁTICOS
# ============================================================================

st.markdown('<div class="section-header">💡 3. Insights e Oportunidades</div>', 
            unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    st.subheader("🏆 Maiores Convexidades")
    
    # Calcula convexidades
    dados_convex = []
    for bond in titulos:
        duration_mod, convex = calcular_metricas_risco(bond, ipca_projetado, selic_projetada)
        dados_convex.append({
            "Título": bond.nome,
            "Tipo": bond.tipo,
            "Convexidade": convex,
            "Duration Mod.": duration_mod
        })
    
    df_convex = pd.DataFrame(dados_convex).sort_values("Convexidade", ascending=False).head(10)
    
    st.dataframe(
        df_convex.style.format({
            "Convexidade": "{:.4f}",
            "Duration Mod.": "{:.2f}"
        }),
        use_container_width=True,
        height=400
    )

with col2:
    st.subheader("📈 Melhores Oportunidades")
    
    cenario_analise = st.select_slider(
        "Cenário de Taxa",
        options=[-4, -3, -2, -1, 0, 1, 2, 3, 4],
        value=-2,
        format_func=lambda x: f"{x:+d}%"
    ) / 100
    
    df_oportunidades = analisar_oportunidades(
        titulos,
        cenario_analise,
        ipca_projetado,
        selic_projetada
    ).head(10)
    
    st.dataframe(
        df_oportunidades[["Título", "Tipo", "Variação (%)", "Ganho/Perda (R$)"]].style.format({
            "Variação (%)": lambda x: f"{x:+.2f}%",
            "Ganho/Perda (R$)": lambda x: formatar_brl(x)
        }),
        use_container_width=True,
        height=400
    )

# Insights adicionais
st.subheader("🔍 Análise Detalhada")

# Título com maior convexidade
titulo_max_convex = max(titulos, key=lambda t: calcular_metricas_risco(t, ipca_projetado, selic_projetada)[1])
duration_max, convex_max = calcular_metricas_risco(titulo_max_convex, ipca_projetado, selic_projetada)

st.info(f"""
**🏆 Maior Convexidade:** {titulo_max_convex.nome}
- Convexidade: {convex_max:.4f}
- Duration Modificada: {duration_max:.2f} anos
- Tipo: {titulo_max_convex.tipo}
- **Implicação:** Este título apresenta maior assimetria de retornos. Em cenários de queda de juros, 
o ganho potencial é maior que a perda em cenários de alta (para mesma magnitude de variação).
""")

# Alerta sobre Tesouro Selic
selic_bonds = filtrar_por_tipo(titulos, "Selic")
if selic_bonds:
    st.warning(f"""
**⚠️ Sobre Tesouro Selic:**
Os {len(selic_bonds)} títulos Tesouro Selic têm duration muito baixa e convexidade próxima de zero.
São ideais para proteção contra volatilidade, mas não se beneficiam significativamente de 
marcação a mercado em cenários de queda de juros.
    """)

st.markdown("---")

# ============================================================================
# SEÇÃO 4: METODOLOGIA E COMPARAÇÃO
# ============================================================================

with st.expander("📚 Metodologia e Fundamentação Teórica"):
    st.markdown("""
    ### 🎓 Fundamentação Teórica
    
    Este simulador implementa as fórmulas clássicas da teoria de precificação de títulos de renda fixa,
    baseadas nos trabalhos fundamentais de:
    
    - **Macaulay (1938)**: Duration como medida de prazo médio ponderado
    - **Hicks (1939)**: Modified Duration e sensibilidade a taxas
    - **Fabozzi (2012)**: "Bond Markets, Analysis, and Strategies"
    - **Hull (2018)**: "Options, Futures, and Other Derivatives"
    
    ### 📐 Fórmulas Implementadas
    
    #### 1. Precificação por Fluxo de Caixa Descontado
    
    ```
    P = Σ[CF_t / (1 + y)^t]
    ```
    
    Onde:
    - `P` = Preço do título
    - `CF_t` = Fluxo de caixa no período t
    - `y` = Yield to Maturity (YTM)
    - `t` = Tempo em anos
    
    #### 2. Macaulay Duration
    
    ```
    D_mac = Σ[t × PV(CF_t)] / Preço
    ```
    
    Representa o **prazo médio ponderado** dos fluxos de caixa.
    
    #### 3. Modified Duration
    
    ```
    D_mod = D_mac / (1 + y/m)
    ```
    
    Onde `m` = frequência de pagamentos por ano (1 para bullet, 2 para semestral).
    
    Representa a **sensibilidade do preço** a variações na taxa:
    ```
    ΔP/P ≈ -D_mod × Δy
    ```
    
    #### 4. Convexidade
    
    ```
    Convexity = Σ[t² × PV(CF_t)] / [Preço × (1 + y)²]
    ```
    
    Captura a **curvatura** da relação preço-taxa. Convexidade positiva significa:
    - Ganhos com queda de taxa > Perdas com alta de taxa (mesma magnitude)
    
    #### 5. Variação de Preço (Taylor de 2ª ordem)
    
    ```
    ΔP/P ≈ -D_mod × Δy + 0.5 × Convexity × (Δy)²
    ```
    
    ### 🔬 Modos de Cálculo
    
    O simulador oferece dois modos:
    
    **1. Modo Analítico (Recomendado)**
    - Usa as fórmulas teóricas exatas
    - Calcula YTM numericamente (método de Brent)
    - Precisão: ±0.5% para variações de até ±4%
    - **Recomendado para uso profissional**
    
    **2. Modo Aproximado (Educacional)**
    - Duration ≈ Tempo até vencimento × fator_ajuste
    - Convexidade ≈ Duration² × 0.5
    - Erro típico: 10-30% para títulos longos
    - **Apenas para fins educacionais**
    
    ### ✅ Validação
    
    Os cálculos foram validados contra:
    - Casos teóricos conhecidos (bullet zero-coupon)
    - Propriedades matemáticas (convexidade sempre positiva)
    - Relações esperadas (duration cresce com prazo)
    
    ### 📖 Referências
    
    1. Macaulay, F. R. (1938). *Some Theoretical Problems Suggested by the Movements of Interest Rates*
    2. Fabozzi, F. J. (2012). *Bond Markets, Analysis, and Strategies*, 8th ed.
    3. Hull, J. C. (2018). *Options, Futures, and Other Derivatives*, 10th ed.
    4. Bodie, Z., Kane, A., & Marcus, A. J. (2014). *Investments*, 10th ed.
    """)
    
    # Comparação de métodos
    if st.checkbox("🔬 Ver Comparação: Analítico vs. Aproximado"):
        from src.bond_analytics import calcular_metricas_risco_analiticas
        
        # Seleciona um título para comparar
        titulo_comparacao = st.selectbox(
            "Selecione um título para comparar",
            options=[t.nome for t in titulos],
            key="comparacao_titulo"
        )
        
        bond_comp = next(t for t in titulos if t.nome == titulo_comparacao)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Método Aproximado")
            dur_aprox, conv_aprox = calcular_metricas_risco(
                bond_comp, ipca_projetado, selic_projetada, usar_analitico=False
            )
            st.metric("Duration Modificada", f"{dur_aprox:.2f} anos")
            st.metric("Convexidade", f"{conv_aprox:.4f}")
        
        with col2:
            st.subheader("🎯 Método Analítico")
            ytm, dur_anal, conv_anal = calcular_metricas_risco_analiticas(
                bond_comp, ipca_projetado, selic_projetada
            )
            st.metric("Duration Modificada", f"{dur_anal:.2f} anos")
            st.metric("Convexidade", f"{conv_anal:.4f}")
            st.info(f"YTM Implícito: {ytm * 100:.2f}% a.a.")
        
        # Mostra diferenças
        erro_dur = ((dur_anal - dur_aprox) / dur_anal * 100) if dur_anal != 0 else 0
        erro_conv = ((conv_anal - conv_aprox) / conv_anal * 100) if conv_anal != 0 else 0
        
        st.markdown("---")
        st.markdown("### 📈 Diferenças")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                "Erro na Duration",
                f"{abs(erro_dur):.1f}%",
                delta=f"{erro_dur:+.1f}%"
            )
        with col2:
            st.metric(
                "Erro na Convexidade",
                f"{abs(erro_conv):.1f}%",
                delta=f"{erro_conv:+.1f}%"
            )
        
        if abs(erro_dur) < 5 and abs(erro_conv) < 10:
            st.success("✅ Erros aceitáveis - Aproximação é razoável para este título")
        elif abs(erro_dur) < 15 and abs(erro_conv) < 25:
            st.warning("⚠️ Erros moderados - Considere usar método analítico")
        else:
            st.error("❌ Erros significativos - Use método analítico!")

# Footer
st.markdown("---")
st.markdown(f"""
<div style='text-align: center; color: gray; font-size: 0.9rem;'>
    <p>📊 Simulador de Convexidade - Tesouro Direto</p>
    <p>Modo atual: <strong>{modo_calculo}</strong></p>
    <p>Dados baseados em precificação por fluxo de caixa descontado</p>
    <p><strong>Aviso:</strong> Este simulador é apenas para fins educacionais. 
    Consulte um profissional certificado antes de tomar decisões de investimento.</p>
</div>
""", unsafe_allow_html=True)

