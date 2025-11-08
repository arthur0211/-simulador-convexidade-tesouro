# 📈 Simulador de Convexidade - Tesouro Direto

Aplicação web **profissional** para análise de marcação a mercado e estratégias de swap entre títulos do Tesouro Direto.

**✅ Versão 2.2 - Correção Renda+/Educa+ e Testes Completos**
- Implementação completa das fórmulas de Fabozzi (2012) e Hull (2018)
- Yield to Maturity (YTM) calculado numericamente (Brent)
- Duration e Convexidade com precisão analítica
- **Fluxos de caixa corretos** para Renda+/Educa+ (pagamentos mensais)
- **Suite completa de testes** (7/7 passando)
- Validado contra casos teóricos e dados reais

## 🎯 Funcionalidades

### 1. Análise de Convexidade Comparativa
- **Gráficos interativos** mostrando curvas de sensibilidade de múltiplos títulos
- **Tabela de métricas** com Duration Modificada, Convexidade e sensibilidades para diferentes cenários
- **Comparação visual** da relação Duration vs Convexidade
- **Filtros flexíveis** por tipo de título (IPCA+, Prefixado, Selic, Renda+, Educa+)

### 2. Simulador de Estratégia de Swap

#### 2.1. Swap Simples (1 para 1)
- **Simule operações de troca** entre dois títulos
- **Análise completa** de:
  - Valor obtido na venda após marcação a mercado
  - Quantidade de títulos que pode ser comprada
  - Lucro/prejuízo da operação
  - Se a meta de quantidade é atingida
- **Recomendação automática** baseada em viabilidade e lucratividade

#### 2.2. ⭐ Swap para Carteira (1 para N) - NOVO!
- **Venda um título e compre múltiplos** (montagem de carteira)
- **Exemplo:** Vender Renda+ 2065 e comprar IPCA+ 2030, 2035 e 2045
- **Análise por título:**
  - Quais metas foram atingidas
  - Quanto conseguiu comprar de cada
  - Status individual e consolidado
- **Totalizadores:**
  - Valor total gasto
  - Valor sobrando
  - Percentual de recursos utilizados
- **Dica automática:** Informa quantos títulos origem são necessários para atingir todas as metas

### 3. Insights Automáticos
- **Ranking de convexidade**: títulos com maior assimetria de retornos
- **Melhores oportunidades**: títulos mais vantajosos para cada cenário de taxa
- **Análises detalhadas** e alertas sobre características dos títulos

## ✅ Testes

A aplicação possui uma **suite completa de testes** que valida todas as funcionalidades:

```bash
py test_aplicacao_completa.py
```

**Cobertura de testes (7/7 ✅):**
1. ✅ Carregamento e parsing de dados (37 títulos, 5 tipos)
2. ✅ Fluxos de caixa (bullet, cupom semestral, renda mensal)
3. ✅ Cálculos analíticos (YTM, duration, convexidade)
4. ✅ Variações de preço e convexidade positiva
5. ✅ Swap simples (1 para 1)
6. ✅ Swap múltiplo (1 para N)
7. ✅ Validação da correção Renda+/Educa+

**Resultado dos últimos testes:**
```
✅ TODOS OS TESTES PASSARAM COM SUCESSO!
🚀 APLICAÇÃO PRONTA PARA PRODUÇÃO!
```

📄 **Relatório detalhado:** `RELATORIO_TESTES_COMPLETOS.md`

## 🚀 Como Usar

### Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)

### Instalação

1. **Clone ou baixe** este repositório

2. **Instale as dependências**:
```bash
pip install -r requirements.txt
```

### Executando a Aplicação

1. **Execute o Streamlit**:
```bash
streamlit run app.py
```

2. **Acesse no navegador**: A aplicação abrirá automaticamente em `http://localhost:8501`

## 📊 Estrutura do Projeto

```
Simulador de convexidade/
├── app.py                           # Interface Streamlit principal
├── src/
│   ├── __init__.py
│   ├── data_loader.py               # Parser do CSV e carregamento de dados
│   ├── bond_pricing.py              # Cálculos de precificação
│   ├── bond_analytics.py            # ⭐ NOVO: Cálculos analíticos precisos
│   ├── convexity_calc.py            # Duration e convexidade
│   ├── market_simulator.py          # Marcação a mercado
│   └── swap_analyzer.py             # Análise de troca entre títulos
├── utils/
│   ├── __init__.py
│   └── formatters.py                # Formatação de valores BRL
├── rendimento-investir.csv          # Dados dos títulos
├── requirements.txt                 # Dependências (inclui scipy)
├── README.md                        # Este arquivo
├── REVISAO_TECNICA_CALCULOS.md      # ⭐ Análise técnica detalhada
├── CORRECOES_IMPLEMENTADAS.md       # ⭐ Resumo das correções
└── SWAP_MULTIPLO.md                 # ⭐ NOVO: Guia de Swap para Carteira
```

## 📈 Conceitos Implementados

### Duration Modificada
Mede a sensibilidade do preço do título a variações na taxa de juros:
- **Interpretação**: Para 1% de variação na taxa, o preço varia aproximadamente Duration_Mod%
- **Exemplo**: Duration Modificada de 10 anos → variação de -2% na taxa = ~20% de alta no preço

### Convexidade
Captura a curvatura da relação preço-taxa:
- **Efeito**: Ganhos com queda de taxa > perdas com alta de taxa (mesma magnitude)
- **Assimetria positiva**: Característica desejável para investidores
- **Exemplo**: Com convexidade, -2% de taxa pode resultar em +25% no preço, mas +2% resulta em apenas -18%

### Marcação a Mercado
Impacto de variações nas taxas de mercado sobre o preço dos títulos:
- **Relação inversa**: Taxa ↓ → Preço ↑ (e vice-versa)
- **Maior em títulos longos**: Títulos com vencimentos mais distantes são mais sensíveis
- **Menor em Tesouro Selic**: Reajusta constantemente, baixa sensibilidade

## 🔧 Metodologia

### ⭐ Modo Analítico (Padrão - Recomendado)

**Precificação:**
- Fluxo de caixa descontado: `P = Σ[CF_t / (1 + y)^t]`
- **YTM implícito** calculado numericamente (método de Brent)
- Distinção entre taxa contratual e taxa de mercado
- Cupons semestrais modelados corretamente

**Duration:**
- **Macaulay Duration**: `D_mac = Σ[t × PV(CF_t)] / P`
- **Modified Duration**: `D_mod = D_mac / (1 + y/m)`
- Cálculo analítico baseado em todos os fluxos de caixa

**Convexidade:**
- Fórmula analítica: `C = Σ[t² × PV(CF_t)] / [P × (1 + y)²]`
- Sempre positiva para títulos convencionais
- Captura assimetria de retornos

**Variação de Preço:**
- **Método Direto** (padrão): Precificação completa com taxa alterada
- **Taylor de 2ª ordem**: `ΔP/P ≈ -D_mod × Δy + 0.5 × C × (Δy)²`
- Precisão: ±0.5% para variações de até ±4%

### Modo Aproximado (Educacional)

Usa aproximações simplificadas:
- Duration ≈ Tempo × fator_ajuste (0.75 para cupom, 0.95 para bullet)
- Convexidade ≈ Duration² × 0.5
- Erro típico: 10-30% para títulos longos
- **Apenas para fins educacionais e comparação**

## 📝 Dados de Entrada

O arquivo `rendimento-investir.csv` deve conter:
- Título
- Rendimento anual do título
- Investimento mínimo
- Preço unitário de investimento
- Vencimento do Título

### Atualizando os Dados

Para usar dados atualizados:
1. Acesse o site do [Tesouro Direto](https://www.tesourodireto.com.br/titulos/precos-e-taxas.htm)
2. Exporte os dados no formato CSV
3. Substitua o arquivo `rendimento-investir.csv`
4. Mantenha o formato com separador `;` (ponto e vírgula)

## ⚙️ Configurações

### Parâmetros Econômicos (Sidebar)
- **IPCA Projetado**: Ajuste conforme expectativas (padrão: 4.5%)
- **Selic Projetada**: Ajuste conforme expectativas (padrão: 11.75%)

### Range de Simulação
- **Padrão**: -4% a +4% em steps de 0.5%
- **Customizável** via sliders na interface

## 🎓 Casos de Uso

### 1. Análise de Risco
- Compare sensibilidades entre diferentes vencimentos
- Identifique títulos mais adequados para seu perfil de risco
- Entenda o impacto de cenários de taxa no seu portfólio

### 2. Estratégia de Trading
- Identifique oportunidades de ganho com marcação a mercado
- Simule swaps entre títulos para atingir metas
- **Novo:** Monte carteiras diversificadas vendendo um título longo
- Avalie viabilidade de operações antes de executar
- **Exemplo real:** Vender Renda+ 2065 no fechamento da curva e comprar IPCA+ 2030, 2035 e 2045

### 3. Educação Financeira
- Visualize conceitos de duration e convexidade
- Entenda relação entre prazo e risco de taxa
- Compare características de diferentes tipos de título

## ⚠️ Avisos Importantes

1. **Fins Educacionais e Profissionais**: Este simulador usa cálculos de nível institucional
2. **Não é Recomendação**: Não constitui recomendação de investimento
3. **Consulte Profissional**: Sempre consulte um profissional certificado (CFP®, CGA) antes de investir
4. **Precisão**: Modo analítico usa fórmulas teóricas corretas, mas resultados podem variar por:
   - Projeções de IPCA e Selic
   - Liquidez de mercado
   - Custos operacionais e tributação
5. **Dados Desatualizados**: Certifique-se de usar dados atualizados do Tesouro Direto

## 🎯 Validação

Os cálculos foram validados contra:
- ✅ Casos teóricos conhecidos (bullet zero-coupon)
- ✅ Propriedades matemáticas (convexidade sempre positiva)
- ✅ Relações esperadas (duration cresce com prazo)
- ✅ Assimetria de ganhos (ganho com queda > perda com alta)

**Erro típico:** <1% para variações de ±2% em títulos de médio prazo.

Veja `CORRECOES_IMPLEMENTADAS.md` para testes detalhados.

## 📚 Referências

### Fontes de Dados:
- [Tesouro Direto](https://www.tesourodireto.com.br/) - Preços e taxas oficiais

### Fundamentação Teórica:
1. **Macaulay, F. R. (1938).** *Some Theoretical Problems Suggested by the Movements of Interest Rates, Bond Yields and Stock Prices in the United States since 1856*
2. **Fabozzi, F. J. (2012).** *Bond Markets, Analysis, and Strategies*, 8th Edition
3. **Hull, J. C. (2018).** *Options, Futures, and Other Derivatives*, 10th Edition
4. **Bodie, Z., Kane, A., & Marcus, A. J. (2014).** *Investments*, 10th Edition

### Inspiração Visual:
- Post do LinkedIn de **Rodrigo Sgavioli, CFP®** - Visualização de convexidade

## 🤝 Contribuições

Sugestões e melhorias são bem-vindas! Este é um projeto educacional open-source.

## 📄 Licença

MIT License - Uso livre para fins educacionais e não-comerciais.

---

**Desenvolvido com**: Python 🐍 | Streamlit 🎈 | Plotly 📊 | Pandas 🐼

**Disclaimer**: Os resultados são aproximações. Valores reais podem variar conforme condições de mercado, tributação, custos operacionais e outras variáveis não consideradas neste modelo simplificado.

