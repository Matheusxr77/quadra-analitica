# Quadra Analítica — Dallas Mavericks, Indiana Pacers e Liga NBA

Dashboard analítico para os **Projetos 1, 2 e 3** de Laboratório de Ciência de Dados UFAPE.

O sistema conta com divisão clara e independente entre o **Projeto 1 (Estatística Descritiva)**, o **Projeto 2 (Clustering e Descoberta de Padrões)** e o **Projeto 3 (Seleção de Variáveis Independentes / Feature Selection)**, permitindo filtrar o menu lateral (`Todos`, `P1`, `P2`, `P3 ⭐`) para avaliar com máxima eficiência os requisitos de cada etapa.

---

## Estrutura dos Projetos no Sistema

### 🎯 Projeto 3 — Seleção de Variáveis Independentes (Feature Selection)
Acessível diretamente pelo menu lateral (ou via `/projeto3`), implementa integralmente os requisitos de descoberta de variáveis independentes (`X`) por time e por variável alvo (`Target Y`):

1. **Visão Geral & Rubrica (`/projeto3`)**:
   - Hub de avaliação com matriz completa de rastreabilidade dos requisitos do Projeto 3 e destaque para as observações OBS-1 e OBS-2.
2. **8 Módulos Independentes (`/projeto3/metodos` e pacote `selecao_variaveis/`)**:
   - **Correlação de Pearson**, **Correlação de Spearman**, **Teste de Significância Estatística (p-value OLS)**, **VIF (Variance Inflation Factor)**, **Mutual Information (Informação Mútua)**, **Random Forest Feature Importance**, **LASSO Regression (Regularização L1)** e **Permutation Importance**.
   - Seletor interativo de Time (Dallas Mavericks, Indiana Pacers, Ambos e todos os 30 times da NBA), Variável Alvo (`PTS`, `AST`, `REB`, `FG3M`, `STL`, `BLK`, `TOV`, `PF`, `FGM`, `FG_PCT`, `FTM`), corte (`Top 3`, `Top 5`, `Top 10`, `Todas`) e modo de tratamento pré-seleção (`Tratado padrão`, `Prevenção estrita de Data Leakage`, `Bruto`).
   - **Data Leakage:** W, L, W_PCT e WL nunca entram na matriz X. No modo `Prevenção estrita`, os componentes da fórmula do alvo também saem (ex.: para `PTS = 2·FGM + FG3M + FTM`, saem FGM, FG3M e FTM). No modo `Tratado padrão` eles permanecem, e o R² do OLS/LASSO para PTS chega a 1,00 — o diagnóstico sinaliza isso como alerta de leakage. Os aproveitamentos (FG_PCT, FG3_PCT, FT_PCT) combinados com as tentativas ainda reconstroem parcialmente os pontos, o que é discutido como limitação.
   - O **VIF** mede redundância entre as preditoras (multicolinearidade), e não a relação de cada uma com o alvo: no ranking do VIF, o 1º lugar é a variável menos colinear. Ao combiná-lo no Ranking Híbrido, ele deve ser lido como critério de estabilidade, não de relevância.
   - Cada módulo exibe gráfico horizontal padronizado, tabela de ranking, **tabela de critérios internos da técnica** e interpretação crítica dinâmica, além do resumo consolidado Top 3/5/10 dos 8 métodos.
3. **Ranking Híbrido & Comparação entre Times (`/projeto3/hibrido`)**:
   - Checkboxes livres para o usuário escolher quais métodos combinar e comparar lado a lado (matriz de posições por método, média dos ranks, score Borda 0–100 e consenso).
   - Comparador direto entre dois times para o mesmo alvo (OBS-2) com Índice de Jaccard e tabela de variação de posições.
4. **Diagnóstico dos 12 Riscos & Tratamento (`/projeto3/diagnostico`)**:
   - Auditoria empírica dos 12 problemas (Multicolinearidade, Redundância, Data Leakage, Overfitting, Variáveis Irrelevantes, Baixa Variabilidade, Outliers, Dados Ausentes, Distribuições Assimétricas, Instabilidade, Escalas Diferentes e Viés de Seleção), gráfico de VIF e tabela de variáveis problemáticas e tratamentos.
5. **Relatório Técnico & PCA (`/projeto3/relatorio`)**:
   - Critérios matemáticos em HTML limpo de todas as 8 técnicas, comparação formal **Seleção de Variáveis vs. Redução de Dimensionalidade (PCA)** e análise de limitações.

### 🌟 Projeto 2 — Agrupamento e Descoberta de Padrões (Clustering)
Acessível diretamente pelo menu lateral (ou via `/projeto2`), o Projeto 2 está dividido exatamente nas 3 partes do edital:

1. **Visão Geral & Rubrica (`/projeto2`)**:
   - Painel central com a **Matriz de Avaliação de Requisitos**, mapeando 100% dos itens do enunciado do professor com status de atendimento e botões de acesso direto.
2. **Parte 1 — K-Means nos Times Selecionados (`/projeto2/parte1`)**:
   - Implementação de K-Means sobre as 7 métricas canônicas: `PTS`, `REB`, `AST`, `STL`, `BLK`, `PF`, `FG3M`.
   - Seletores reativos de K (2, 3, 4 e 5), Time (Dallas Mavericks, Indiana Pacers ou ambos), Variável e Eixos do Scatter Plot (PCA 2D ou pares diretos de variáveis).
   - Cards individuais por cluster e caracterização tática dos 6 arquétipos exigidos (maior pontuação, maior assistências, maior rebotes, maior 3P, maior faltas e perfil equilibrado).
   - **Os 7 Gráficos Canônicos:** Dispersão (Scatter Plot 2D com centroides), Radar Chart (assinatura z-score), BoxPlot por cluster com tabela de estatística descritiva, Histograma por cluster, Linha temporal ao longo da temporada, Barras de jogos por cluster e Comparação entre K=2, 3 e 4.
   - Conclusão com tabela e gráfico de Silhouette Score/Inércia e justificativa metodológica da configuração ideal.
   - Justificativa técnica formal dos hiperparâmetros (`n_clusters`, `init='k-means++'`, `n_init=10`, `random_state=42`).
3. **Parte 2 — Múltiplos Algoritmos de Clustering (`/projeto2/parte2`)**:
   - Replicação integral de **todos os requisitos da Parte 1** (os 7 gráficos, cards de clusters, 6 destaques, tabela descritiva, comparação de K/regimes e justificativa de hiperparâmetros) para **Hierarchical Clustering (Ward)**, **DBSCAN** (densidade calibrada e isolamento de ruído `-1`), **Gaussian Mixture Model (GMM - EM)** e **Spectral Clustering** (Laplaciana de grafos), além do K-Means como referência.
   - Tabela comparativa padronizada com Silhouette Score, Davies-Bouldin, Calinski-Harabasz, WCSS, contagem de ruídos/outliers, complexidade e geometria, acompanhada de síntese dinâmica para tomada de decisão.
4. **Parte 3 — Análise Global da Liga NBA (`/projeto2/parte3`)**:
   - Replicação integral das **Partes 1 e 2** sobre toda a base de dados (2.238 jogos agregados nos **30 times da NBA**), com K = 2, 3, 4 e 5, benchmarking dos 5 algoritmos e os 7 gráficos adaptados para franquias (incluindo evolução mensal dos grupos na temporada regular).
   - Justificativa explícita da **mudança de estratégia** (de partidas individuais para perfis consolidados de equipes).
   - Respostas dinâmicas e embasadas em dados para as **6 perguntas fundamentais do professor** (perfis semelhantes, arquétipos ofensivos, correlação pontos vs. assistências com r = 0,50, rebotes sem alta pontuação, perfis táticos e sentido no contexto do basquete).
   - Tabela completa das 30 equipes classificadas por grupo.
5. **Fundamentos Teóricos (`/projeto2/teoria`)**:
   - Teoria completa do K-Means (os 7 tópicos exigidos) e formulação matemática dos 5 algoritmos em tipografia HTML limpa.

### 📊 Projeto 1 — Estatística Descritiva e Qualidade dos Dados
- Visão Geral, Comparativo com Boxplot de Tukey e Histograma com KDE, Assimetria (Pearson $G_1$), Coeficiente de Variação (CV), Intervalo Interquartil (IQR), Qualidade dos Dados (detecção de duplicatas e outliers) e Dicionário de Dados.

---

## Linguagens e tecnologias

- 🐍 **Python** — processamento dos dados, regras estatísticas e servidor da aplicação.
- 🌐 **HTML5** — estrutura das páginas e componentes do dashboard.
- 🎨 **CSS3** — identidade visual, layout responsivo e adaptação para celulares.
- ⚡ **JavaScript** — filtros, chamadas à API e atualização dos gráficos sem recarregar a página.
- 🧪 **Flask** — framework web e definição das rotas HTTP.
- 🐼 **Pandas** — leitura, limpeza, normalização e análise dos dados.
- 📊 **Chart.js** e **Chart.js Boxplot** — gráficos interativos de barras, histogramas e boxplots.
- 🧰 **Pytest** — testes automatizados das páginas e da API.

## Arquitetura

A aplicação foi organizada para que uma alteração futura não precise atravessar
todo o sistema:

```text
web/rotas.py                  # HTTP, rotas dos P1, P2 e P3, parâmetros e respostas JSON
web/erros.py                  # tratamento uniforme e sem vazamento de detalhes
servicos/servico_relatorio.py # casos de uso e validação das entradas do Projeto 1
servicos/servico_projeto2.py  # orquestração analítica do Projeto 2 (Partes 1, 2 e 3)
servicos/servico_projeto3.py  # orquestração e cache dos módulos do Projeto 3
infraestrutura/repositorio_dados.py # leitura, tipagem, limpeza e cache da fonte
infraestrutura/preparador_dados.py # geração física do CSV exclusivo do grupo
analise.py                    # domínio estatístico descritivo (Projeto 1)
clustering.py                 # domínio de agrupamento multivariado e ML (Projeto 2)
selecao_variaveis/            # 8 módulos independentes + híbrido + diagnóstico (Projeto 3)
configuracao.py               # caminhos e limites da aplicação
```

O fluxo é unidirecional: rota → serviço → repositório/domínio. A rota não lê
CSV e o domínio não conhece Flask. Antes do repositório estatístico, o
preparador lê a fonte original e gera
`dados/estatisticas_times_selecionados.csv`, contendo exclusivamente os Dallas
Mavericks e Indiana Pacers. O repositório lê somente esse CSV derivado para
os cálculos do Projeto 1 e das Partes 1 e 2 do Projeto 2. O **Projeto 3** e a Parte 3 do Projeto 2 usam a **base completa** (30 times, 2.238 jogos), conforme o enunciado. O repositório entrega cópias do DataFrame,
evitando que uma requisição altere o estado usado por outra. O carregamento é
preguiçoso e protegido por bloqueio, portanto importar a aplicação não falha
apenas porque a fonte ainda não foi acessada.

### Proteções implementadas

- Validação de time e variável por lista permitida (evita entradas arbitrárias).
- Limite de tamanho de requisição configurável.
- Respostas de erro padronizadas; exceções inesperadas recebem identificador
  para rastreamento, sem expor stack trace ao usuário.
- `X-Request-ID` e log de método, rota, status e duração.
- Content Security Policy, proteção contra MIME sniffing, clickjacking,
  restrição de permissões do navegador e política de referenciador.
- O servidor de produção deve ser executado com Gunicorn, nunca com o servidor
  de desenvolvimento do Flask.
- O endpoint `/health` pode ser usado pelo Render ou por um monitor externo.

Como o relatório é público e não possui dados pessoais ou operações de escrita,
não foi adicionada autenticação artificial. Caso seja necessária no futuro,
ela deve ser criada como uma camada separada, com sessão, autorização e
auditoria, sem misturar credenciais às rotas públicas.

## Executar localmente

Requer Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m flask --app app:aplicacao run
```

Abra `http://localhost:5000`.

Na hospedagem, o Render executará o Gunicorn. Localmente, o comando acima usa
o servidor integrado do Flask apenas para desenvolvimento e apresentação.

Testes:

```powershell
pytest -q
```

## Configurações opcionais

| Variável | Padrão | Uso |
|---|---|---|
| `CAMINHO_DADOS` | `dados/stats_times_regular_final.csv` | Permite trocar a fonte completa sem editar o código |
| `CAMINHO_DADOS_SELECIONADOS` | `dados/estatisticas_times_selecionados.csv` | Caminho da base física exclusiva do grupo |
| `LIMITE_REQUISICAO_BYTES` | `1048576` | Limite de corpo HTTP aceito |

## Base analítica do grupo

O arquivo [stats_times_regular_final.csv](./dados/stats_times_regular_final.csv)
contém a liga inteira e é mantido em `dados/` como fonte bruta. Na
inicialização do primeiro acesso aos dados, o sistema executa a etapa de
preparação e gera `dados/estatisticas_times_selecionados.csv`.
Esse arquivo possui somente os registros dos dois times atribuídos ao grupo e
é a base do Projeto 1 e das Partes 1 e 2 do Projeto 2 (o Projeto 3 lê a liga inteira). Ele contém 149 jogos no recorte
atual (74 Mavericks e 75 Pacers). Se o CSV original for atualizado, a base
selecionada é regenerada automaticamente antes de ser lida.

## Exploração do dicionário

A página **Dicionário de dados** não é apenas uma tabela: permite pesquisar por
nome, campo ou significado; filtrar por tipo e categoria; visualizar a
quantidade de campos em cada categoria; e abrir a explicação individual de
cada variável. Isso torna explícito o que cada coluna representa e qual
tratamento recebeu antes da análise.

## Decisões estatísticas

- Quartis usam interpolação linear do pandas em todas as tabelas e gráficos.
- O desvio padrão e a variância são amostrais (`n - 1`), pois a temporada é tratada como observação de um processo de jogos futuros.
- Outliers principais usam os limites de Tukey `Q1 - 1,5×IQR` e `Q3 + 1,5×IQR`; os demais métodos solicitados são apresentados como diagnóstico complementar.
- A assimetria usa o coeficiente ajustado de Fisher-Pearson (`pandas.Series.skew`). A classificação adotada é: `|g1| < 0,5` aproximadamente simétrica; `0,5 ≤ |g1| < 1` moderada; `|g1| ≥ 1` forte.
- O CV é `desvio padrão amostral / média × 100`. Ele é interpretado com cautela em métricas com média próxima de zero, como STL e BLK.
- Assimetria, CV e IQR têm páginas próprias (`/assimetria`, `/cv`, `/iqr`) com fórmula, quadro-resumo variáveis × times e interpretação gerada a partir dos números (`interpretacao.py`).
- O coeficiente de Bowley `(Q3 + Q1 − 2·Mediana)/IQR` é exibido como verificação robusta do sinal de G1; G1 também é recalculado sem os outliers para mostrar quando poucos jogos extremos explicam a assimetria.
- Faixas do CV: `< 15%` consistente, `15–30%` moderada, `> 30%` irregular. Com média `< 10` por jogo o CV é lido com cautela e comparado ao piso de contagens tipo Poisson (`100/√média`); `IQR/Mediana × 100` é a alternativa robusta.
- Tipos de dado no dicionário seguem o significado da coluna, não só o armazenamento: numérica (contagens e proporções), categórica (`TEAM_NAME`, `Team_ID`, `Game_ID`, que são rótulos mesmo guardados como inteiros), texto (`MATCHUP`), data (`GAME_DATE`) e binária (`WL`).
- Colunas excluídas para aprendizado de máquina: `Team_ID`, `Game_ID` e `TEAM_NAME` (identificadores), `MATCHUP` (texto livre; o mando pode ser derivado) e `W`, `L`, `W_PCT` por **vazamento** — são acumulados registrados depois do jogo, e a variação de `W` é igual a `WL` em todos os jogos com jogo anterior (verificado na página). `WL` é o alvo.
- Z-score no gráfico de barras (Comparativo): `z = (média do time − média dos 149 jogos dos dois times) / DP desses jogos`, para comparar as 7 variáveis num eixo comum. A referência é o próprio recorte, para não usar dados de outros times; por isso as barras dos dois times ficam quase espelhadas e o que se lê é a distância entre elas (Δz).
- A página **Síntese** (`/sintese`, módulo `sintese.py`) reúne o quadro-resumo e a leitura final; diferenças entre os times são classificadas pela convenção de Cohen (`|Δz|` < 0,2 desprezível; < 0,5 pequena; < 0,8 média).
- Qualidade (`/qualidade`, módulo `qualidade.py`): ausentes por coluna e duplicatas são medidos nas bases **brutas** (fonte completa e recorte do grupo), antes da tipagem e da deduplicação. A fonte atual não tem ausentes nem duplicatas, e nenhum percentual está fora de `[0, 1]`.
- `MIN` é a soma dos minutos dos jogadores: o domínio é `240 + 25·k` (48 min × 5 no tempo normal, +5 min × 5 por prorrogação). Os valores 265 e 290 são uma e duas prorrogações, não erros.
- Testes de mecanismo de ausência: como a base não tem ausentes, Little (EM sob normal multivariada) e a regressão logística de Fairclough (razão de verossimilhança) são demonstrados em cópias com ausência MCAR e MAR simuladas (semente 42). Jamshidian-Jalal e Listing-Schlittgen são apresentados em teoria.
- Outliers (módulo `deteccao.py`, só numpy/scipy/scikit-learn — sem `pyod`): para cada uma das 7 variáveis e cada time, sete métodos com os jogos marcados (data e adversário) e tabela de concordância. Z-score `|z| > 3`; Tukey 1,5×IQR (mesmos limites do boxplot); Grubbs bilateral iterativo com `α = 0,05` e valor crítico pela distribuição t (confere com o exemplo do NIST e-Handbook); ECOD implementado conforme Li et al. (2022) — ECDF à esquerda e à direita, cauda escolhida pela assimetria e soma de −log; em uma dimensão é idêntico ao `pyod`, verificado em teste quando ele está instalado.
- Parâmetros de K-NN, DBSCAN e LOF não são fixos à mão: cada limiar é **calibrado** para que, em dados normais com o mesmo n e dimensão, o método marque a mesma proporção que a regra de Tukey numa normal (P(|z| > 2,698) ≈ 0,70%). k = round(√n); `min_samples` = 4 (Ester et al.) ou 2·dimensão (Sander et al.); `n_neighbors` = 20 (Breunig et al.). Distâncias medidas em σ robusto (IQR/1,349). A calibração (Monte Carlo, semente fixa) fica em `dados/calibracao_outliers.json` para não pesar na primeira requisição; `python -m deteccao` a regenera e um teste confere que a tabela é reproduzível.
- O ECOD univariado depende só do posto do valor, então o corte equivale a fixar uma proporção: usa-se a mesma taxa de referência (0,70%). Por isso ele marca no máximo o jogo mais extremo da coluna, e nenhum quando o mínimo e o máximo empatam na probabilidade de cauda.
- Também há um resumo de Z-score, IQR, Grubbs e ECOD nas 18 colunas de box-score e uma seção multivariada (as 7 variáveis juntas) com os cortes calibrados em 7 dimensões.
- O histograma usa faixas de Freedman–Diaconis (`h = 2·IQR·n^(−1/3)`, arredondado para inteiro porque as variáveis são contagens), comuns aos dois times. A curva de densidade é `scipy.stats.gaussian_kde` (banda de Scott), calculada no servidor e escalada por `n·h` para ficar na mesma unidade das barras (nº de jogos).

## Equipe
- Matheus Marcos
- Mayara Karoline
- Yasmin Muniz