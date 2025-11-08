"""Parser e carregamento de dados dos títulos do Tesouro Direto."""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Tuple
import pandas as pd
import re


@dataclass
class Bond:
    """Representa um título do Tesouro Direto.
    
    Attributes:
        nome: Nome completo do título
        tipo: Tipo do título (IPCA+, Prefixado, Selic, Renda+, Educa+)
        taxa_base: Taxa base do título (ex: 8.01 para IPCA+ 8,01%)
        indexador: Indexador do título (IPCA, SELIC, None para prefixado)
        preco_unitario: Preço unitário atual do título
        investimento_minimo: Valor mínimo de investimento
        vencimento: Data de vencimento do título
        duration_anos: Duration em anos (tempo até vencimento)
        data_conversao: Data de conversão (para Renda+/Educa+), None para outros
        anos_ate_conversao: Anos até conversão (para Renda+/Educa+), None para outros
    """
    nome: str
    tipo: str
    taxa_base: float
    indexador: str
    preco_unitario: float
    investimento_minimo: float
    vencimento: datetime
    duration_anos: float
    data_conversao: datetime = None
    anos_ate_conversao: float = None


def parse_taxa(taxa_str: str) -> Tuple[str, float]:
    """Extrai o indexador e a taxa de uma string.
    
    Args:
        taxa_str: String da taxa (ex: "IPCA + 8,01%" ou "13,13%")
        
    Returns:
        Tupla (indexador, taxa_numerica)
        - indexador: "IPCA", "SELIC" ou "" para prefixado
        - taxa_numerica: valor numérico da taxa
        
    Examples:
        >>> parse_taxa("IPCA + 8,01%")
        ("IPCA", 8.01)
        >>> parse_taxa("13,13%")
        ("", 13.13)
    """
    taxa_str = taxa_str.strip()
    
    # Verifica se tem indexador
    if "+" in taxa_str:
        partes = taxa_str.split("+")
        indexador = partes[0].strip()
        taxa_parte = partes[1].strip()
    else:
        indexador = ""
        taxa_parte = taxa_str
    
    # Remove % e converte vírgula para ponto
    taxa_numerica = float(taxa_parte.replace("%", "").replace(",", "."))
    
    return indexador, taxa_numerica


def parse_valor_brl(valor_str: str) -> float:
    """Converte string de valor BRL para float.
    
    Args:
        valor_str: String com valor (ex: "R$ 1.234,56")
        
    Returns:
        Valor numérico
        
    Examples:
        >>> parse_valor_brl("R$ 1.234,56")
        1234.56
    """
    # Remove R$, espaços, e converte formato BR para US
    valor_limpo = valor_str.replace("R$", "").replace(" ", "").strip()
    valor_limpo = valor_limpo.replace(".", "").replace(",", ".")
    return float(valor_limpo)


def parse_data(data_str: str) -> datetime:
    """Converte string de data para datetime.
    
    Args:
        data_str: String com data (ex: "01/03/2028")
        
    Returns:
        Objeto datetime
    """
    return datetime.strptime(data_str, "%d/%m/%Y")


def calcular_duration_anos(vencimento: datetime) -> float:
    """Calcula duration em anos até o vencimento.
    
    Args:
        vencimento: Data de vencimento
        
    Returns:
        Número de anos até o vencimento (com decimais)
    """
    hoje = datetime.now()
    dias_restantes = (vencimento - hoje).days
    return dias_restantes / 365.25


def classificar_tipo(nome: str) -> str:
    """Classifica o tipo do título pelo nome.
    
    Args:
        nome: Nome do título
        
    Returns:
        Tipo do título: "Selic", "Prefixado", "IPCA+", "Renda+", "Educa+"
    """
    nome_upper = nome.upper()
    
    if "SELIC" in nome_upper:
        return "Selic"
    elif "PREFIXADO" in nome_upper:
        return "Prefixado"
    elif "RENDA+" in nome_upper or "APOSENTADORIA" in nome_upper:
        return "Renda+"
    elif "EDUCA+" in nome_upper:
        return "Educa+"
    elif "IPCA+" in nome_upper or "IPCA +" in nome_upper:
        return "IPCA+"
    else:
        return "Outro"


def extrair_ano_conversao(nome: str, tipo: str) -> int:
    """Extrai o ano de conversão (início dos pagamentos) do nome do título.
    
    Args:
        nome: Nome do título
        tipo: Tipo do título
        
    Returns:
        Ano de conversão ou None se não aplicável
        
    Examples:
        >>> extrair_ano_conversao("Tesouro Renda+ 2030", "Renda+")
        2030
        >>> extrair_ano_conversao("Tesouro Educa+ 2026", "Educa+")
        2026
    """
    if tipo not in ["Renda+", "Educa+"]:
        return None
    
    # Procura por 4 dígitos consecutivos (ano)
    match = re.search(r'(\d{4})', nome)
    if match:
        return int(match.group(1))
    
    return None


def calcular_data_conversao(ano_conversao: int) -> datetime:
    """Calcula a data de conversão (15/12 do ano de conversão).
    
    Args:
        ano_conversao: Ano de início dos pagamentos
        
    Returns:
        Data de conversão (15/12/ano)
    """
    if ano_conversao is None:
        return None
    
    # Padrão do Tesouro: conversão em 15/12
    return datetime(ano_conversao, 12, 15)


def carregar_titulos(caminho_csv: str = "rendimento-investir.csv") -> List[Bond]:
    """Carrega títulos do arquivo CSV.
    
    Args:
        caminho_csv: Caminho para o arquivo CSV
        
    Returns:
        Lista de objetos Bond
        
    Raises:
        FileNotFoundError: Se o arquivo não existir
        ValueError: Se houver erro no parsing dos dados
    """
    # Lê o CSV com separador de ponto e vírgula
    df = pd.read_csv(caminho_csv, sep=";", encoding="utf-8")
    
    # Remove linhas vazias
    df = df.dropna(how="all")
    
    titulos = []
    
    for _, row in df.iterrows():
        nome = row["Título"]
        taxa_str = row["Rendimento anual do título"]
        investimento_min_str = row["Investimento mínimo"]
        preco_unit_str = row["Preço unitário de investimento"]
        vencimento_str = row["Vencimento do Título"]
        
        # Parse dos dados
        indexador, taxa_base = parse_taxa(taxa_str)
        investimento_minimo = parse_valor_brl(investimento_min_str)
        preco_unitario = parse_valor_brl(preco_unit_str)
        vencimento = parse_data(vencimento_str)
        duration_anos = calcular_duration_anos(vencimento)
        tipo = classificar_tipo(nome)
        
        # Para Renda+/Educa+, extrai data de conversão
        data_conversao = None
        anos_ate_conversao = None
        
        if tipo in ["Renda+", "Educa+"]:
            ano_conversao = extrair_ano_conversao(nome, tipo)
            if ano_conversao:
                data_conversao = calcular_data_conversao(ano_conversao)
                anos_ate_conversao = calcular_duration_anos(data_conversao)
        
        # Cria objeto Bond
        bond = Bond(
            nome=nome,
            tipo=tipo,
            taxa_base=taxa_base,
            indexador=indexador,
            preco_unitario=preco_unitario,
            investimento_minimo=investimento_minimo,
            vencimento=vencimento,
            duration_anos=duration_anos,
            data_conversao=data_conversao,
            anos_ate_conversao=anos_ate_conversao
        )
        
        titulos.append(bond)
    
    return titulos


def titulos_para_dataframe(titulos: List[Bond]) -> pd.DataFrame:
    """Converte lista de títulos para DataFrame pandas.
    
    Args:
        titulos: Lista de objetos Bond
        
    Returns:
        DataFrame com dados dos títulos
    """
    dados = []
    for bond in titulos:
        dados.append({
            "Nome": bond.nome,
            "Tipo": bond.tipo,
            "Indexador": bond.indexador if bond.indexador else "Prefixado",
            "Taxa (%)": bond.taxa_base,
            "P.U. (R$)": bond.preco_unitario,
            "Invest. Mín. (R$)": bond.investimento_minimo,
            "Vencimento": bond.vencimento.strftime("%d/%m/%Y"),
            "Duration (anos)": round(bond.duration_anos, 2)
        })
    
    return pd.DataFrame(dados)


def filtrar_por_tipo(titulos: List[Bond], tipo: str) -> List[Bond]:
    """Filtra títulos por tipo.
    
    Args:
        titulos: Lista de títulos
        tipo: Tipo para filtrar (Selic, Prefixado, IPCA+, Renda+, Educa+)
        
    Returns:
        Lista filtrada de títulos
    """
    return [t for t in titulos if t.tipo == tipo]


def obter_tipos_disponiveis(titulos: List[Bond]) -> List[str]:
    """Retorna lista de tipos de títulos disponíveis.
    
    Args:
        titulos: Lista de títulos
        
    Returns:
        Lista de tipos únicos
    """
    return sorted(list(set(t.tipo for t in titulos)))

