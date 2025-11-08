"""Formatadores para valores monetários e percentuais."""


def formatar_brl(valor: float, decimais: int = 2) -> str:
    """Formata valor para formato BRL.
    
    Args:
        valor: Valor numérico
        decimais: Número de casas decimais (padrão: 2)
        
    Returns:
        String formatada (ex: "R$ 1.234,56")
        
    Examples:
        >>> formatar_brl(1234.56)
        'R$ 1.234,56'
        >>> formatar_brl(1000000, 2)
        'R$ 1.000.000,00'
    """
    # Formata com separadores
    if valor >= 0:
        sinal = ""
    else:
        sinal = "-"
        valor = abs(valor)
    
    # Formata número
    formato = f"{{:,.{decimais}f}}"
    valor_formatado = formato.format(valor)
    
    # Substitui . e , conforme padrão BR
    valor_formatado = valor_formatado.replace(",", "X").replace(".", ",").replace("X", ".")
    
    return f"{sinal}R$ {valor_formatado}"


def formatar_percentual(valor: float, decimais: int = 2, incluir_sinal: bool = False) -> str:
    """Formata valor como percentual.
    
    Args:
        valor: Valor percentual (ex: 8.5 para 8.5%)
        decimais: Número de casas decimais
        incluir_sinal: Se True, inclui + para valores positivos
        
    Returns:
        String formatada (ex: "8,50%" ou "+8,50%")
        
    Examples:
        >>> formatar_percentual(8.5)
        '8,50%'
        >>> formatar_percentual(8.5, incluir_sinal=True)
        '+8,50%'
    """
    formato = f"{{:.{decimais}f}}"
    valor_str = formato.format(valor).replace(".", ",")
    
    if incluir_sinal and valor > 0:
        return f"+{valor_str}%"
    else:
        return f"{valor_str}%"


def formatar_variacao_percentual(valor: float, decimais: int = 2) -> str:
    """Formata variação percentual com sinal.
    
    Args:
        valor: Valor da variação percentual
        decimais: Número de casas decimais
        
    Returns:
        String formatada com sinal (ex: "+15,30%" ou "-8,20%")
    """
    return formatar_percentual(valor, decimais, incluir_sinal=True)


def formatar_numero(valor: float, decimais: int = 2) -> str:
    """Formata número com separadores de milhar padrão BR.
    
    Args:
        valor: Valor numérico
        decimais: Número de casas decimais
        
    Returns:
        String formatada (ex: "1.234,56")
    """
    formato = f"{{:,.{decimais}f}}"
    valor_formatado = formato.format(valor)
    
    # Substitui . e , conforme padrão BR
    valor_formatado = valor_formatado.replace(",", "X").replace(".", ",").replace("X", ".")
    
    return valor_formatado


def formatar_titulo_taxa(indexador: str, taxa: float) -> str:
    """Formata taxa de um título.
    
    Args:
        indexador: Indexador do título ("IPCA", "SELIC", "" para prefixado)
        taxa: Taxa numérica
        
    Returns:
        String formatada (ex: "IPCA + 8,01%" ou "13,13%")
    """
    taxa_str = formatar_percentual(taxa)
    
    if indexador:
        return f"{indexador} + {taxa_str}"
    else:
        return taxa_str

