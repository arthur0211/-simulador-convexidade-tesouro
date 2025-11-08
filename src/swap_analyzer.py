"""Analisador de estratégias de swap entre títulos."""

from typing import Dict, Tuple, List
from dataclasses import dataclass
from src.data_loader import Bond
from src.bond_pricing import calcular_novo_preco_unitario


@dataclass
class ResultadoSwap:
    """Resultado de uma simulação de swap.
    
    Attributes:
        titulo_origem: Nome do título vendido
        titulo_destino: Nome do título comprado
        quantidade_origem: Quantidade de títulos vendidos
        quantidade_destino_meta: Quantidade desejada do título destino
        variacao_taxa: Variação de taxa aplicada
        pu_origem_inicial: P.U. inicial do título origem
        pu_origem_pos: P.U. após marcação (título origem)
        pu_destino_inicial: P.U. inicial do título destino
        pu_destino_pos: P.U. após marcação (título destino)
        valor_venda_total: Valor total obtido na venda
        quantidade_comprada: Quantidade que pode ser comprada
        faltam_para_meta: Quantos faltam para atingir meta (negativo se sobrou)
        lucro_marcacao: Lucro da marcação a mercado
        valor_sobra: Valor que sobra após compra (se houver)
        vantajoso: Se a operação é vantajosa
    """
    titulo_origem: str
    titulo_destino: str
    quantidade_origem: int
    quantidade_destino_meta: int
    variacao_taxa: float
    pu_origem_inicial: float
    pu_origem_pos: float
    pu_destino_inicial: float
    pu_destino_pos: float
    valor_venda_total: float
    quantidade_comprada: float
    faltam_para_meta: float
    lucro_marcacao: float
    valor_sobra: float
    vantajoso: bool


def simular_swap(
    bond_origem: Bond,
    bond_destino: Bond,
    quantidade_origem: int,
    quantidade_destino_meta: int,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> ResultadoSwap:
    """Simula estratégia de swap entre dois títulos.
    
    Args:
        bond_origem: Título que será vendido (geralmente vencimento mais longo)
        bond_destino: Título que será comprado (geralmente vencimento desejado)
        quantidade_origem: Quantidade de títulos origem possuídos
        quantidade_destino_meta: Quantidade desejada do título destino
        variacao_taxa: Cenário de variação na taxa (decimal, ex: -0.02 para -2%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        ResultadoSwap com análise completa da operação
    """
    # Preços iniciais
    pu_origem_inicial = bond_origem.preco_unitario
    pu_destino_inicial = bond_destino.preco_unitario
    
    # Preços após marcação a mercado
    pu_origem_pos = calcular_novo_preco_unitario(
        bond_origem, variacao_taxa, ipca_projetado, selic_projetada
    )
    pu_destino_pos = calcular_novo_preco_unitario(
        bond_destino, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    # Simulação da venda
    valor_investido_origem = pu_origem_inicial * quantidade_origem
    valor_venda_total = pu_origem_pos * quantidade_origem
    lucro_marcacao = valor_venda_total - valor_investido_origem
    
    # Simulação da compra
    quantidade_comprada = valor_venda_total / pu_destino_pos
    faltam_para_meta = quantidade_destino_meta - quantidade_comprada
    
    # Valor que sobra (se conseguir comprar tudo)
    if quantidade_comprada >= quantidade_destino_meta:
        valor_sobra = valor_venda_total - (quantidade_destino_meta * pu_destino_pos)
    else:
        valor_sobra = 0.0
    
    # Verifica se é vantajoso
    # Vantajoso se: lucro na marcação > 0 OU se consegue comprar quantidade desejada
    vantajoso = lucro_marcacao > 0 or quantidade_comprada >= quantidade_destino_meta
    
    return ResultadoSwap(
        titulo_origem=bond_origem.nome,
        titulo_destino=bond_destino.nome,
        quantidade_origem=quantidade_origem,
        quantidade_destino_meta=quantidade_destino_meta,
        variacao_taxa=variacao_taxa,
        pu_origem_inicial=pu_origem_inicial,
        pu_origem_pos=pu_origem_pos,
        pu_destino_inicial=pu_destino_inicial,
        pu_destino_pos=pu_destino_pos,
        valor_venda_total=valor_venda_total,
        quantidade_comprada=quantidade_comprada,
        faltam_para_meta=faltam_para_meta,
        lucro_marcacao=lucro_marcacao,
        valor_sobra=valor_sobra,
        vantajoso=vantajoso
    )


def calcular_quantidade_necessaria_origem(
    bond_origem: Bond,
    bond_destino: Bond,
    quantidade_destino_meta: int,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula quantos títulos origem são necessários para comprar quantidade desejada.
    
    Args:
        bond_origem: Título que será vendido
        bond_destino: Título que será comprado
        quantidade_destino_meta: Quantidade desejada do título destino
        variacao_taxa: Cenário de variação na taxa
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Quantidade necessária de títulos origem
    """
    # Preços após marcação
    pu_origem_pos = calcular_novo_preco_unitario(
        bond_origem, variacao_taxa, ipca_projetado, selic_projetada
    )
    pu_destino_pos = calcular_novo_preco_unitario(
        bond_destino, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    # Valor necessário para comprar a meta
    valor_necessario = quantidade_destino_meta * pu_destino_pos
    
    # Quantidade de títulos origem necessária
    qtd_origem_necessaria = valor_necessario / pu_origem_pos
    
    return qtd_origem_necessaria


def analisar_multiplos_cenarios(
    bond_origem: Bond,
    bond_destino: Bond,
    quantidade_origem: int,
    quantidade_destino_meta: int,
    cenarios_taxa: list,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> Dict[float, ResultadoSwap]:
    """Analisa swap em múltiplos cenários de taxa.
    
    Args:
        bond_origem: Título origem
        bond_destino: Título destino
        quantidade_origem: Quantidade de títulos origem
        quantidade_destino_meta: Meta de títulos destino
        cenarios_taxa: Lista de cenários de variação de taxa
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Dicionário {variacao_taxa: ResultadoSwap}
    """
    resultados = {}
    
    for var_taxa in cenarios_taxa:
        resultado = simular_swap(
            bond_origem,
            bond_destino,
            quantidade_origem,
            quantidade_destino_meta,
            var_taxa,
            ipca_projetado,
            selic_projetada
        )
        resultados[var_taxa] = resultado
    
    return resultados


def comparar_opcoes_swap(
    bonds_origem: list,
    bond_destino: Bond,
    quantidade_destino_meta: int,
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> list:
    """Compara múltiplas opções de título origem para swap.
    
    Args:
        bonds_origem: Lista de títulos candidatos a serem vendidos
        bond_destino: Título destino
        quantidade_destino_meta: Meta de títulos destino
        variacao_taxa: Cenário de variação de taxa
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Lista de dicionários com análise de cada opção
    """
    opcoes = []
    
    for bond_origem in bonds_origem:
        # Calcula quantidade necessária
        qtd_necessaria = calcular_quantidade_necessaria_origem(
            bond_origem,
            bond_destino,
            quantidade_destino_meta,
            variacao_taxa,
            ipca_projetado,
            selic_projetada
        )
        
        # Simula swap com quantidade necessária
        resultado = simular_swap(
            bond_origem,
            bond_destino,
            int(qtd_necessaria) + 1,  # Arredonda para cima
            quantidade_destino_meta,
            variacao_taxa,
            ipca_projetado,
            selic_projetada
        )
        
        opcoes.append({
            "titulo_origem": bond_origem.nome,
            "quantidade_necessaria": qtd_necessaria,
            "investimento_necessario": bond_origem.preco_unitario * qtd_necessaria,
            "lucro_marcacao": resultado.lucro_marcacao,
            "taxa_retorno": (resultado.lucro_marcacao / (bond_origem.preco_unitario * qtd_necessaria)) * 100,
            "duration_origem": bond_origem.duration_anos
        })
    
    # Ordena por maior lucro
    opcoes.sort(key=lambda x: x["lucro_marcacao"], reverse=True)
    
    return opcoes


def gerar_relatorio_swap(resultado: ResultadoSwap) -> Dict[str, any]:
    """Gera relatório formatado do resultado do swap.
    
    Args:
        resultado: Objeto ResultadoSwap
        
    Returns:
        Dicionário com informações formatadas
    """
    # Calcula métricas adicionais
    var_origem_pct = ((resultado.pu_origem_pos - resultado.pu_origem_inicial) / 
                      resultado.pu_origem_inicial) * 100
    var_destino_pct = ((resultado.pu_destino_pos - resultado.pu_destino_inicial) / 
                       resultado.pu_destino_inicial) * 100
    
    taxa_retorno = (resultado.lucro_marcacao / 
                    (resultado.pu_origem_inicial * resultado.quantidade_origem)) * 100
    
    # Status da meta
    if resultado.quantidade_comprada >= resultado.quantidade_destino_meta:
        status_meta = "META ATINGIDA"
        if resultado.valor_sobra > 0:
            detalhes_meta = f"Com sobra de R$ {resultado.valor_sobra:.2f}"
        else:
            detalhes_meta = "Exatamente a quantidade desejada"
    else:
        status_meta = "META NÃO ATINGIDA"
        detalhes_meta = f"Faltam {resultado.faltam_para_meta:.2f} títulos"
    
    # Recomendação
    if resultado.vantajoso and resultado.quantidade_comprada >= resultado.quantidade_destino_meta:
        recomendacao = "EXECUTAR SWAP - Operação vantajosa e atinge meta"
    elif resultado.vantajoso and resultado.lucro_marcacao > 0:
        recomendacao = "CONSIDERAR - Há lucro mas não atinge meta completa"
    elif resultado.quantidade_comprada >= resultado.quantidade_destino_meta:
        recomendacao = "ANALISAR - Atinge meta mas sem lucro significativo"
    else:
        recomendacao = "NÃO RECOMENDADO - Não atinge meta e sem lucro"
    
    return {
        "cenario": {
            "variacao_taxa_pct": resultado.variacao_taxa * 100,
            "titulo_origem": resultado.titulo_origem,
            "titulo_destino": resultado.titulo_destino,
        },
        "posicao_origem": {
            "quantidade": resultado.quantidade_origem,
            "pu_inicial": resultado.pu_origem_inicial,
            "pu_pos_marcacao": resultado.pu_origem_pos,
            "variacao_pct": var_origem_pct,
            "valor_venda": resultado.valor_venda_total,
        },
        "titulo_destino": {
            "quantidade_meta": resultado.quantidade_destino_meta,
            "pu_inicial": resultado.pu_destino_inicial,
            "pu_pos_marcacao": resultado.pu_destino_pos,
            "variacao_pct": var_destino_pct,
            "quantidade_comprada": resultado.quantidade_comprada,
        },
        "resultado": {
            "lucro_marcacao": resultado.lucro_marcacao,
            "taxa_retorno_pct": taxa_retorno,
            "status_meta": status_meta,
            "detalhes_meta": detalhes_meta,
            "valor_sobra": resultado.valor_sobra,
        },
        "analise": {
            "vantajoso": resultado.vantajoso,
            "recomendacao": recomendacao,
        }
    }


# ============================================================================
# SWAP PARA MÚLTIPLOS TÍTULOS (CARTEIRA DE DESTINO)
# ============================================================================

@dataclass
class MetaTitulo:
    """Meta de quantidade para um título específico.
    
    Attributes:
        bond: Objeto Bond do título desejado
        quantidade_meta: Quantidade desejada deste título
    """
    bond: Bond
    quantidade_meta: int


@dataclass
class ResultadoSwapMultiplo:
    """Resultado de swap de um título para múltiplos destinos.
    
    Attributes:
        titulo_origem: Nome do título vendido
        quantidade_origem: Quantidade vendida
        variacao_taxa: Variação de taxa aplicada
        pu_origem_inicial: P.U. inicial origem
        pu_origem_pos: P.U. origem após marcação
        valor_investido_inicial: Valor total investido inicialmente
        valor_venda_total: Valor obtido na venda
        lucro_marcacao_origem: Lucro/prejuízo na marcação do título origem
        taxa_retorno_origem: Taxa de retorno da marcação (%)
        metas: Lista de resultados por título destino
        valor_total_gasto: Valor total gasto nas compras
        valor_sobrando: Valor que sobrou após todas as compras
        todas_metas_atingidas: Se todas as metas foram atingidas
        operacao_viavel: Se a operação é viável
    """
    titulo_origem: str
    quantidade_origem: int
    variacao_taxa: float
    pu_origem_inicial: float
    pu_origem_pos: float
    valor_investido_inicial: float
    valor_venda_total: float
    lucro_marcacao_origem: float
    taxa_retorno_origem: float
    metas: List[Dict]
    valor_total_gasto: float
    valor_sobrando: float
    todas_metas_atingidas: bool
    operacao_viavel: bool


def simular_swap_multiplo(
    bond_origem: Bond,
    quantidade_origem: int,
    metas_destino: List[MetaTitulo],
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> ResultadoSwapMultiplo:
    """Simula swap de um título para múltiplos títulos de destino (carteira).
    
    Args:
        bond_origem: Título que será vendido
        quantidade_origem: Quantidade de títulos origem a vender
        metas_destino: Lista de MetaTitulo com títulos e quantidades desejadas
        variacao_taxa: Cenário de variação na taxa (ex: -0.02 para -2%)
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        ResultadoSwapMultiplo com análise completa da operação
        
    Example:
        ```python
        metas = [
            MetaTitulo(bond_2030, quantidade_meta=10),
            MetaTitulo(bond_2035, quantidade_meta=15),
            MetaTitulo(bond_2045, quantidade_meta=5),
        ]
        resultado = simular_swap_multiplo(bond_2065, 50, metas, -0.02)
        ```
    """
    # Preços do título origem
    pu_origem_inicial = bond_origem.preco_unitario
    pu_origem_pos = calcular_novo_preco_unitario(
        bond_origem, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    # Simulação da venda
    valor_investido_inicial = pu_origem_inicial * quantidade_origem
    valor_venda_total = pu_origem_pos * quantidade_origem
    lucro_marcacao_origem = valor_venda_total - valor_investido_inicial
    taxa_retorno_origem = (lucro_marcacao_origem / valor_investido_inicial * 100) if valor_investido_inicial > 0 else 0
    
    # Simulação das compras
    valor_disponivel = valor_venda_total
    resultados_metas = []
    
    for meta in metas_destino:
        bond_destino = meta.bond
        qtd_meta = meta.quantidade_meta
        
        # Preços do título destino
        pu_destino_inicial = bond_destino.preco_unitario
        pu_destino_pos = calcular_novo_preco_unitario(
            bond_destino, variacao_taxa, ipca_projetado, selic_projetada
        )
        
        # Custo para atingir meta
        custo_meta = qtd_meta * pu_destino_pos
        
        # Verifica se há recursos suficientes
        if valor_disponivel >= custo_meta:
            # Consegue comprar tudo
            qtd_comprada = qtd_meta
            valor_gasto = custo_meta
            meta_atingida = True
            faltam = 0
        else:
            # Compra o que conseguir
            qtd_comprada = valor_disponivel / pu_destino_pos if pu_destino_pos > 0 else 0
            valor_gasto = valor_disponivel
            meta_atingida = False
            faltam = qtd_meta - qtd_comprada
        
        # Atualiza saldo disponível
        valor_disponivel -= valor_gasto
        
        # Variações percentuais
        var_preco_destino_pct = ((pu_destino_pos - pu_destino_inicial) / pu_destino_inicial * 100) if pu_destino_inicial > 0 else 0
        
        resultados_metas.append({
            "titulo": bond_destino.nome,
            "tipo": bond_destino.tipo,
            "quantidade_meta": qtd_meta,
            "quantidade_comprada": qtd_comprada,
            "faltam": faltam,
            "meta_atingida": meta_atingida,
            "pu_inicial": pu_destino_inicial,
            "pu_pos_marcacao": pu_destino_pos,
            "variacao_preco_pct": var_preco_destino_pct,
            "custo_total": valor_gasto,
            "custo_por_titulo": pu_destino_pos,
        })
    
    # Totalizadores
    valor_total_gasto = valor_venda_total - valor_disponivel
    valor_sobrando = valor_disponivel
    todas_metas_atingidas = all(m["meta_atingida"] for m in resultados_metas)
    
    # Critério de viabilidade
    operacao_viavel = lucro_marcacao_origem >= 0 or todas_metas_atingidas
    
    return ResultadoSwapMultiplo(
        titulo_origem=bond_origem.nome,
        quantidade_origem=quantidade_origem,
        variacao_taxa=variacao_taxa,
        pu_origem_inicial=pu_origem_inicial,
        pu_origem_pos=pu_origem_pos,
        valor_investido_inicial=valor_investido_inicial,
        valor_venda_total=valor_venda_total,
        lucro_marcacao_origem=lucro_marcacao_origem,
        taxa_retorno_origem=taxa_retorno_origem,
        metas=resultados_metas,
        valor_total_gasto=valor_total_gasto,
        valor_sobrando=valor_sobrando,
        todas_metas_atingidas=todas_metas_atingidas,
        operacao_viavel=operacao_viavel
    )


def calcular_quantidade_origem_necessaria_multiplo(
    bond_origem: Bond,
    metas_destino: List[MetaTitulo],
    variacao_taxa: float,
    ipca_projetado: float = 0.045,
    selic_projetada: float = 0.1175
) -> float:
    """Calcula quantos títulos origem são necessários para atingir todas as metas.
    
    Args:
        bond_origem: Título origem
        metas_destino: Lista de metas
        variacao_taxa: Variação de taxa
        ipca_projetado: IPCA projetado
        selic_projetada: Selic projetada
        
    Returns:
        Quantidade necessária de títulos origem
    """
    # Preço origem após marcação
    pu_origem_pos = calcular_novo_preco_unitario(
        bond_origem, variacao_taxa, ipca_projetado, selic_projetada
    )
    
    # Calcula custo total das metas
    custo_total = 0.0
    for meta in metas_destino:
        pu_destino_pos = calcular_novo_preco_unitario(
            meta.bond, variacao_taxa, ipca_projetado, selic_projetada
        )
        custo_total += meta.quantidade_meta * pu_destino_pos
    
    # Quantidade origem necessária
    qtd_origem_necessaria = custo_total / pu_origem_pos if pu_origem_pos > 0 else float('inf')
    
    return qtd_origem_necessaria


def gerar_relatorio_swap_multiplo(resultado: ResultadoSwapMultiplo) -> Dict:
    """Gera relatório formatado do swap múltiplo.
    
    Args:
        resultado: ResultadoSwapMultiplo
        
    Returns:
        Dicionário com análise formatada
    """
    # Variação origem
    var_origem_pct = ((resultado.pu_origem_pos - resultado.pu_origem_inicial) / 
                      resultado.pu_origem_inicial * 100) if resultado.pu_origem_inicial > 0 else 0
    
    # Status geral
    if resultado.todas_metas_atingidas and resultado.lucro_marcacao_origem > 0:
        status = "EXCELENTE"
        recomendacao = "EXECUTAR SWAP - Todas as metas atingidas com lucro!"
    elif resultado.todas_metas_atingidas:
        status = "BOM"
        recomendacao = "CONSIDERAR - Todas as metas atingidas"
    elif resultado.lucro_marcacao_origem > 0:
        status = "PARCIAL"
        recomendacao = "ANALISAR - Há lucro mas nem todas as metas foram atingidas"
    else:
        status = "INSUFICIENTE"
        recomendacao = "NÃO RECOMENDADO - Metas não atingidas e sem lucro significativo"
    
    # Metas atingidas vs. não atingidas
    metas_atingidas = [m for m in resultado.metas if m["meta_atingida"]]
    metas_nao_atingidas = [m for m in resultado.metas if not m["meta_atingida"]]
    
    return {
        "cenario": {
            "variacao_taxa_pct": resultado.variacao_taxa * 100,
            "titulo_origem": resultado.titulo_origem,
            "quantidade_vendida": resultado.quantidade_origem,
        },
        "venda": {
            "pu_inicial": resultado.pu_origem_inicial,
            "pu_pos_marcacao": resultado.pu_origem_pos,
            "variacao_pct": var_origem_pct,
            "valor_investido": resultado.valor_investido_inicial,
            "valor_venda": resultado.valor_venda_total,
            "lucro_marcacao": resultado.lucro_marcacao_origem,
            "taxa_retorno_pct": resultado.taxa_retorno_origem,
        },
        "compras": {
            "total_metas": len(resultado.metas),
            "metas_atingidas": len(metas_atingidas),
            "metas_nao_atingidas": len(metas_nao_atingidas),
            "valor_total_gasto": resultado.valor_total_gasto,
            "valor_sobrando": resultado.valor_sobrando,
            "detalhes": resultado.metas,
        },
        "resultado": {
            "status": status,
            "todas_metas_atingidas": resultado.todas_metas_atingidas,
            "operacao_viavel": resultado.operacao_viavel,
            "recomendacao": recomendacao,
        }
    }

