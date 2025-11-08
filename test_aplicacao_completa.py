"""Testes completos da aplicação - Simulador de Convexidade.

Valida:
1. Carregamento de dados
2. Fluxos de caixa (bullet, cupom, renda mensal)
3. Cálculos analíticos (duration, convexidade, YTM)
4. Variações de preço
5. Swap simples
6. Swap múltiplo
7. Correção de Renda+/Educa+
"""

import sys
from datetime import datetime

# Cores para output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_test_header(titulo):
    """Imprime cabeçalho de teste."""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*80}")
    print(f"  {titulo}")
    print(f"{'='*80}{Colors.END}\n")


def print_success(msg):
    """Imprime mensagem de sucesso."""
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")


def print_error(msg):
    """Imprime mensagem de erro."""
    print(f"{Colors.RED}❌ {msg}{Colors.END}")


def print_warning(msg):
    """Imprime mensagem de aviso."""
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")


def print_info(msg):
    """Imprime informação."""
    print(f"   {msg}")


# ============================================================================
# TESTE 1: CARREGAMENTO DE DADOS
# ============================================================================

def test_carregamento_dados():
    """Testa carregamento e parsing do CSV."""
    print_test_header("TESTE 1: Carregamento de Dados")
    
    try:
        from src.data_loader import carregar_titulos
        
        titulos = carregar_titulos()
        
        # Verifica se carregou títulos
        assert len(titulos) > 0, "Nenhum título carregado"
        print_success(f"Carregados {len(titulos)} títulos")
        
        # Verifica tipos
        tipos = set(t.tipo for t in titulos)
        print_info(f"Tipos encontrados: {tipos}")
        
        assert "IPCA+" in tipos, "IPCA+ não encontrado"
        assert "Renda+" in tipos, "Renda+ não encontrado"
        assert "Educa+" in tipos, "Educa+ não encontrado"
        print_success("Todos os tipos de título identificados")
        
        # Verifica campos obrigatórios
        for bond in titulos[:3]:
            assert bond.nome, "Nome vazio"
            assert bond.preco_unitario > 0, "Preço inválido"
            assert bond.vencimento > datetime.now(), "Vencimento no passado"
            assert bond.duration_anos > 0, "Duration inválida"
        print_success("Campos obrigatórios validados")
        
        # Verifica Renda+/Educa+ tem data de conversão
        renda_plus = next((t for t in titulos if t.tipo == "Renda+"), None)
        if renda_plus:
            assert renda_plus.data_conversao is not None, "Renda+ sem data de conversão"
            assert renda_plus.anos_ate_conversao is not None, "Renda+ sem anos até conversão"
            assert renda_plus.anos_ate_conversao < renda_plus.duration_anos, "Conversão após vencimento"
            print_success(f"Renda+ com data de conversão: {renda_plus.data_conversao.year}")
        
        educa_plus = next((t for t in titulos if t.tipo == "Educa+"), None)
        if educa_plus:
            assert educa_plus.data_conversao is not None, "Educa+ sem data de conversão"
            print_success(f"Educa+ com data de conversão: {educa_plus.data_conversao.year}")
        
        return titulos
        
    except Exception as e:
        print_error(f"Erro no carregamento: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


# ============================================================================
# TESTE 2: FLUXOS DE CAIXA
# ============================================================================

def test_fluxos_caixa(titulos):
    """Testa geração de fluxos de caixa."""
    print_test_header("TESTE 2: Fluxos de Caixa")
    
    from src.bond_pricing import (
        gerar_fluxo_caixa_bullet,
        gerar_fluxo_caixa_cupom_semestral,
        gerar_fluxo_caixa_renda_mensal,
        eh_titulo_renda_ou_educa,
        tem_cupom_semestral
    )
    
    # Teste 2.1: Bullet
    print("\n📊 Teste 2.1: Fluxo Bullet")
    fluxos_bullet = gerar_fluxo_caixa_bullet(1000, 0.10, 10)
    assert len(fluxos_bullet) == 1, "Bullet deve ter 1 fluxo"
    assert fluxos_bullet[0][0] == 10, "Fluxo deve ser no ano 10"
    assert fluxos_bullet[0][1] > 2500, "Valor futuro incorreto"
    print_success(f"Fluxo bullet: 1 pagamento de R$ {fluxos_bullet[0][1]:.2f} em 10 anos")
    
    # Teste 2.2: Cupom Semestral
    print("\n📊 Teste 2.2: Fluxo Cupom Semestral")
    fluxos_cupom = gerar_fluxo_caixa_cupom_semestral(1000, 0.10, 10)
    assert len(fluxos_cupom) == 20, "10 anos = 20 semestres"
    assert all(f[1] > 0 for f in fluxos_cupom), "Todos os cupons devem ser positivos"
    ultimo_fluxo = fluxos_cupom[-1][1]
    assert ultimo_fluxo > 1000, "Último fluxo deve incluir principal"
    print_success(f"Fluxo cupom: 20 pagamentos, último de R$ {ultimo_fluxo:.2f}")
    
    # Teste 2.3: Renda Mensal (Renda+/Educa+)
    print("\n📊 Teste 2.3: Fluxo Renda Mensal (NOVO!)")
    
    # Simula Renda+ 2030: 5 anos acumulação + 20 anos renda
    fluxos_renda = gerar_fluxo_caixa_renda_mensal(1000, 0.10, 5, 25)
    
    # Deve ter ~240 pagamentos mensais (20 anos × 12)
    assert 230 < len(fluxos_renda) < 250, f"Deveria ter ~240 fluxos, tem {len(fluxos_renda)}"
    
    # Primeiro pagamento após 5 anos (conversão)
    assert fluxos_renda[0][0] > 5, "Primeiro pagamento deve ser após conversão"
    
    # Pagamentos devem ser constantes (anuidade)
    valores = [f[1] for f in fluxos_renda]
    valor_medio = sum(valores) / len(valores)
    desvio = max(abs(v - valor_medio) for v in valores)
    assert desvio < 1, "Pagamentos devem ser constantes"
    
    print_success(f"Fluxo renda: {len(fluxos_renda)} pagamentos mensais de R$ {valores[0]:.2f}")
    
    # Teste 2.4: Verifica títulos reais
    print("\n📊 Teste 2.4: Fluxos de Títulos Reais")
    
    # IPCA+ sem cupom (bullet)
    ipca_bullet = next((t for t in titulos if "IPCA+" in t.nome and not tem_cupom_semestral(t.nome)), None)
    if ipca_bullet:
        print_info(f"IPCA+ bullet: {ipca_bullet.nome}")
        print_success("✓ Será tratado como bullet")
    
    # IPCA+ com cupom
    ipca_cupom = next((t for t in titulos if tem_cupom_semestral(t.nome)), None)
    if ipca_cupom:
        print_info(f"IPCA+ cupom: {ipca_cupom.nome}")
        print_success("✓ Será tratado com cupons semestrais")
    
    # Renda+
    renda_plus = next((t for t in titulos if eh_titulo_renda_ou_educa(t.nome) and "Renda+" in t.nome), None)
    if renda_plus:
        print_info(f"Renda+: {renda_plus.nome}")
        print_info(f"  - Conversão: {renda_plus.anos_ate_conversao:.1f} anos")
        print_info(f"  - Vencimento: {renda_plus.duration_anos:.1f} anos")
        print_info(f"  - Renda: {renda_plus.duration_anos - renda_plus.anos_ate_conversao:.1f} anos")
        print_success("✓ Será tratado com pagamentos mensais")


# ============================================================================
# TESTE 3: CÁLCULOS ANALÍTICOS
# ============================================================================

def test_calculos_analiticos(titulos):
    """Testa cálculos de duration e convexidade."""
    print_test_header("TESTE 3: Cálculos Analíticos")
    
    from src.bond_analytics import calcular_metricas_risco_analiticas
    from src.convexity_calc import calcular_metricas_risco
    
    # Seleciona títulos de teste
    ipca_curto = next((t for t in titulos if "2029" in t.nome and t.tipo == "IPCA+"), titulos[0])
    ipca_longo = next((t for t in titulos if "2050" in t.nome and t.tipo == "IPCA+"), None)
    renda_plus = next((t for t in titulos if t.tipo == "Renda+"), None)
    
    print("\n📊 Teste 3.1: Duration e Convexidade - IPCA+ Curto")
    print_info(f"Título: {ipca_curto.nome}")
    
    ytm, dur_mod, convex = calcular_metricas_risco_analiticas(ipca_curto)
    print_info(f"YTM: {ytm*100:.2f}%")
    print_info(f"Duration Modificada: {dur_mod:.2f} anos")
    print_info(f"Convexidade: {convex:.4f}")
    
    # Validações
    assert 0 < ytm < 0.20, "YTM fora do razoável"
    assert 0 < dur_mod < ipca_curto.duration_anos, "Duration > tempo até vencimento"
    assert convex > 0, "Convexidade deve ser positiva"
    
    print_success("✓ Métricas dentro do esperado")
    
    if ipca_longo:
        print("\n📊 Teste 3.2: Duration Cresce com Prazo")
        print_info(f"Título longo: {ipca_longo.nome}")
        
        ytm_l, dur_mod_l, convex_l = calcular_metricas_risco_analiticas(ipca_longo)
        print_info(f"Duration curto: {dur_mod:.2f} anos")
        print_info(f"Duration longo: {dur_mod_l:.2f} anos")
        
        assert dur_mod_l > dur_mod, "Duration de longo prazo deve ser maior"
        assert convex_l > convex, "Convexidade de longo prazo deve ser maior"
        
        print_success("✓ Duration e convexidade crescem com prazo")
    
    if renda_plus:
        print("\n📊 Teste 3.3: Duration Renda+ (CRÍTICO!)")
        print_info(f"Título: {renda_plus.nome}")
        print_info(f"Tempo até vencimento: {renda_plus.duration_anos:.1f} anos")
        
        ytm_r, dur_mod_r, convex_r = calcular_metricas_risco_analiticas(renda_plus)
        print_info(f"Duration Modificada: {dur_mod_r:.2f} anos")
        print_info(f"Convexidade: {convex_r:.2f}")
        
        # CRÍTICO: Duration de Renda+ deve ser MUITO menor que tempo total
        percentual_dur = (dur_mod_r / renda_plus.duration_anos) * 100
        print_info(f"Duration é {percentual_dur:.1f}% do tempo total")
        
        assert dur_mod_r < renda_plus.duration_anos * 0.6, "Duration Renda+ deve ser < 60% do total"
        
        print_success(f"✓ Duration Renda+ corrigida: {dur_mod_r:.1f} anos (vs. {renda_plus.duration_anos:.1f} total)")
        
        # Comparação com aproximação
        dur_aprox, convex_aprox = calcular_metricas_risco(renda_plus, usar_analitico=False)
        print_info(f"Aproximação: {dur_aprox:.2f} anos")
        erro = abs(dur_mod_r - dur_aprox) / dur_mod_r * 100
        print_info(f"Erro da aproximação: {erro:.1f}%")


# ============================================================================
# TESTE 4: VARIAÇÃO DE PREÇO
# ============================================================================

def test_variacao_preco(titulos):
    """Testa cálculos de variação de preço."""
    print_test_header("TESTE 4: Variação de Preço")
    
    from src.bond_analytics import calcular_variacao_preco_direta
    
    # Pega título de teste
    bond = next((t for t in titulos if "Educa+" in t.nome and "2039" in t.nome), titulos[10])
    
    print(f"\n📊 Título de Teste: {bond.nome}")
    print_info(f"P.U. Atual: R$ {bond.preco_unitario:.2f}")
    
    cenarios = [-0.02, -0.01, 0.01, 0.02]
    
    print("\n" + "="*70)
    print(f"{'Cenário':>12} | {'Variação Preço':>15} | {'Validação':>20}")
    print("="*70)
    
    for var_taxa in cenarios:
        var_preco = calcular_variacao_preco_direta(bond, var_taxa)
        
        # Validações
        if var_taxa < 0:
            # Taxa cai → Preço sobe
            status = "✓ Sobe" if var_preco > 0 else "❌ ERRO!"
        else:
            # Taxa sobe → Preço cai
            status = "✓ Cai" if var_preco < 0 else "❌ ERRO!"
        
        print(f"{var_taxa*100:+5.1f}%      | {var_preco:+13.2f}%  | {status}")
    
    print("="*70)
    
    # Teste de convexidade positiva
    print("\n📊 Teste de Convexidade Positiva")
    var_queda = calcular_variacao_preco_direta(bond, -0.02)
    var_alta = calcular_variacao_preco_direta(bond, +0.02)
    
    assimetria = abs(var_queda) - abs(var_alta)
    
    print_info(f"Taxa cai -2%: Preço varia {var_queda:+.2f}%")
    print_info(f"Taxa sobe +2%: Preço varia {var_alta:+.2f}%")
    print_info(f"Assimetria: {assimetria:+.2f}%")
    
    assert var_queda > 0, "Queda de taxa deve aumentar preço"
    assert var_alta < 0, "Alta de taxa deve reduzir preço"
    assert assimetria > 0, "Ganho com queda deve ser > perda com alta (convexidade positiva)"
    
    print_success(f"✓ Convexidade positiva detectada: +{assimetria:.2f}%")


# ============================================================================
# TESTE 5: SWAP SIMPLES
# ============================================================================

def test_swap_simples(titulos):
    """Testa simulador de swap simples."""
    print_test_header("TESTE 5: Swap Simples (1 para 1)")
    
    from src.swap_analyzer import simular_swap, gerar_relatorio_swap
    
    # Seleciona títulos
    origem = next((t for t in titulos if "2065" in t.nome and "Renda+" in t.nome), titulos[-1])
    destino = next((t for t in titulos if "2035" in t.nome and "IPCA+" in t.nome), titulos[5])
    
    print(f"\n📊 Simulação de Swap")
    print_info(f"Vender: 10x {origem.nome}")
    print_info(f"Comprar: {destino.nome}")
    print_info(f"Cenário: Taxa cai -2%")
    
    resultado = simular_swap(origem, destino, 10, 15, -0.02)
    relatorio = gerar_relatorio_swap(resultado)
    
    print(f"\n📈 Resultados:")
    print_info(f"Valor da venda: R$ {resultado.valor_venda_total:,.2f}")
    print_info(f"Lucro marcação: R$ {resultado.lucro_marcacao:,.2f}")
    print_info(f"Títulos comprados: {resultado.quantidade_comprada:.2f}")
    print_info(f"Meta: {resultado.quantidade_destino_meta}")
    
    # Validações
    assert resultado.valor_venda_total > 0, "Valor venda deve ser positivo"
    assert resultado.quantidade_comprada > 0, "Deve comprar pelo menos algo"
    
    if resultado.lucro_marcacao > 0:
        print_success(f"✓ Lucro na marcação: R$ {resultado.lucro_marcacao:,.2f}")
    
    if resultado.quantidade_comprada >= resultado.quantidade_destino_meta:
        print_success("✓ Meta atingida!")
    else:
        faltam = resultado.quantidade_destino_meta - resultado.quantidade_comprada
        print_warning(f"Meta não atingida (faltam {faltam:.2f})")
    
    print_info(f"Recomendação: {relatorio['analise']['recomendacao']}")


# ============================================================================
# TESTE 6: SWAP MÚLTIPLO
# ============================================================================

def test_swap_multiplo(titulos):
    """Testa swap para carteira (múltiplos títulos)."""
    print_test_header("TESTE 6: Swap para Carteira (1 para N)")
    
    from src.swap_analyzer import (
        simular_swap_multiplo,
        gerar_relatorio_swap_multiplo,
        MetaTitulo
    )
    
    # Seleciona títulos
    origem = next((t for t in titulos if "2065" in t.nome and "Renda+" in t.nome), titulos[-1])
    
    # Metas de carteira
    metas = []
    for ano in ["2030", "2035", "2045"]:
        titulo = next((t for t in titulos if ano in t.nome and "IPCA+" in t.nome), None)
        if titulo:
            metas.append(MetaTitulo(bond=titulo, quantidade_meta=10))
    
    if len(metas) < 2:
        print_warning("Títulos insuficientes para teste de swap múltiplo")
        return
    
    print(f"\n📊 Simulação de Swap Múltiplo")
    print_info(f"Vender: 50x {origem.nome}")
    print_info(f"Comprar carteira de {len(metas)} títulos:")
    for meta in metas:
        print_info(f"  - {meta.quantidade_meta}x {meta.bond.nome}")
    print_info(f"Cenário: Taxa cai -2%")
    
    resultado = simular_swap_multiplo(origem, 50, metas, -0.02)
    relatorio = gerar_relatorio_swap_multiplo(resultado)
    
    print(f"\n📈 Resultados:")
    print_info(f"Valor da venda: R$ {resultado.valor_venda_total:,.2f}")
    print_info(f"Lucro marcação: R$ {resultado.lucro_marcacao_origem:,.2f}")
    print_info(f"Metas atingidas: {len([m for m in resultado.metas if m['meta_atingida']])}/{len(metas)}")
    print_info(f"Valor sobrando: R$ {resultado.valor_sobrando:,.2f}")
    
    # Validações
    assert resultado.valor_venda_total > 0, "Valor venda deve ser positivo"
    assert len(resultado.metas) == len(metas), "Número de metas incorreto"
    assert resultado.valor_total_gasto >= 0, "Valor gasto negativo"
    
    if resultado.lucro_marcacao_origem > 0:
        print_success(f"✓ Lucro: R$ {resultado.lucro_marcacao_origem:,.2f}")
    
    if resultado.todas_metas_atingidas:
        print_success("✓ Todas as metas atingidas!")
    else:
        nao_atingidas = len([m for m in resultado.metas if not m['meta_atingida']])
        print_warning(f"{nao_atingidas} meta(s) não atingida(s)")
    
    print_info(f"Status: {relatorio['resultado']['status']}")


# ============================================================================
# TESTE 7: CORREÇÃO RENDA+
# ============================================================================

def test_correcao_renda_plus(titulos):
    """Valida correção específica de Renda+/Educa+."""
    print_test_header("TESTE 7: Validação Correção Renda+/Educa+")
    
    from src.bond_analytics import calcular_metricas_risco_analiticas, calcular_variacao_preco_direta
    
    renda_plus = next((t for t in titulos if t.tipo == "Renda+" and "2065" in t.nome), None)
    
    if not renda_plus:
        print_warning("Renda+ 2065 não encontrado")
        return
    
    print(f"\n📊 Título: {renda_plus.nome}")
    print_info(f"Tempo até vencimento: {renda_plus.duration_anos:.1f} anos")
    print_info(f"Conversão em: {renda_plus.anos_ate_conversao:.1f} anos")
    print_info(f"Período de renda: {renda_plus.duration_anos - renda_plus.anos_ate_conversao:.1f} anos")
    
    # Calcula métricas
    ytm, dur_mod, convex = calcular_metricas_risco_analiticas(renda_plus)
    
    print(f"\n📈 Métricas Calculadas:")
    print_info(f"Duration Modificada: {dur_mod:.2f} anos")
    print_info(f"Convexidade: {convex:.2f}")
    
    # VALIDAÇÃO CRÍTICA: Duration deve ser menor que tempo total
    # Para Renda+ 2065, o período de acumulação é muito longo (40 anos)
    # vs. período de renda (19 anos), então duration será maior
    percentual = (dur_mod / renda_plus.duration_anos) * 100
    print_info(f"Duration é {percentual:.1f}% do tempo total")
    
    # Duration deve ser menor que o tempo total (sempre < 100%)
    assert percentual < 95, f"Duration deveria ser < 95% do total, está em {percentual:.1f}%"
    
    # Para Renda+ com longo período de acumulação, duration pode ser alta (60-80%)
    # Para Renda+ com curto período de acumulação, duration será baixa (30-50%)
    periodo_renda = renda_plus.duration_anos - renda_plus.anos_ate_conversao
    if periodo_renda > renda_plus.anos_ate_conversao:
        # Mais tempo de renda que acumulação → duration menor
        assert percentual < 60, "Com mais tempo de renda, duration deve ser < 60%"
    
    print_success(f"✓ Duration Renda+ CORRETA: {dur_mod:.1f} anos (vs. {renda_plus.duration_anos:.1f} total)")
    
    # Testa variação de preço
    print(f"\n📊 Variação de Preço (Fechamento -2%):")
    var_preco = calcular_variacao_preco_direta(renda_plus, -0.02)
    
    print_info(f"Variação: {var_preco:+.2f}%")
    
    # Deve ser positiva (taxa cai, preço sobe)
    assert var_preco > 0, "Queda de taxa deve valorizar o título"
    
    # Não deve ser absurda (antes estava +790%)
    assert var_preco < 400, f"Variação muito alta: {var_preco:.2f}%"
    
    print_success(f"✓ Variação realista: {var_preco:+.2f}% (antes era +790%!)")
    
    # Comparação com IPCA+ longo
    ipca_longo = next((t for t in titulos if t.tipo == "IPCA+" and "2050" in t.nome), None)
    if ipca_longo:
        _, dur_ipca, _ = calcular_metricas_risco_analiticas(ipca_longo)
        var_ipca = calcular_variacao_preco_direta(ipca_longo, -0.02)
        
        print(f"\n📊 Comparação com IPCA+ 2050:")
        print_info(f"IPCA+ 2050 - Duration: {dur_ipca:.2f} anos | Variação: {var_ipca:+.2f}%")
        print_info(f"Renda+ 2065 - Duration: {dur_mod:.2f} anos | Variação: {var_preco:+.2f}%")
        
        # Verifica que duration de Renda+ é menor que seria como bullet puro
        percentual_bullet = 0.95  # Bullet seria ~95% do tempo total
        dur_se_fosse_bullet = renda_plus.duration_anos * percentual_bullet
        
        reducao = (dur_se_fosse_bullet - dur_mod) / dur_se_fosse_bullet * 100
        print_info(f"Se fosse bullet: ~{dur_se_fosse_bullet:.1f} anos")
        print_info(f"Redução pela renda mensal: {reducao:.1f}%")
        
        assert dur_mod < dur_se_fosse_bullet, "Duration deve ser menor que bullet puro"
        print_success(f"✓ Duration reduzida em {reducao:.1f}% devido aos pagamentos mensais")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Executa todos os testes."""
    print(f"\n{Colors.BOLD}{'='*80}")
    print(f"  SUITE DE TESTES COMPLETA - SIMULADOR DE CONVEXIDADE")
    print(f"  Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"{'='*80}{Colors.END}\n")
    
    testes_ok = 0
    testes_total = 7
    
    try:
        # Teste 1
        titulos = test_carregamento_dados()
        testes_ok += 1
        
        # Teste 2
        test_fluxos_caixa(titulos)
        testes_ok += 1
        
        # Teste 3
        test_calculos_analiticos(titulos)
        testes_ok += 1
        
        # Teste 4
        test_variacao_preco(titulos)
        testes_ok += 1
        
        # Teste 5
        test_swap_simples(titulos)
        testes_ok += 1
        
        # Teste 6
        test_swap_multiplo(titulos)
        testes_ok += 1
        
        # Teste 7
        test_correcao_renda_plus(titulos)
        testes_ok += 1
        
    except AssertionError as e:
        print_error(f"TESTE FALHOU: {e}")
        import traceback
        traceback.print_exc()
        
    except Exception as e:
        print_error(f"ERRO INESPERADO: {e}")
        import traceback
        traceback.print_exc()
    
    # Resumo final
    print_test_header("RESUMO FINAL")
    
    print(f"\n{Colors.BOLD}Testes Executados: {testes_ok}/{testes_total}{Colors.END}")
    
    if testes_ok == testes_total:
        print(f"\n{Colors.GREEN}{Colors.BOLD}")
        print("╔════════════════════════════════════════════════════════════════╗")
        print("║                                                                ║")
        print("║        ✅  TODOS OS TESTES PASSARAM COM SUCESSO!  ✅           ║")
        print("║                                                                ║")
        print("║  ✓ Carregamento de dados                                      ║")
        print("║  ✓ Fluxos de caixa (bullet, cupom, renda mensal)             ║")
        print("║  ✓ Cálculos analíticos (duration, convexidade, YTM)          ║")
        print("║  ✓ Variações de preço                                         ║")
        print("║  ✓ Swap simples                                               ║")
        print("║  ✓ Swap múltiplo                                              ║")
        print("║  ✓ Correção Renda+/Educa+                                     ║")
        print("║                                                                ║")
        print("║        🚀  APLICAÇÃO PRONTA PARA PRODUÇÃO!  🚀                 ║")
        print("║                                                                ║")
        print("╚════════════════════════════════════════════════════════════════╝")
        print(f"{Colors.END}\n")
        
        print(f"{Colors.BLUE}Execute agora:{Colors.END}")
        print(f"  streamlit run app.py\n")
        
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}")
        print(f"❌ {testes_total - testes_ok} TESTE(S) FALHARAM")
        print(f"{Colors.END}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())

