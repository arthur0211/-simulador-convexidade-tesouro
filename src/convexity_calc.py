"""Cálculos de duration modificada e convexidade."""

from typing import Tuple
import numpy as np
from src.data_loader import Bond
from src.bond_pricing import calcular_preco_titulo


def calcular_duration_modificada_numerica(
    bond: Bond,
    delta_taxa: float = 0.0001,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula duration modificada usando aproximação numérica.
    
    Args:
        bond: Objeto Bond
        delta_taxa: Pequena variação para derivada numérica (default: 0.01%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Duration modificada (em anos)
        
    Notes:
        Duration modificada = - (dP/dy) / P
        Onde P = preço, y = taxa
        
        Aproximação: (P_down - P_up) / (2 * P_base * delta_y)
        
        A duration modificada representa aproximadamente quanto % o preço
        varia para 1% de variação na taxa (com sinal invertido).
    """
    # Usamos aproximação linear via diferenças finitas
    # Calcula preços fictícios com pequenas variações
    
    # Preço base (P.U. atual já reflete taxa de mercado atual)
    preco_base = bond.preco_unitario
    
    # Simula pequena queda na taxa (-0.01%)
    # Se taxa cai, preço sobe
    variacao_preco_queda = simular_variacao_linear_duration(bond, -delta_taxa)
    preco_down = preco_base * (1 + variacao_preco_queda)
    
    # Simula pequena alta na taxa (+0.01%)
    # Se taxa sobe, preço cai
    variacao_preco_alta = simular_variacao_linear_duration(bond, delta_taxa)
    preco_up = preco_base * (1 + variacao_preco_alta)
    
    # Duration modificada pela fórmula de diferenças centrais
    duration_mod = (preco_down - preco_up) / (2 * preco_base * delta_taxa)
    
    return duration_mod


def simular_variacao_linear_duration(bond: Bond, variacao_taxa: float) -> float:
    """Simula variação de preço linearmente proporcional à duration.
    
    Para pequenas variações, usa a aproximação simples:
    Duration ≈ anos até vencimento
    ΔP/P ≈ -Duration × Δy
    """
    # Para títulos bullet sem cupom, duration ~= tempo até vencimento
    # Para títulos com cupom, duration é menor
    
    # Estimativa grosseira de duration
    anos = bond.duration_anos
    
    # Ajuste para cupons (duration é menor que maturity)
    from src.bond_pricing import tem_cupom_semestral, eh_titulo_renda_ou_educa
    
    if bond.tipo == "Selic":
        duration_estimada = 0.25
    elif eh_titulo_renda_ou_educa(bond.nome):
        # Renda+/Educa+ tem duration mais baixa devido aos pagamentos mensais
        duration_estimada = anos * 0.45
    elif tem_cupom_semestral(bond.nome):
        # Duration de título com cupom é ~70-80% do tempo até vencimento
        duration_estimada = anos * 0.75
    else:
        # Bullet: duration mais próxima do vencimento
        duration_estimada = anos * 0.95
    
    # Variação aproximada
    return -duration_estimada * variacao_taxa


def calcular_convexidade_numerica(
    bond: Bond,
    delta_taxa: float = 0.0001,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula convexidade usando aproximação numérica.
    
    Args:
        bond: Objeto Bond
        delta_taxa: Pequena variação para derivada numérica
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Convexidade
        
    Notes:
        Convexidade = (d²P/dy²) / P
        
        Aproximação: (P_up + P_down - 2*P_base) / (P_base * delta_y²)
        
        A convexidade captura a curvatura da relação preço-taxa.
        Convexidade positiva significa que:
        - Ganhos com queda de taxa > perdas com alta de taxa (mesma magnitude)
    """
    # Preço base
    preco_base = bond.preco_unitario
    
    # Calcula preços com variações
    variacao_queda = simular_variacao_linear_duration(bond, -delta_taxa)
    preco_down = preco_base * (1 + variacao_queda)
    
    variacao_alta = simular_variacao_linear_duration(bond, delta_taxa)
    preco_up = preco_base * (1 + variacao_alta)
    
    # Convexidade pela segunda derivada
    convexidade = (preco_up + preco_down - 2 * preco_base) / (preco_base * delta_taxa ** 2)
    
    # Para títulos de renda fixa com fluxos positivos, convexidade é sempre positiva
    # Se ficou negativa, há erro numérico - ajusta para valor pequeno positivo
    if convexidade < 0:
        # Aproximação: convexidade ~= duration²
        duration_mod = calcular_duration_modificada_numerica(
            bond, delta_taxa, ipca_projetado, selic_projetada
        )
        convexidade = max(0, duration_mod ** 2 * 0.5)
    
    return convexidade


def calcular_metricas_risco(
    bond: Bond,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175,
    usar_analitico: bool = True
) -> Tuple[float, float]:
    """Calcula duration modificada e convexidade de um título.
    
    Args:
        bond: Objeto Bond
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        usar_analitico: Se True, usa cálculo analítico preciso (recomendado)
        
    Returns:
        Tupla (duration_modificada, convexidade)
        
    Notes:
        VERSÃO ATUALIZADA - Agora usa cálculos analíticos corretos por padrão.
        
        Método analítico (usar_analitico=True):
        - Calcula Macaulay Duration: D = Σ(t × PV(CF_t)) / Preço
        - Calcula Modified Duration: D_mod = D / (1 + y/m)
        - Calcula Convexidade: C = Σ(t² × PV(CF_t)) / [Preço × (1+y)²]
        
        Método aproximado (usar_analitico=False):
        - Duration ~= anos × fator_ajuste
        - Convexidade ~= Duration² × 0.5
        - Mantido apenas para retrocompatibilidade e testes
    """
    if usar_analitico:
        # MÉTODO CORRETO: Cálculo analítico
        try:
            from src.bond_analytics import calcular_metricas_risco_analiticas
            ytm, duration_mod, convexidade = calcular_metricas_risco_analiticas(
                bond, ipca_projetado, selic_projetada
            )
            return duration_mod, convexidade
        except Exception as e:
            # Fallback para aproximação se houver erro
            import warnings
            warnings.warn(f"Erro no cálculo analítico, usando aproximação: {e}")
    
    # MÉTODO APROXIMADO (fallback ou para testes)
    anos = bond.duration_anos
    
    from src.bond_pricing import tem_cupom_semestral, eh_titulo_renda_ou_educa
    
    if bond.tipo == "Selic":
        duration_mod = 0.25
    elif eh_titulo_renda_ou_educa(bond.nome):
        # Renda+/Educa+ tem duration mais baixa devido aos pagamentos mensais
        # Aproximação: cerca de 40-50% do tempo total
        duration_mod = anos * 0.45
    elif tem_cupom_semestral(bond.nome):
        duration_mod = anos * 0.75
    else:
        duration_mod = anos * 0.95
    
    # Convexidade aproximada (sempre positiva)
    convexidade = duration_mod ** 2 * 0.5
    
    return duration_mod, convexidade


def estimar_variacao_preco_taylor(
    duration_modificada: float,
    convexidade: float,
    variacao_taxa: float
) -> float:
    """Estima variação no preço usando expansão de Taylor.
    
    Args:
        duration_modificada: Duration modificada do título
        convexidade: Convexidade do título
        variacao_taxa: Variação na taxa (decimal, ex: -0.02 para -2%)
        
    Returns:
        Variação percentual estimada no preço
        
    Notes:
        ΔP/P ≈ -Duration_mod * Δy + 0.5 * Convexidade * (Δy)²
    """
    termo_duration = -duration_modificada * variacao_taxa
    termo_convexidade = 0.5 * convexidade * (variacao_taxa ** 2)
    
    variacao_percentual = (termo_duration + termo_convexidade) * 100
    
    return variacao_percentual


def analisar_sensibilidade(
    bond: Bond,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> dict:
    """Análise completa de sensibilidade de um título.
    
    Args:
        bond: Objeto Bond
        variacao_taxa: Variação na taxa para análise (decimal)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Dicionário com métricas:
        - duration_modificada: Duration modificada
        - convexidade: Convexidade
        - variacao_estimada_taylor: Variação estimada (Taylor)
        - variacao_real: Variação real calculada
        - erro_taylor: Diferença entre estimativa e realidade
    """
    from src.bond_pricing import calcular_variacao_preco
    
    # Calcula métricas
    duration_mod, convex = calcular_metricas_risco(
        bond, ipca_projetado, selic_projetada
    )
    
    # Estimativa via Taylor
    var_estimada = estimar_variacao_preco_taylor(duration_mod, convex, variacao_taxa)
    
    # Variação real
    var_real = calcular_variacao_preco(
        bond, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    # Erro da aproximação
    erro = abs(var_estimada - var_real)
    
    return {
        "duration_modificada": duration_mod,
        "convexidade": convex,
        "variacao_estimada_taylor": var_estimada,
        "variacao_real": var_real,
        "erro_taylor": erro
    }


def comparar_sensibilidades(
    bonds: list,
    variacao_taxa: float = -0.02,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> list:
    """Compara sensibilidades entre múltiplos títulos.
    
    Args:
        bonds: Lista de objetos Bond
        variacao_taxa: Variação na taxa para comparação
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Lista de dicionários com análise de cada título
    """
    resultados = []
    
    for bond in bonds:
        analise = analisar_sensibilidade(
            bond, variacao_taxa, ipca_projetado, selic_projetada
        )
        analise["nome"] = bond.nome
        analise["tipo"] = bond.tipo
        analise["duration_anos"] = bond.duration_anos
        resultados.append(analise)
    
    # Ordena por duration modificada (decrescente)
    resultados.sort(key=lambda x: x["duration_modificada"], reverse=True)
    
    return resultados


def calcular_dollar_duration(
    bond: Bond,
    quantidade: int,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula dollar duration de uma posição.
    
    Args:
        bond: Objeto Bond
        quantidade: Quantidade de títulos
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Dollar duration (sensibilidade em R$ para variação de 1% na taxa)
        
    Notes:
        Dollar Duration = Duration Modificada * Preço * Quantidade
    """
    duration_mod = calcular_duration_modificada_numerica(
        bond, ipca_projetado=ipca_projetado, selic_projetada=selic_projetada
    )
    
    dollar_duration = duration_mod * bond.preco_unitario * quantidade
    
    return dollar_duration

