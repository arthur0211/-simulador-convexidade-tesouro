"""Engine de precificação de títulos do Tesouro Direto."""

from datetime import datetime
from typing import List, Tuple
import numpy as np
from src.data_loader import Bond


def calcular_periodos_ate_vencimento(vencimento: datetime, data_atual: datetime = None) -> float:
    """Calcula períodos (anos) até o vencimento.
    
    Args:
        vencimento: Data de vencimento
        data_atual: Data de referência (default: hoje)
        
    Returns:
        Número de anos até vencimento
    """
    if data_atual is None:
        data_atual = datetime.now()
    
    dias = (vencimento - data_atual).days
    return max(0, dias / 365.25)


def tem_cupom_semestral(nome_titulo: str) -> bool:
    """Verifica se o título paga cupons semestrais.
    
    Args:
        nome_titulo: Nome do título
        
    Returns:
        True se paga cupons semestrais
    """
    return "Juros Semestrais" in nome_titulo or "Semestrais" in nome_titulo


def eh_titulo_renda_ou_educa(nome_titulo: str) -> bool:
    """Verifica se é título Renda+ ou Educa+ (pagamento mensal após conversão).
    
    Args:
        nome_titulo: Nome do título
        
    Returns:
        True se for Renda+ ou Educa+
    """
    return "Renda+" in nome_titulo or "Educa+" in nome_titulo


def gerar_fluxo_caixa_bullet(
    valor_nominal: float,
    taxa_anual: float,
    anos_vencimento: float
) -> List[Tuple[float, float]]:
    """Gera fluxo de caixa para título bullet (pagamento único no vencimento).
    
    Args:
        valor_nominal: Valor nominal do título (geralmente 1000)
        taxa_anual: Taxa anual do título (decimal, ex: 0.13 para 13%)
        anos_vencimento: Anos até o vencimento
        
    Returns:
        Lista de tuplas (período_em_anos, valor_fluxo)
        
    Notes:
        Para títulos bullet, o fluxo é o valor nominal acrescido de juros 
        compostos pela taxa do título até o vencimento.
    """
    if anos_vencimento <= 0:
        return [(0, valor_nominal)]
    
    # Valor que será recebido no vencimento (principal + juros)
    valor_final = valor_nominal * ((1 + taxa_anual) ** anos_vencimento)
    return [(anos_vencimento, valor_final)]


def gerar_fluxo_caixa_cupom_semestral(
    valor_nominal: float,
    taxa_anual: float,
    anos_vencimento: float
) -> List[Tuple[float, float]]:
    """Gera fluxo de caixa para título com cupons semestrais.
    
    Args:
        valor_nominal: Valor nominal do título
        taxa_anual: Taxa anual (decimal)
        anos_vencimento: Anos até o vencimento
        
    Returns:
        Lista de tuplas (período_em_anos, valor_fluxo)
    """
    if anos_vencimento <= 0:
        return [(0, valor_nominal)]
    
    # Taxa semestral
    taxa_semestral = (1 + taxa_anual) ** 0.5 - 1
    
    # Número de cupons (semestres)
    num_cupons = int(anos_vencimento * 2)
    
    # Valor do cupom semestral
    cupom = valor_nominal * taxa_semestral
    
    fluxos = []
    
    # Adiciona cupons semestrais
    for i in range(1, num_cupons + 1):
        periodo_anos = i * 0.5
        fluxos.append((periodo_anos, cupom))
    
    # Adiciona principal no último período
    if num_cupons > 0:
        fluxos[-1] = (fluxos[-1][0], fluxos[-1][1] + valor_nominal)
    else:
        fluxos.append((anos_vencimento, valor_nominal))
    
    return fluxos


def gerar_fluxo_caixa_renda_mensal(
    valor_nominal: float,
    taxa_anual: float,
    anos_ate_conversao: float,
    anos_vencimento_total: float
) -> List[Tuple[float, float]]:
    """Gera fluxo de caixa para Renda+/Educa+ (acumulação + renda mensal).
    
    Args:
        valor_nominal: Valor nominal do título
        taxa_anual: Taxa anual (decimal)
        anos_ate_conversao: Anos até início dos pagamentos mensais
        anos_vencimento_total: Anos totais até o vencimento final
        
    Returns:
        Lista de tuplas (período_em_anos, valor_fluxo)
        
    Notes:
        Renda+/Educa+ tem duas fases:
        1. Acumulação: Até a data de conversão (sem pagamentos)
        2. Renda: Pagamentos mensais constantes até o vencimento
        
        O valor acumulado até a conversão é usado como "principal" para
        calcular a renda mensal que será paga.
    """
    if anos_vencimento_total <= 0:
        return [(0, valor_nominal)]
    
    # Se já passou da conversão, trata como renda imediata
    anos_ate_conversao = max(0, anos_ate_conversao)
    
    # Anos de renda (após conversão)
    anos_renda = anos_vencimento_total - anos_ate_conversao
    
    if anos_renda <= 0:
        # Ainda está na fase de acumulação - funciona como bullet
        valor_convertido = valor_nominal * ((1 + taxa_anual) ** anos_vencimento_total)
        return [(anos_vencimento_total, valor_convertido)]
    
    # Valor acumulado até a conversão
    valor_na_conversao = valor_nominal * ((1 + taxa_anual) ** anos_ate_conversao)
    
    # Taxa mensal
    taxa_mensal = (1 + taxa_anual) ** (1/12) - 1
    
    # Número de pagamentos mensais
    num_pagamentos = int(anos_renda * 12)
    
    if num_pagamentos <= 0:
        return [(anos_vencimento_total, valor_na_conversao)]
    
    # Calcula renda mensal usando fórmula de anuidade
    # PMT = PV * [r * (1+r)^n] / [(1+r)^n - 1]
    fator = ((1 + taxa_mensal) ** num_pagamentos)
    renda_mensal = valor_na_conversao * (taxa_mensal * fator) / (fator - 1)
    
    fluxos = []
    
    # Adiciona pagamentos mensais a partir da conversão
    for i in range(1, num_pagamentos + 1):
        periodo_anos = anos_ate_conversao + (i / 12)
        fluxos.append((periodo_anos, renda_mensal))
    
    return fluxos


def calcular_preco_fluxo_caixa(
    fluxos: List[Tuple[float, float]],
    taxa_desconto: float
) -> float:
    """Calcula preço presente dos fluxos de caixa.
    
    Args:
        fluxos: Lista de tuplas (período_em_anos, valor_fluxo)
        taxa_desconto: Taxa de desconto anual (decimal)
        
    Returns:
        Valor presente total
    """
    valor_presente = 0.0
    
    for periodo, valor in fluxos:
        if periodo > 0:
            vp = valor / ((1 + taxa_desconto) ** periodo)
            valor_presente += vp
        else:
            valor_presente += valor
    
    return valor_presente


def calcular_preco_titulo(
    bond: Bond,
    variacao_taxa: float = 0.0,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175,
    usar_ytm_implicito: bool = True
) -> float:
    """Calcula o preço do título considerando variação na taxa.
    
    Args:
        bond: Objeto Bond com dados do título
        variacao_taxa: Variação na taxa (decimal, ex: -0.02 para -2%)
        ipca_projetado: IPCA projetado anual (decimal, default: 4.5%)
        selic_projetada: Selic projetada anual (decimal, default: 11.75%)
        usar_ytm_implicito: Se True, usa YTM implícito do P.U. atual como base
        
    Returns:
        Preço calculado do título
        
    Notes:
        VERSÃO CORRIGIDA:
        - Se usar_ytm_implicito=True (recomendado):
          1. Calcula YTM implícito do P.U. atual
          2. Aplica variação nesse YTM
          3. Recalcula preço com novo YTM
        
        - Se usar_ytm_implicito=False:
          Usa método antigo (pode ter erros para títulos não ao par)
    """
    valor_nominal = 1000.0  # Padrão Tesouro Direto
    anos_vencimento = bond.duration_anos
    
    if anos_vencimento <= 0:
        return bond.preco_unitario
    
    # Taxa CONTRATUAL do título (para gerar fluxos)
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
    
    # Gera fluxos de caixa usando taxa CONTRATUAL
    if eh_titulo_renda_ou_educa(bond.nome) and bond.anos_ate_conversao is not None:
        # Renda+ ou Educa+: pagamentos mensais após conversão
        fluxos = gerar_fluxo_caixa_renda_mensal(
            valor_nominal, taxa_contratual, bond.anos_ate_conversao, anos_vencimento
        )
    elif tem_cupom_semestral(bond.nome):
        # IPCA+ com juros semestrais
        fluxos = gerar_fluxo_caixa_cupom_semestral(valor_nominal, taxa_contratual, anos_vencimento)
    else:
        # Bullet (IPCA+ sem cupom, Prefixado)
        fluxos = gerar_fluxo_caixa_bullet(valor_nominal, taxa_contratual, anos_vencimento)
    
    if usar_ytm_implicito:
        # MÉTODO CORRETO: Usa YTM implícito
        try:
            from src.bond_analytics import calcular_yield_implicito
            
            # Calcula YTM atual (que faz P = P.U. mercado)
            ytm_atual = calcular_yield_implicito(bond, ipca_projetado, selic_projetada)
            
            # Para títulos IPCA+, YTM é em termos reais, precisa converter para nominal
            if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
                # ytm_atual já é a taxa real implícita
                taxa_real_nova = ytm_atual + variacao_taxa
                taxa_mercado = (1 + ipca_projetado) * (1 + taxa_real_nova) - 1
            else:
                # Para prefixados e outros, aplica variação direto
                taxa_mercado = ytm_atual + variacao_taxa
            
        except Exception:
            # Fallback para método antigo se der erro
            usar_ytm_implicito = False
    
    if not usar_ytm_implicito:
        # MÉTODO ANTIGO (fallback)
        if bond.tipo in ["IPCA+", "Renda+", "Educa+"]:
            taxa_real_mercado = taxa_real_titulo + variacao_taxa
            taxa_mercado = (1 + ipca_projetado) * (1 + taxa_real_mercado) - 1
        elif bond.tipo == "Prefixado":
            taxa_mercado = taxa_contratual + variacao_taxa
        elif bond.tipo == "Selic":
            taxa_mercado = taxa_contratual + variacao_taxa * 0.1
        else:
            taxa_mercado = taxa_contratual + variacao_taxa
    
    # Desconta fluxos pela taxa de MERCADO
    preco = calcular_preco_fluxo_caixa(fluxos, taxa_mercado)
    
    return preco


def calcular_variacao_preco(
    bond: Bond,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175,
    usar_calculo_direto: bool = True
) -> float:
    """Calcula variação percentual no preço dado uma variação na taxa.
    
    Args:
        bond: Objeto Bond
        variacao_taxa: Variação na taxa (decimal)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        usar_calculo_direto: Se True, usa precificação direta (mais preciso)
        
    Returns:
        Variação percentual no preço (ex: 15.3 para +15.3%)
        
    Notes:
        VERSÃO ATUALIZADA - Agora usa cálculo direto por padrão (mais preciso).
        
        Método direto (usar_calculo_direto=True):
        - Calcula preço com taxa original: P0
        - Calcula preço com taxa alterada: P1
        - Retorna: (P1 - P0) / P0 × 100%
        - Precisão: exata (dentro dos limites de modelagem)
        
        Método Taylor (usar_calculo_direto=False):
        - Usa aproximação: ΔP/P ≈ -Duration × Δy + 0.5 × Convexity × (Δy)²
        - Mais rápido, mas menos preciso para grandes variações
        - Mantido apenas para fins educacionais e comparação
    """
    if usar_calculo_direto:
        # MÉTODO MAIS PRECISO: Cálculo direto via precificação
        preco_base = bond.preco_unitario
        preco_novo = calcular_preco_titulo(bond, variacao_taxa, ipca_projetado, selic_projetada)
        
        variacao_percentual = ((preco_novo - preco_base) / preco_base) * 100.0
        return variacao_percentual
    
    # MÉTODO APROXIMADO: Expansão de Taylor (fallback)
    # Duration aproximada
    anos = bond.duration_anos
    
    # Ajuste por tipo de fluxo
    if bond.tipo == "Selic":
        duration = 0.25  # Selic reajusta constantemente, duration muito baixa
    elif eh_titulo_renda_ou_educa(bond.nome):
        duration = anos * 0.45  # Renda+/Educa+ tem duration mais baixa (pagamentos mensais)
    elif "Semestrais" in bond.nome or "Juros Semestrais" in bond.nome:
        duration = anos * 0.75  # Cupons reduzem duration
    else:
        duration = anos * 0.95  # Bullet
    
    # Convexidade aproximada (sempre positiva)
    convexidade = duration ** 2 * 0.5
    
    # Expansão de Taylor
    # ΔP/P ≈ -Duration × Δy + 0.5 × Convexidade × (Δy)²
    termo_duration = -duration * variacao_taxa
    termo_convexidade = 0.5 * convexidade * (variacao_taxa ** 2)
    
    variacao_percentual = (termo_duration + termo_convexidade) * 100.0
    
    return variacao_percentual


def calcular_novo_preco_unitario(
    bond: Bond,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula novo P.U. após marcação a mercado.
    
    Args:
        bond: Objeto Bond
        variacao_taxa: Variação na taxa (decimal, ex: -0.02 para -2%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Novo preço unitário
    """
    variacao_percentual = calcular_variacao_preco(
        bond, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    novo_preco = bond.preco_unitario * (1 + variacao_percentual / 100.0)
    return novo_preco


def simular_cenarios_preco(
    bond: Bond,
    variacoes_taxa: List[float],
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> List[Tuple[float, float, float]]:
    """Simula múltiplos cenários de preço para diferentes variações de taxa.
    
    Args:
        bond: Objeto Bond
        variacoes_taxa: Lista de variações de taxa (decimal)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Lista de tuplas (variacao_taxa_%, variacao_preco_%, novo_preco)
    """
    resultados = []
    
    for var_taxa in variacoes_taxa:
        var_preco = calcular_variacao_preco(bond, var_taxa, ipca_projetado, selic_projetada)
        novo_preco = bond.preco_unitario * (1 + var_preco / 100.0)
        
        resultados.append((var_taxa * 100, var_preco, novo_preco))
    
    return resultados

