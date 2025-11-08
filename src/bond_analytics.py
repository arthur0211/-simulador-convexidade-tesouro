"""Cálculos analíticos precisos de duration e convexidade.

Este módulo implementa as fórmulas teóricas corretas de:
- Macaulay Duration
- Modified Duration
- Convexidade
- Yield to Maturity (YTM)

Baseado em:
- Fabozzi, F. J. (2012). Bond Markets, Analysis, and Strategies
- Hull, J. C. (2018). Options, Futures, and Other Derivatives
"""

from typing import Tuple, List
import numpy as np
from scipy.optimize import brentq
from src.data_loader import Bond


def gerar_fluxo_caixa_titulo(
    bond: Bond,
    taxa_contratual: float
) -> List[Tuple[float, float]]:
    """Gera fluxo de caixa de um título.
    
    Args:
        bond: Objeto Bond
        taxa_contratual: Taxa contratual do título (para gerar fluxos prometidos)
        
    Returns:
        Lista de tuplas (período_em_anos, valor_fluxo)
    """
    from src.bond_pricing import (
        tem_cupom_semestral, 
        eh_titulo_renda_ou_educa,
        gerar_fluxo_caixa_bullet, 
        gerar_fluxo_caixa_cupom_semestral,
        gerar_fluxo_caixa_renda_mensal
    )
    
    valor_nominal = 1000.0
    anos_vencimento = bond.duration_anos
    
    if anos_vencimento <= 0:
        return [(0, valor_nominal)]
    
    if eh_titulo_renda_ou_educa(bond.nome) and bond.anos_ate_conversao is not None:
        # Renda+ ou Educa+: pagamentos mensais após conversão
        return gerar_fluxo_caixa_renda_mensal(
            valor_nominal, taxa_contratual, bond.anos_ate_conversao, anos_vencimento
        )
    elif tem_cupom_semestral(bond.nome):
        # IPCA+ com juros semestrais
        return gerar_fluxo_caixa_cupom_semestral(valor_nominal, taxa_contratual, anos_vencimento)
    else:
        # Bullet (IPCA+ sem cupom, Prefixado)
        return gerar_fluxo_caixa_bullet(valor_nominal, taxa_contratual, anos_vencimento)


def calcular_yield_implicito(
    bond: Bond,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175,
    max_iter: int = 100
) -> float:
    """Calcula yield implícito (YTM) do título dado seu P.U. atual.
    
    Args:
        bond: Objeto Bond
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        max_iter: Máximo de iterações
        
    Returns:
        Yield to maturity (taxa anual)
        
    Notes:
        Resolve numericamente: PU_mercado = Σ[CF_t / (1 + ytm)^t]
        
        Para títulos IPCA+: retorna a taxa REAL implícita
        Para prefixados: retorna a taxa NOMINAL
    """
    preco_mercado = bond.preco_unitario
    
    # Taxa contratual (para gerar fluxos prometidos)
    if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
        taxa_real_titulo = bond.taxa_base / 100.0
        taxa_contratual = (1 + ipca_projetado) * (1 + taxa_real_titulo) - 1
        
    elif bond.tipo == "Prefixado":
        taxa_contratual = bond.taxa_base / 100.0
        
    elif bond.tipo == "Selic":
        spread = bond.taxa_base / 100.0
        taxa_contratual = selic_projetada + spread
        
    else:
        taxa_contratual = bond.taxa_base / 100.0
    
    # Gera fluxos de caixa
    fluxos = gerar_fluxo_caixa_titulo(bond, taxa_contratual)
    
    if not fluxos or bond.duration_anos <= 0:
        return taxa_contratual
    
    # Função objetivo: preço(ytm) - preço_mercado = 0
    def objetivo(ytm: float) -> float:
        preco_calculado = 0.0
        for t, cf in fluxos:
            if t > 0:
                preco_calculado += cf / ((1 + ytm) ** t)
            else:
                preco_calculado += cf
        return preco_calculado - preco_mercado
    
    # Resolve usando Brent (robusto e rápido)
    try:
        # Busca entre -10% e +30% a.a.
        ytm = brentq(objetivo, -0.10, 0.30, maxiter=max_iter)
        
        # Para títulos IPCA+, converte taxa nominal de volta para real
        if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
            taxa_real_implicita = ((1 + ytm) / (1 + ipca_projetado)) - 1
            return taxa_real_implicita
        
        return ytm
        
    except ValueError:
        # Se não convergiu, usa taxa contratual como fallback
        if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
            return bond.taxa_base / 100.0
        return taxa_contratual


def calcular_duration_macaulay(
    bond: Bond,
    taxa_yield: float,
    ipca_projetado: float = 0.045
) -> float:
    """Calcula Macaulay Duration analiticamente.
    
    Args:
        bond: Objeto Bond
        taxa_yield: Yield to maturity do título
        ipca_projetado: IPCA projetado (para títulos IPCA+)
        
    Returns:
        Macaulay Duration em anos
        
    Formula:
        D_mac = [Σ(t × PV(CF_t))] / Preço
        
    Notes:
        - Para títulos bullet zero-coupon: D = T (tempo até vencimento)
        - Para títulos com cupons: D < T
        - Para IPCA+: usa taxa nominal para descontar
    """
    # Para títulos IPCA+, converte taxa real para nominal
    if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
        taxa_real = taxa_yield
        taxa_nominal = (1 + ipca_projetado) * (1 + taxa_real) - 1
        taxa_desconto = taxa_nominal
        taxa_contratual = taxa_nominal
    else:
        taxa_desconto = taxa_yield
        taxa_contratual = taxa_yield
    
    # Gera fluxos
    fluxos = gerar_fluxo_caixa_titulo(bond, taxa_contratual)
    
    if not fluxos or bond.duration_anos <= 0:
        return bond.duration_anos
    
    # Calcula Σ(t × PV) e Σ(PV)
    soma_t_pv = 0.0
    soma_pv = 0.0
    
    for t, cf in fluxos:
        if t > 0:
            pv = cf / ((1 + taxa_desconto) ** t)
            soma_t_pv += t * pv
            soma_pv += pv
        else:
            # Fluxo imediato (não deveria acontecer, mas por segurança)
            soma_pv += cf
    
    if soma_pv <= 0:
        return bond.duration_anos
    
    duration_mac = soma_t_pv / soma_pv
    
    return duration_mac


def calcular_duration_modificada(
    bond: Bond,
    taxa_yield: float,
    ipca_projetado: float = 0.045
) -> float:
    """Calcula Modified Duration analiticamente.
    
    Args:
        bond: Objeto Bond
        taxa_yield: Yield to maturity do título
        ipca_projetado: IPCA projetado
        
    Returns:
        Modified Duration
        
    Formula:
        D_mod = D_mac / (1 + y/m)
        
        Onde:
        - D_mac = Macaulay Duration
        - y = yield
        - m = frequência de pagamentos por ano (1 para bullet, 2 para semestral)
        
    Notes:
        Modified Duration representa a sensibilidade do preço:
        ΔP/P ≈ -D_mod × Δy
    """
    from src.bond_pricing import tem_cupom_semestral
    
    # Calcula Macaulay Duration
    d_mac = calcular_duration_macaulay(bond, taxa_yield, ipca_projetado)
    
    # Ajusta pela frequência de pagamento
    if tem_cupom_semestral(bond.nome):
        # Cupons semestrais: m = 2
        if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
            taxa_nominal = (1 + ipca_projetado) * (1 + taxa_yield) - 1
            d_mod = d_mac / (1 + taxa_nominal / 2)
        else:
            d_mod = d_mac / (1 + taxa_yield / 2)
    else:
        # Bullet: m = 1
        if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
            taxa_nominal = (1 + ipca_projetado) * (1 + taxa_yield) - 1
            d_mod = d_mac / (1 + taxa_nominal)
        else:
            d_mod = d_mac / (1 + taxa_yield)
    
    return d_mod


def calcular_convexidade_analitica(
    bond: Bond,
    taxa_yield: float,
    ipca_projetado: float = 0.045
) -> float:
    """Calcula Convexidade analiticamente.
    
    Args:
        bond: Objeto Bond
        taxa_yield: Yield to maturity
        ipca_projetado: IPCA projetado
        
    Returns:
        Convexidade
        
    Formula:
        Convexity = [Σ(t² × PV(CF_t))] / [Preço × (1 + y)²]
        
        Para títulos com cupons semestrais (m=2):
        Convexity = [Σ(t × (t+1) × PV(CF_t))] / [Preço × m² × (1 + y/m)²]
        
    Notes:
        - Convexidade captura a curvatura da relação preço-yield
        - Sempre positiva para títulos convencionais
        - Maior convexidade = maior benefício em quedas de taxa
    """
    from src.bond_pricing import tem_cupom_semestral
    
    # Para títulos IPCA+, converte para taxa nominal
    if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
        taxa_real = taxa_yield
        taxa_nominal = (1 + ipca_projetado) * (1 + taxa_real) - 1
        taxa_desconto = taxa_nominal
        taxa_contratual = taxa_nominal
    else:
        taxa_desconto = taxa_yield
        taxa_contratual = taxa_yield
    
    # Gera fluxos
    fluxos = gerar_fluxo_caixa_titulo(bond, taxa_contratual)
    
    if not fluxos or bond.duration_anos <= 0:
        # Fallback: para títulos bullet, convex ≈ T²/(1+y)²
        return (bond.duration_anos ** 2) / ((1 + taxa_desconto) ** 2)
    
    # Calcula Σ(t² × PV) e Σ(PV)
    soma_t2_pv = 0.0
    soma_pv = 0.0
    
    for t, cf in fluxos:
        if t > 0:
            pv = cf / ((1 + taxa_desconto) ** t)
            soma_t2_pv += (t ** 2) * pv
            soma_pv += pv
        else:
            soma_pv += cf
    
    if soma_pv <= 0:
        return (bond.duration_anos ** 2) / ((1 + taxa_desconto) ** 2)
    
    # Ajusta pela frequência de pagamento
    if tem_cupom_semestral(bond.nome):
        # Para cupons semestrais
        m = 2
        convexidade = soma_t2_pv / (soma_pv * (m ** 2) * ((1 + taxa_desconto / m) ** 2))
    else:
        # Para bullet
        convexidade = soma_t2_pv / (soma_pv * ((1 + taxa_desconto) ** 2))
    
    return convexidade


def calcular_metricas_risco_analiticas(
    bond: Bond,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> Tuple[float, float, float]:
    """Calcula duration modificada e convexidade de forma analítica.
    
    Args:
        bond: Objeto Bond
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Tupla (yield_implicito, duration_modificada, convexidade)
        
    Notes:
        Esta é a implementação CORRETA e PRECISA que deve ser usada
        em produção. Substitui as aproximações simplificadas.
    """
    # Tratamento especial para Tesouro Selic
    if bond.tipo == "Selic":
        # Selic tem duration muito baixa (reajusta diariamente)
        return 0.0, 0.25, 0.03
    
    # Calcula yield implícito
    ytm = calcular_yield_implicito(bond, ipca_projetado, selic_projetada)
    
    # Calcula duration modificada
    d_mod = calcular_duration_modificada(bond, ytm, ipca_projetado)
    
    # Calcula convexidade
    convex = calcular_convexidade_analitica(bond, ytm, ipca_projetado)
    
    return ytm, d_mod, convex


def estimar_variacao_preco_taylor(
    duration_modificada: float,
    convexidade: float,
    variacao_taxa: float
) -> float:
    """Estima variação de preço usando expansão de Taylor de 2ª ordem.
    
    Args:
        duration_modificada: Duration modificada
        convexidade: Convexidade
        variacao_taxa: Variação na taxa (decimal, ex: -0.02 para -2%)
        
    Returns:
        Variação percentual estimada no preço
        
    Formula:
        ΔP/P ≈ -D_mod × Δy + 0.5 × Convexity × (Δy)²
        
    Notes:
        - Primeiro termo (duration): efeito linear
        - Segundo termo (convexidade): correção de curvatura
        - Precisão: ±1% para variações de até ±3%
    """
    termo_duration = -duration_modificada * variacao_taxa
    termo_convexidade = 0.5 * convexidade * (variacao_taxa ** 2)
    
    variacao_percentual = (termo_duration + termo_convexidade) * 100
    
    return variacao_percentual


def calcular_variacao_preco_direta(
    bond: Bond,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula variação de preço usando precificação direta (MAIS PRECISO).
    
    Args:
        bond: Objeto Bond
        variacao_taxa: Variação na taxa (decimal)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Variação percentual real no preço
        
    Notes:
        Este método é SEMPRE mais preciso que Taylor, mas não mostra
        explicitamente a contribuição de duration vs. convexidade.
    """
    from src.bond_pricing import calcular_preco_titulo
    
    preco_base = bond.preco_unitario
    preco_novo = calcular_preco_titulo(bond, variacao_taxa, ipca_projetado, selic_projetada)
    
    variacao_percentual = ((preco_novo - preco_base) / preco_base) * 100
    
    return variacao_percentual


def validar_aproximacao_taylor(
    bond: Bond,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> dict:
    """Compara aproximação de Taylor com cálculo direto.
    
    Args:
        bond: Objeto Bond
        variacao_taxa: Variação na taxa
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Dicionário com comparação:
        - variacao_direta: Cálculo direto (benchmark)
        - variacao_taylor: Aproximação de Taylor
        - erro_absoluto: Diferença absoluta
        - erro_relativo_pct: Erro percentual
        - precisao: "Excelente", "Boa", "Aceitável", "Ruim"
    """
    # Calcula métricas
    ytm, d_mod, convex = calcular_metricas_risco_analiticas(bond, ipca_projetado, selic_projetada)
    
    # Variação direta (benchmark)
    var_direta = calcular_variacao_preco_direta(bond, variacao_taxa, ipca_projetado, selic_projetada)
    
    # Variação via Taylor
    var_taylor = estimar_variacao_preco_taylor(d_mod, convex, variacao_taxa)
    
    # Erros
    erro_absoluto = abs(var_taylor - var_direta)
    erro_relativo_pct = (erro_absoluto / abs(var_direta)) * 100 if var_direta != 0 else 0
    
    # Classificação de precisão
    if erro_relativo_pct < 1:
        precisao = "Excelente"
    elif erro_relativo_pct < 3:
        precisao = "Boa"
    elif erro_relativo_pct < 5:
        precisao = "Aceitável"
    else:
        precisao = "Ruim"
    
    return {
        "variacao_direta": var_direta,
        "variacao_taylor": var_taylor,
        "erro_absoluto": erro_absoluto,
        "erro_relativo_pct": erro_relativo_pct,
        "precisao": precisao,
        "ytm": ytm,
        "duration_modificada": d_mod,
        "convexidade": convex
    }

