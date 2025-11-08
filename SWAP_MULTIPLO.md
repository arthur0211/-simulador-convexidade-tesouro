# 🎯 Swap para Carteira (Múltiplos Títulos)

## Funcionalidade Implementada

### O que é?

Permite simular a **venda de um título para comprar múltiplos títulos diferentes** (montagem de carteira diversificada).

### Caso de Uso Típico:

**Exemplo prático:**
```
Cenário: Fechamento da curva (taxas caem -2%)

VENDER:
- 50x Tesouro Renda+ 2065 (título longo)

COMPRAR (Carteira Desejada):
- 15x Tesouro IPCA+ 2030 (curto prazo)
- 10x Tesouro IPCA+ 2035 (médio prazo)
- 5x  Tesouro IPCA+ 2045 (longo prazo)

RESULTADO:
✅ Lucro na marcação: R$ XX.XXX
✅ Todas as metas atingidas
✅ Carteira diversificada montada
💰 Sobrou: R$ X.XXX
```

---

## 🚀 Como Usar

### 1. Na Interface Streamlit

1. **Abra a aplicação:**
   ```bash
   streamlit run app.py
   ```

2. **Navegue até:** "🎯 2.2. Swap para Carteira (Múltiplos Títulos)"

3. **Configure a venda:**
   - Selecione o título que você possui (ex: Renda+ 2065)
   - Informe a quantidade (ex: 50 títulos)

4. **Configure o cenário:**
   - Defina a variação esperada na taxa (ex: -2% para fechamento da curva)

5. **Defina sua carteira desejada:**
   - Escolha quantos títulos diferentes quer comprar (1-10)
   - Para cada título:
     - Selecione qual título (ex: IPCA+ 2030)
     - Informe a quantidade desejada (ex: 15)

6. **Clique em "🔄 Simular Swap para Carteira"**

7. **Analise os resultados:**
   - Valor obtido na venda
   - Lucro/prejuízo da marcação
   - Quais metas foram atingidas
   - Quanto sobrou de recursos
   - Recomendação automática

---

## 📊 Análise dos Resultados

### Métricas Principais:

1. **Valor da Venda:**
   - Total obtido vendendo os títulos origem

2. **Lucro na Marcação:**
   - Ganho/perda devido à variação de preços
   - Taxa de retorno percentual

3. **Metas Atingidas:**
   - Quantas das metas conseguiu atingir
   - Status: ✅ Atingida / ❌ Não atingida

4. **Valor Sobrando:**
   - Recursos não utilizados após todas as compras

### Tabela Detalhada:

Para cada título da carteira, mostra:
- Quantidade meta vs. quantidade comprada
- P.U. após marcação
- Custo total
- Status (se atingiu a meta)

### Recomendações Automáticas:

- **EXCELENTE:** Todas as metas atingidas com lucro
- **BOM:** Todas as metas atingidas
- **PARCIAL:** Há lucro mas nem todas as metas foram atingidas
- **INSUFICIENTE:** Metas não atingidas e sem lucro

---

## 💡 Estratégias Recomendadas

### 1. Fechamento da Curva (Taxas Caem)

**Cenário:** Expectativa de queda nas taxas de juros

**Estratégia:**
```
VENDER: Título longo (ex: Renda+ 2065, IPCA+ 2055)
COMPRAR: Carteira escalonada (2030, 2035, 2045)

VANTAGEM:
- Títulos longos se valorizam MAIS em quedas de taxa
- Lucro maior na marcação
- Recursos para montar carteira diversificada
```

### 2. Rebalanceamento de Carteira

**Cenário:** Ajustar duration da carteira

**Estratégia:**
```
VENDER: Excesso em um vencimento
COMPRAR: Múltiplos vencimentos para escalonar

VANTAGEM:
- Diversificação de prazos
- Redução de risco de concentração
- Melhor gestão de liquidez
```

### 3. Aproveitamento de Oportunidades

**Cenário:** Alguns títulos estão mais descontados

**Estratégia:**
```
VENDER: Título que se valorizou muito
COMPRAR: Múltiplos títulos descontados

VANTAGEM:
- Realiza lucro
- Aproveita preços atrativos
- Monta carteira otimizada
```

---

## 🔧 Funcionalidades Técnicas

### Backend (`src/swap_analyzer.py`)

#### Novas Classes:

**`MetaTitulo`**
```python
@dataclass
class MetaTitulo:
    bond: Bond
    quantidade_meta: int
```

**`ResultadoSwapMultiplo`**
```python
@dataclass
class ResultadoSwapMultiplo:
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
```

#### Novas Funções:

**`simular_swap_multiplo()`**
- Simula venda de um título para comprar múltiplos
- Verifica quais metas são atingidas
- Calcula sobras e totalizadores

**`calcular_quantidade_origem_necessaria_multiplo()`**
- Calcula quantos títulos origem são necessários
- Para atingir todas as metas definidas

**`gerar_relatorio_swap_multiplo()`**
- Gera relatório formatado
- Recomendações automáticas
- Métricas consolidadas

---

## 📈 Exemplo Completo

### Situação Inicial:
- Você possui: **50x Tesouro Renda+ 2065**
- P.U. atual: R$ 182,16
- Investimento total: R$ 9.108,00

### Objetivo:
Montar carteira diversificada:
- 15x IPCA+ 2030 (curto prazo - proteção)
- 10x IPCA+ 2035 (médio prazo - equilíbrio)
- 5x IPCA+ 2045 (longo prazo - crescimento)

### Cenário: Fechamento -2%

**Marcação a Mercado:**
- Renda+ 2065: R$ 182,16 → R$ 537,94 (+195%)
- IPCA+ 2030: R$ 3.057,59 → R$ 3.170,89 (+3.7%)
- IPCA+ 2035: R$ 1.968,87 → R$ 2.112,70 (+7.3%)
- IPCA+ 2045: R$ 1.182,07 → R$ 1.364,15 (+15.4%)

**Simulação:**

1. **Venda:**
   - 50x Renda+ 2065 @ R$ 537,94 = **R$ 26.897,00**
   - Lucro: **R$ 17.789,00** (+195%)

2. **Compras:**
   - 15x IPCA+ 2030 @ R$ 3.170,89 = R$ 47.563,35 ❌ (só consegue 8.48x)
   - 10x IPCA+ 2035 @ R$ 2.112,70 = R$ 21.127,00 (já sem recursos)
   - 5x IPCA+ 2045 @ R$ 1.364,15 = R$ 6.820,75 (já sem recursos)

3. **Resultado:**
   - ❌ **Metas não atingidas** (recursos insuficientes)
   - 💡 **Solução:** Aumentar quantidade origem ou ajustar metas

**Ajuste - Simulação 2:**

Se vender **100x Renda+ 2065** em vez de 50x:
- Valor venda: **R$ 53.794,00**
- ✅ Consegue comprar TODA a carteira desejada
- 💰 Sobra: R$ 2.283,00

---

## ⚙️ Parâmetros Avançados

### Projeções Econômicas (Sidebar):
- **IPCA Projetado:** 4.5% (ajustável)
- **Selic Projetada:** 11.75% (ajustável)

### Range de Variação de Taxa:
- Mínimo: -4% (queda acentuada)
- Máximo: +4% (alta acentuada)
- Padrão: -2% (fechamento moderado)

### Limites:
- **Mínimo:** 1 título na carteira
- **Máximo:** 10 títulos diferentes
- **Quantidade:** Sem limite por título

---

## 🎯 Dicas de Uso

### ✅ FAÇA:
- Simule múltiplos cenários de taxa
- Compare com swap simples (1 para 1)
- Verifique se tem quantidade suficiente
- Analise o valor sobrando
- Use títulos de diferentes prazos

### ❌ EVITE:
- Metas irrealistas para a quantidade que possui
- Concentrar toda carteira em um único prazo
- Ignorar custos de transação reais
- Desconsiderar liquidez dos títulos

### 💡 BOAS PRÁTICAS:
1. **Escalonamento:** Use 3-5 vencimentos diferentes
2. **Proporção:** Mais peso em títulos de médio prazo
3. **Flexibilidade:** Deixe margem para ajustes
4. **Realismo:** Considere custos e impostos reais

---

## 📚 Documentação Técnica

### Código-Fonte:
- **Backend:** `src/swap_analyzer.py` (linhas 331-603)
- **Frontend:** `app.py` (linhas 491-755)

### Dependências:
- Streamlit
- Pandas
- Módulos internos: `bond_pricing`, `data_loader`

### Testes:
Execute a aplicação e teste com diferentes cenários:
```bash
streamlit run app.py
```

---

## 🔮 Melhorias Futuras (Roadmap)

### Curto Prazo:
- [ ] Exportar simulação para Excel
- [ ] Salvar simulações favoritas
- [ ] Gráfico de composição da carteira

### Médio Prazo:
- [ ] Otimização automática de carteira
- [ ] Sugestões de alocação ótima
- [ ] Análise de risco da carteira resultante

### Longo Prazo:
- [ ] Integração com APIs do Tesouro Direto
- [ ] Backtesting de estratégias
- [ ] Alertas de oportunidades

---

## ⚠️ Avisos Importantes

1. **Fins Educacionais:** Este simulador é para análise e planejamento
2. **Não é Recomendação:** Não constitui recomendação de investimento
3. **Custos Reais:** Simulação não inclui:
   - Taxa da corretora
   - IOF (se aplicável)
   - Spread bid-ask
   - Custos de custódia
4. **Liquidez:** Verifique disponibilidade real dos títulos
5. **Tributação:** IR sobre ganhos de capital não está incluído

---

## 🤝 Contribuições

Sugestões de melhorias são bem-vindas!

**Ideias implementadas:**
- ✅ Swap simples (1 para 1)
- ✅ Swap múltiplo (1 para N)

**Próximas ideias:**
- Swap múltiplo em ambas pontas (N para M)
- Otimização automática de alocação
- Análise de efficient frontier

---

**Desenvolvido com:** Python 🐍 | Streamlit 🎈 | Pandas 🐼

**Versão:** 2.1 - Swap Múltiplo  
**Data:** 08/11/2024

