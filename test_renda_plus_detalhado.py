"""Teste detalhado de Duration e Convexidade para Renda+ e Educa+.

Valida se os pagamentos mensais estão sendo considerados corretamente.
"""

import sys
from datetime import datetime

def print_header(texto):
    print(f"\n{'='*80}")
    print(f"  {texto}")
    print(f"{'='*80}\n")

def main():
    from src.data_loader import carregar_titulos
    from src.bond_analytics import calcular_metricas_risco_analiticas, gerar_fluxo_caixa_titulo
    from src.bond_pricing import gerar_fluxo_caixa_renda_mensal
    
    print_header("ANÁLISE DETALHADA: RENDA+ E EDUCA+")
    
    titulos = carregar_titulos()
    
    # Seleciona alguns títulos Renda+ e Educa+
    renda_2030 = next((t for t in titulos if "2030" in t.nome and "Renda+" in t.nome), None)
    renda_2065 = next((t for t in titulos if "2065" in t.nome and "Renda+" in t.nome), None)
    educa_2026 = next((t for t in titulos if "2026" in t.nome and "Educa+" in t.nome), None)
    educa_2043 = next((t for t in titulos if "2043" in t.nome and "Educa+" in t.nome), None)
    
    titulos_teste = [
        ("Renda+ 2030 (curto prazo)", renda_2030),
        ("Renda+ 2065 (longo prazo)", renda_2065),
        ("Educa+ 2026 (curto prazo)", educa_2026),
        ("Educa+ 2043 (longo prazo)", educa_2043)
    ]
    
    for nome, bond in titulos_teste:
        if not bond:
            continue
            
        print_header(f"{nome}: {bond.nome}")
        
        # Informações básicas
        print("📅 DATAS:")
        print(f"  Hoje: {datetime.now().strftime('%d/%m/%Y')}")
        print(f"  Conversão: {bond.data_conversao.strftime('%d/%m/%Y')} ({bond.anos_ate_conversao:.2f} anos)")
        print(f"  Vencimento: {bond.vencimento.strftime('%d/%m/%Y')} ({bond.duration_anos:.2f} anos)")
        print(f"  Período de renda: {bond.duration_anos - bond.anos_ate_conversao:.2f} anos")
        
        # Preço
        print(f"\n💰 PREÇO:")
        print(f"  P.U. Atual: R$ {bond.preco_unitario:.2f}")
        print(f"  Taxa contratual: IPCA + {bond.taxa_base:.2f}%")
        
        # Gera fluxo de caixa
        print(f"\n📊 FLUXO DE CAIXA:")
        
        # Taxa contratual para gerar fluxos
        ipca_proj = 0.045
        taxa_contratual = (1 + ipca_proj) * (1 + bond.taxa_base/100) - 1
        
        fluxos = gerar_fluxo_caixa_renda_mensal(
            1000.0,
            taxa_contratual,
            bond.anos_ate_conversao,
            bond.duration_anos
        )
        
        print(f"  Total de pagamentos: {len(fluxos)}")
        
        if len(fluxos) > 0:
            print(f"  Primeiro pagamento:")
            print(f"    - Tempo: {fluxos[0][0]:.2f} anos")
            print(f"    - Valor: R$ {fluxos[0][1]:.2f}")
            
            print(f"  Último pagamento:")
            print(f"    - Tempo: {fluxos[-1][0]:.2f} anos")
            print(f"    - Valor: R$ {fluxos[-1][1]:.2f}")
            
            # Verifica se pagamentos são constantes
            valores = [f[1] for f in fluxos]
            valor_medio = sum(valores) / len(valores)
            desvio_max = max(abs(v - valor_medio) for v in valores)
            
            print(f"  Pagamento médio: R$ {valor_medio:.2f}")
            print(f"  Desvio máximo: R$ {desvio_max:.4f}")
            
            # Total recebido
            total_recebido = sum(v for _, v in fluxos)
            print(f"  Total a receber (VN): R$ {total_recebido:.2f}")
            
            # Distribuição temporal
            tempos = [f[0] for f in fluxos]
            tempo_medio_ponderado = sum(t * v for t, v in fluxos) / total_recebido
            print(f"  Tempo médio ponderado (aprox): {tempo_medio_ponderado:.2f} anos")
        
        # Métricas analíticas
        print(f"\n📈 MÉTRICAS ANALÍTICAS:")
        
        try:
            from src.bond_analytics import calcular_duration_macaulay
            
            ytm, dur_mod, convex = calcular_metricas_risco_analiticas(bond)
            dur_macaulay = calcular_duration_macaulay(bond, ytm)
            
            print(f"  YTM implícito: {ytm*100:.4f}%")
            print(f"  Duration Macaulay: {dur_macaulay:.2f} anos")
            print(f"  Duration Modificada: {dur_mod:.2f} anos")
            print(f"  Convexidade: {convex:.2f}")
            
            # Comparações
            print(f"\n🔍 ANÁLISE:")
            
            # Duration vs. tempo total
            percentual_dur = (dur_macaulay / bond.duration_anos) * 100
            print(f"  Duration Macaulay é {percentual_dur:.1f}% do tempo até vencimento")
            
            # Comparação com bullet equivalente
            dur_bullet_equiv = bond.duration_anos * 0.95
            reducao = (dur_bullet_equiv - dur_macaulay) / dur_bullet_equiv * 100
            print(f"  Se fosse bullet: ~{dur_bullet_equiv:.1f} anos")
            print(f"  Redução pela renda mensal: {reducao:.1f}%")
            
            # Período dominante
            tempo_medio_fluxos = tempo_medio_ponderado if len(fluxos) > 0 else 0
            print(f"  Tempo médio dos fluxos (VN): {tempo_medio_fluxos:.1f} anos")
            print(f"  Duration Macaulay (PV): {dur_macaulay:.1f} anos")
            
            # Para Renda+/Educa+, espera-se que duration seja menor que tempo médio
            # porque os primeiros pagamentos têm mais peso (maior PV)
            if tempo_medio_fluxos > 0:
                if dur_macaulay < tempo_medio_fluxos:
                    print(f"  ✅ Duration < Tempo médio (correto, primeiros fluxos pesam mais)")
                else:
                    print(f"  ⚠️  Duration >= Tempo médio (verificar cálculo)")
            
            # Validação: Duration deve ser significativamente menor que tempo total
            # devido aos pagamentos mensais
            periodo_renda = bond.duration_anos - bond.anos_ate_conversao
            periodo_acum = bond.anos_ate_conversao
            
            if periodo_renda > periodo_acum * 0.5:
                # Período de renda é significativo
                if percentual_dur < 75:
                    print(f"  ✅ Duration reduzida significativamente (< 75% do total)")
                else:
                    print(f"  ⚠️  Duration muito alta para título com renda mensal")
            else:
                # Período de acumulação domina
                if percentual_dur < 85:
                    print(f"  ✅ Duration adequada (período de acumulação dominante)")
                else:
                    print(f"  ⚠️  Duration muito alta mesmo com acumulação longa")
            
            # Sensibilidade
            print(f"\n📊 SENSIBILIDADE:")
            print(f"  Variação de preço para Δy = -1%: {-dur_mod * (-0.01) * 100:.2f}%")
            print(f"  Variação de preço para Δy = +1%: {-dur_mod * (0.01) * 100:.2f}%")
            print(f"  Efeito convexidade (1%): {0.5 * convex * (0.01)**2 * 100:.2f}%")
            
        except Exception as e:
            print(f"  ❌ ERRO ao calcular métricas: {e}")
            import traceback
            traceback.print_exc()
    
    # Comparação com IPCA+ bullet
    print_header("COMPARAÇÃO: RENDA+ vs. IPCA+ BULLET")
    
    ipca_2029 = next((t for t in titulos if "2029" in t.nome and t.tipo == "IPCA+" and "Semestrais" not in t.nome), None)
    ipca_2050 = next((t for t in titulos if "2050" in t.nome and t.tipo == "IPCA+"), None)
    
    comparacoes = [
        ("Curto prazo", renda_2030, ipca_2029),
        ("Longo prazo", renda_2065, ipca_2050)
    ]
    
    for tipo, renda, ipca in comparacoes:
        if not renda or not ipca:
            continue
        
        print(f"\n{tipo}:")
        from src.bond_analytics import calcular_duration_macaulay
        
        print(f"  {renda.nome}:")
        print(f"    Tempo: {renda.duration_anos:.1f} anos")
        
        ytm_r, dur_mod_r, conv_r = calcular_metricas_risco_analiticas(renda)
        dur_mac_r = calcular_duration_macaulay(renda, ytm_r)
        print(f"    Duration Macaulay: {dur_mac_r:.2f} anos")
        print(f"    Duration Modificada: {dur_mod_r:.2f} anos")
        print(f"    Convexidade: {conv_r:.2f}")
        
        print(f"\n  {ipca.nome}:")
        print(f"    Tempo: {ipca.duration_anos:.1f} anos")
        
        ytm_i, dur_mod_i, conv_i = calcular_metricas_risco_analiticas(ipca)
        dur_mac_i = calcular_duration_macaulay(ipca, ytm_i)
        print(f"    Duration Macaulay: {dur_mac_i:.2f} anos")
        print(f"    Duration Modificada: {dur_mod_i:.2f} anos")
        print(f"    Convexidade: {conv_i:.2f}")
        
        print(f"\n  Relação Renda+ / IPCA+:")
        print(f"    Tempo: {renda.duration_anos / ipca.duration_anos:.2f}x")
        print(f"    Duration: {dur_mac_r / dur_mac_i:.2f}x")
        print(f"    Convexidade: {conv_r / conv_i:.2f}x")
        
        # Para Renda+, duration deveria crescer menos que linearmente com o tempo
        # porque os pagamentos mensais reduzem a duration
        if dur_mac_r / dur_mac_i < renda.duration_anos / ipca.duration_anos:
            print(f"    ✅ Duration de Renda+ cresce menos que proporcionalmente")
        else:
            print(f"    ⚠️  Duration de Renda+ não está sendo reduzida adequadamente")

if __name__ == "__main__":
    main()

