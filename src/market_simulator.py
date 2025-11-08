"""Simulador de marcação a mercado para títulos do Tesouro Direto."""

from typing import List, Dict
import pandas as pd
import numpy as np
from src.data_loader import Bond
from src.bond_pricing import calcular_variacao_preco, calcular_novo_preco_unitario
from src.convexity_calc import calcular_metricas_risco


def gerar_range_variacoes(
    minimo: float = -0.04,
    maximo: float = 0.04,
    step: float = 0.005
) -> List[float]:
    """Gera range de variações de taxa.
    
    Args:
        minimo: Variação mínima (decimal, ex: -0.04 para -4%)
        maximo: Variação máxima (decimal, ex: 0.04 para +4%)
        step: Step entre variações (decimal, ex: 0.005 para 0.5%)
        
    Returns:
        Lista de variações em ordem crescente
    """
    # Usa numpy para evitar erros de arredondamento
    variacoes = np.arange(minimo, maximo + step/2, step)
    return variacoes.tolist()


def simular_marcacao_mercado(
    bond: Bond,
    variacoes_taxa: List[float],
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> Dict[float, Dict[str, float]]:
    """Simula marcação a mercado para diferentes variações de taxa.
    
    Args:
        bond: Objeto Bond
        variacoes_taxa: Lista de variações de taxa (decimal)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Dicionário {variacao_taxa: {
            "variacao_preco_pct": float,
            "novo_preco": float,
            "variacao_absoluta": float
        }}
    """
    resultados = {}
    preco_base = bond.preco_unitario
    
    for var_taxa in variacoes_taxa:
        var_preco_pct = calcular_variacao_preco(
            bond, var_taxa, ipca_projetado, selic_projetada
        )
        novo_preco = calcular_novo_preco_unitario(
            bond, var_taxa, ipca_projetado, selic_projetada
        )
        var_absoluta = novo_preco - preco_base
        
        resultados[var_taxa] = {
            "variacao_preco_pct": var_preco_pct,
            "novo_preco": novo_preco,
            "variacao_absoluta": var_absoluta
        }
    
    return resultados


def criar_matriz_sensibilidade(
    bonds: List[Bond],
    variacoes_taxa: List[float] = None,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> pd.DataFrame:
    """Cria matriz de sensibilidade para múltiplos títulos.
    
    Args:
        bonds: Lista de objetos Bond
        variacoes_taxa: Lista de variações (default: -4% a +4%, step 0.5%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        DataFrame com títulos nas linhas e variações nas colunas
        Valores = variação percentual no preço
    """
    if variacoes_taxa is None:
        variacoes_taxa = gerar_range_variacoes()
    
    # Prepara estrutura
    dados = []
    
    for bond in bonds:
        linha = {"Título": bond.nome, "Tipo": bond.tipo}
        
        for var_taxa in variacoes_taxa:
            var_preco = calcular_variacao_preco(
                bond, var_taxa, ipca_projetado, selic_projetada
            )
            # Coluna com nome da variação em percentual
            col_nome = f"{var_taxa*100:+.1f}%"
            linha[col_nome] = var_preco
        
        dados.append(linha)
    
    df = pd.DataFrame(dados)
    return df


def criar_matriz_precos(
    bonds: List[Bond],
    variacoes_taxa: List[float] = None,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> pd.DataFrame:
    """Cria matriz com novos preços após marcação a mercado.
    
    Args:
        bonds: Lista de objetos Bond
        variacoes_taxa: Lista de variações
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        DataFrame com títulos nas linhas e novos preços nas colunas
    """
    if variacoes_taxa is None:
        variacoes_taxa = gerar_range_variacoes()
    
    dados = []
    
    for bond in bonds:
        linha = {
            "Título": bond.nome,
            "Tipo": bond.tipo,
            "P.U. Base": bond.preco_unitario
        }
        
        for var_taxa in variacoes_taxa:
            novo_preco = calcular_novo_preco_unitario(
                bond, var_taxa, ipca_projetado, selic_projetada
            )
            col_nome = f"P.U. {var_taxa*100:+.1f}%"
            linha[col_nome] = novo_preco
        
        dados.append(linha)
    
    df = pd.DataFrame(dados)
    return df


def criar_tabela_metricas(
    bonds: List[Bond],
    variacoes_referencia: List[float] = None,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> pd.DataFrame:
    """Cria tabela com métricas de risco e sensibilidades chave.
    
    Args:
        bonds: Lista de objetos Bond
        variacoes_referencia: Variações para incluir na tabela (default: [-4%, -2%, 0%, +2%, +4%])
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        DataFrame com métricas por título
    """
    if variacoes_referencia is None:
        variacoes_referencia = [-0.04, -0.02, 0.0, 0.02, 0.04]
    
    dados = []
    
    for bond in bonds:
        # Calcula duration e convexidade
        duration_mod, convexidade = calcular_metricas_risco(
            bond, ipca_projetado, selic_projetada
        )
        
        linha = {
            "Título": bond.nome,
            "Tipo": bond.tipo,
            "Duration (anos)": round(bond.duration_anos, 2),
            "Duration Modificada": round(duration_mod, 2),
            "Convexidade": round(convexidade, 4),
            "P.U. Base": bond.preco_unitario
        }
        
        # Adiciona sensibilidades para variações chave
        for var_taxa in variacoes_referencia:
            var_preco = calcular_variacao_preco(
                bond, var_taxa, ipca_projetado, selic_projetada
            )
            col_nome = f"Δ {var_taxa*100:+.0f}%"
            linha[col_nome] = round(var_preco, 2)
        
        dados.append(linha)
    
    df = pd.DataFrame(dados)
    return df


def preparar_dados_grafico(
    bonds: List[Bond],
    variacoes_taxa: List[float] = None,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> pd.DataFrame:
    """Prepara dados para gráfico de curvas de sensibilidade.
    
    Args:
        bonds: Lista de objetos Bond
        variacoes_taxa: Lista de variações
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        DataFrame em formato long para Plotly (colunas: Título, Variação Taxa %, Variação Preço %)
    """
    if variacoes_taxa is None:
        variacoes_taxa = gerar_range_variacoes()
    
    dados = []
    
    for bond in bonds:
        for var_taxa in variacoes_taxa:
            var_preco = calcular_variacao_preco(
                bond, var_taxa, ipca_projetado, selic_projetada
            )
            
            dados.append({
                "Título": bond.nome,
                "Tipo": bond.tipo,
                "Variação Taxa (%)": var_taxa * 100,
                "Variação Preço (%)": var_preco,
                "Duration (anos)": bond.duration_anos
            })
    
    df = pd.DataFrame(dados)
    return df


def analisar_oportunidades(
    bonds: List[Bond],
    cenario_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> pd.DataFrame:
    """Analisa oportunidades dado um cenário de variação de taxa.
    
    Args:
        bonds: Lista de objetos Bond
        cenario_taxa: Cenário de variação esperada (ex: -0.02 para queda de 2%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        DataFrame com análise ordenada por potencial de ganho
    """
    dados = []
    
    for bond in bonds:
        duration_mod, convexidade = calcular_metricas_risco(
            bond, ipca_projetado, selic_projetada
        )
        
        var_preco = calcular_variacao_preco(
            bond, cenario_taxa, ipca_projetado, selic_projetada
        )
        
        novo_preco = calcular_novo_preco_unitario(
            bond, cenario_taxa, ipca_projetado, selic_projetada
        )
        
        dados.append({
            "Título": bond.nome,
            "Tipo": bond.tipo,
            "P.U. Atual": bond.preco_unitario,
            "P.U. Cenário": novo_preco,
            "Variação (%)": var_preco,
            "Ganho/Perda (R$)": novo_preco - bond.preco_unitario,
            "Duration Mod.": duration_mod,
            "Convexidade": convexidade
        })
    
    df = pd.DataFrame(dados)
    
    # Ordena por variação percentual (maior ganho primeiro se taxa cai)
    if cenario_taxa < 0:
        df = df.sort_values("Variação (%)", ascending=False)
    else:
        df = df.sort_values("Variação (%)", ascending=True)
    
    return df.reset_index(drop=True)

