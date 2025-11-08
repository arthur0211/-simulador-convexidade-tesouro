# 🚀 Início Rápido - Simulador de Convexidade

## Executar a Aplicação

### Opção 1: Comando Direto
```bash
streamlit run app.py
```

### Opção 2: Python Launcher (Windows)
```bash
py -m streamlit run app.py
```

## O Que Esperar

1. A aplicação abrirá automaticamente no navegador em `http://localhost:8501`

2. Você verá 3 seções principais:
   - **Análise de Convexidade**: Compare sensibilidades entre títulos
   - **Simulador de Swap**: Simule operações de troca
   - **Insights**: Melhores oportunidades e rankings

3. Use a **sidebar** para:
   - Ajustar IPCA e Selic projetados
   - Configurar parâmetros econômicos

## Exemplo de Uso

### Analisar Sensibilidade de Títulos IPCA+

1. Na seção "Análise de Convexidade Comparativa"
2. Selecione tipo: **IPCA+**
3. Escolha alguns títulos (ex: 2029, 2040, 2050)
4. Observe o gráfico de curvas
5. Verifique a tabela de sensibilidade

**Resultado esperado**: Títulos mais longos (2050) têm maior sensibilidade e convexidade

### Simular Swap de Títulos

1. Na seção "Simulador de Estratégia de Swap"
2. **Posição Atual**: Selecione título que possui (ex: Tesouro IPCA+ 2050) e quantidade (ex: 10)
3. **Meta**: Selecione título desejado (ex: Tesouro IPCA+ 2040) e quantidade (ex: 15)
4. **Cenário**: Ajuste variação esperada (ex: -2% = queda de taxa)
5. Veja análise completa e recomendação

**Resultado esperado**: Sistema mostra se é vantajoso fazer o swap e quanto lucro teria

## Dicas

✅ **Experimente diferentes cenários** de taxa (-4% a +4%)  
✅ **Compare títulos** de vencimentos diferentes  
✅ **Use filtros** para focar em tipos específicos  
✅ **Ajuste IPCA/Selic** na sidebar conforme expectativas  

⚠️ **Lembre-se**: Este é um simulador educacional. Não constitui recomendação de investimento.

## Problemas Comuns

### Erro: "streamlit: command not found"
**Solução**: Certifique-se de ter instalado: `pip install -r requirements.txt`

### Erro: "No module named 'src'"
**Solução**: Execute o comando a partir do diretório raiz do projeto

### Gráficos não aparecem
**Solução**: Limpe o cache do Streamlit: pressione **C** no navegador

## Atualizando Dados

Para usar taxas atualizadas do Tesouro Direto:

1. Acesse: https://www.tesourodireto.com.br/titulos/precos-e-taxas.htm
2. Exporte para CSV
3. Substitua `rendimento-investir.csv`
4. Reinicie a aplicação

---

**Pronto para começar?** Execute `streamlit run app.py` e explore! 🎉

