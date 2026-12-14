"""Auditoria dos 12 problemas de Feature Selection e Relatório Técnico (Pág. 5).

Verifica empiricamente no recorte selecionado:
Multicolinearidade, Redundância de Variáveis, Data Leakage, Overfitting,
Variáveis irrelevantes, Baixa variabilidade, Outliers, Dados Ausentes,
Distribuições Assimétricas, Instabilidade das Variáveis, Escalas Diferentes
e Viés de Seleção — além de documentar variáveis problemáticas, tratamentos,
critérios matemáticos (HTML limpo) e distinção Feature Selection vs. PCA.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from selecao_variaveis.base import (
    COLUNAS_INADEQUADAS_FIXAS,
    COMPONENTES_CONTABEIS_ALVO,
    rotulo_variavel,
)


def auditar_problemas_selecao(
    df_bruto_time: pd.DataFrame,
    X: pd.DataFrame,
    y: pd.Series,
    alvo: str,
    resultados_modulos: dict[str, dict[str, Any]],
    removidas_neste_modo: list[dict[str, str]],
    modo_tratamento: str,
) -> dict[str, Any]:
    """Executa auditoria completa dos 12 problemas citados no enunciado (pág. 5)."""
    n, p = X.shape
    vif_res = resultados_modulos["vif"]
    pearson_res = resultados_modulos["pearson"]
    lasso_res = resultados_modulos["lasso"]
    pval_res = resultados_modulos["pvalue"]

    # 1. Multicolinearidade
    vifs_criticos = [r for r in vif_res["ranking"] if r["valor_metrica"] >= 10.0]
    vifs_alerta = [r for r in vif_res["ranking"] if 5.0 <= r["valor_metrica"] < 10.0]
    pares_altos: list[str] = []
    corr_mat = X.corr().abs()
    cols = list(X.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = float(corr_mat.iloc[i, j])
            if val >= 0.85:
                pares_altos.append(f"{cols[i]}×{cols[j]} (|r|={val:.2f})")

    # 2. Redundância de Variáveis
    redundancias_detectadas = []
    if all(c in df_bruto_time.columns for c in ("REB", "OREB", "DREB")):
        redundancias_detectadas.append("REB = OREB + DREB (soma linear exata)")
    for pct, num, den in (("FG_PCT", "FGM", "FGA"), ("FG3_PCT", "FG3M", "FG3A"), ("FT_PCT", "FTM", "FTA")):
        if all(c in X.columns for c in (pct, num, den)):
            redundancias_detectadas.append(f"{pct} = {num}/{den} (razão determinística)")

    # 3. Data Leakage
    comps_alvo = COMPONENTES_CONTABEIS_ALVO.get(alvo, [])
    comps_presentes = [c for c in comps_alvo if c in X.columns]

    # 4. Overfitting (razão n / p)
    razao_np = round(n / max(p, 1), 2)

    # 5. Variáveis irrelevantes (|r| < 0.15, p >= 0.05 e LASSO = 0)
    mapa_lasso = {r["variavel"]: r for r in lasso_res["ranking"]}
    mapa_pval = {r["variavel"]: r for r in pval_res["ranking"]}
    irrelevantes = [
        r["variavel"]
        for r in pearson_res["ranking"]
        if abs(r["valor_metrica"]) < 0.15
        and not mapa_pval[r["variavel"]]["significativa"]
        and mapa_lasso[r["variavel"]]["zerada"]
    ]

    # 6. Baixa variabilidade (CV < 5%)
    baixa_var: list[str] = []
    for col in cols:
        media = float(X[col].mean())
        dp = float(X[col].std(ddof=1))
        cv_pct = (dp / abs(media) * 100.0) if abs(media) > 1e-9 else 0.0
        if cv_pct < 5.0:
            baixa_var.append(f"{col} (CV={cv_pct:.2f}%)")

    # 7. Outliers (Tukey 1.5*IQR)
    total_outliers = 0
    vars_mais_outliers: list[tuple[int, str]] = []
    for col in cols:
        vals = X[col].to_numpy(dtype=float)
        q1, q3 = np.percentile(vals, [25, 75])
        iqr = q3 - q1
        qtd = int(np.sum((vals < q1 - 1.5 * iqr) | (vals > q3 + 1.5 * iqr)))
        total_outliers += qtd
        if qtd > 0:
            vars_mais_outliers.append((qtd, f"{col} ({qtd})"))
    vars_mais_outliers.sort(reverse=True)

    # 8. Dados Ausentes
    nulos_brutos = int(df_bruto_time[cols + [alvo]].isna().sum().sum()) if all(
        c in df_bruto_time.columns for c in cols + [alvo]
    ) else 0

    # 9. Distribuições Assimétricas (|G1| > 1.0)
    assimetricas: list[str] = []
    for col in cols:
        g1 = float(stats.skew(X[col].to_numpy(dtype=float), bias=False))
        if abs(g1) >= 1.0:
            assimetricas.append(f"{col} (G₁={g1:.2f})")

    # 10. Instabilidade das Variáveis (1ª metade vs 2ª metade da temporada)
    instaveis: list[str] = []
    if n >= 20:
        meio = n // 2
        y_arr = y.to_numpy(dtype=float)
        for col in cols:
            x_arr = X[col].to_numpy(dtype=float)
            r1 = stats.pearsonr(x_arr[:meio], y_arr[:meio])[0] if np.std(x_arr[:meio]) > 0 else 0.0
            r2 = stats.pearsonr(x_arr[meio:], y_arr[meio:])[0] if np.std(x_arr[meio:]) > 0 else 0.0
            r1 = 0.0 if np.isnan(r1) else float(r1)
            r2 = 0.0 if np.isnan(r2) else float(r2)
            diff = abs(r1 - r2)
            if diff >= 0.30:
                instaveis.append(f"{col} (Δr={diff:.2f}: {r1:.2f} vs {r2:.2f})")

    # 11. Variáveis com Escalas Diferentes
    medias_abs = {col: float(X[col].mean()) for col in cols}
    col_maior_escala = max(medias_abs, key=lambda c: abs(medias_abs[c]))
    col_menor_escala = min(medias_abs, key=lambda c: abs(medias_abs[c]) if abs(medias_abs[c]) > 0 else 9999)
    razao_escalas = round(abs(medias_abs[col_maior_escala]) / max(abs(medias_abs[col_menor_escala]), 1e-6), 1)

    # Montar checklist completo dos 12 problemas exigidos
    verificacoes_12: list[dict[str, str]] = [
        {
            "numero": "1",
            "problema": "Multicolinearidade",
            "status": "Alerta" if (vifs_criticos or vifs_alerta) else "Controlado",
            "diagnostico": (
                f"{len(vifs_criticos)} variável(is) com VIF ≥ 10 ({', '.join(r['variavel'] for r in vifs_criticos) or 'nenhuma'}), "
                f"{len(vifs_alerta)} com VIF entre 5 e 10. Pares com |r| ≥ 0,85: {', '.join(pares_altos) or 'nenhum'}."
            ),
            "tratamento": "Diagnóstico contínuo via módulo VIF, remoção de colinearidade exata (OREB/DREB) e uso de regularização L1 (LASSO).",
        },
        {
            "numero": "2",
            "problema": "Redundância de Variáveis",
            "status": "Alerta" if redundancias_detectadas else "Controlado",
            "diagnostico": "; ".join(redundancias_detectadas) or "Nenhuma redundância algébrica ativa na matriz X.",
            "tratamento": "Nos modos padrão e sem prevenção, OREB e DREB são removidos mantendo REB; razões de aproveitamento (FG_PCT, FG3_PCT, FT_PCT) são monitoradas via VIF/LASSO.",
        },
        {
            "numero": "3",
            "problema": "Data Leakage",
            "status": "Alerta" if comps_presentes else "Controlado",
            "diagnostico": (
                f"W, L, W_PCT e WL foram excluídas preventivamente. Componentes contábeis do alvo {alvo} ainda presentes em X: "
                + (", ".join(comps_presentes) if comps_presentes else "nenhum (modo estrito ativo ou alvo sem identidade direta).")
            ),
            "tratamento": "Exclusão obrigatória de acumuladores/resultado (W, L, W_PCT, WL). No modo padrão, os componentes da fórmula do alvo também são removidos — inclusive os aproveitamentos (ex.: FG_PCT × FGA = FGM), que reconstruiriam o alvo de forma indireta.",
        },
        {
            "numero": "4",
            "problema": "Overfitting",
            "status": "Alerta" if razao_np < 10 else "Controlado",
            "diagnostico": f"Razão observações/variáveis n/p = {n}/{p} = {razao_np:.2f} (recomendado ≥ 10 em modelos lineares sem regularização).",
            "tratamento": "Seleção enxuta (Top 3 / Top 5), validação cruzada no LassoCV, validação Out-of-Bag no Random Forest e holdout (25%) na Permutation Importance.",
        },
        {
            "numero": "5",
            "problema": "Variáveis Irrelevantes",
            "status": "Detectado" if irrelevantes else "Controlado",
            "diagnostico": (
                f"{len(irrelevantes)} variável(is) sem evidência linear (|r|<0,15, p≥0,05 e LASSO=0): "
                + (", ".join(irrelevantes) if irrelevantes else "nenhuma simultaneamente zerada.")
            ),
            "tratamento": "Descarte orientado pelo consenso entre LASSO (β=0), p-value (≥0,05) e Mutual Information (≈0).",
        },
        {
            "numero": "6",
            "problema": "Variáveis com Baixa Variabilidade",
            "status": "Alerta" if baixa_var else "Controlado",
            "diagnostico": (
                "Variáveis com CV < 5%: " + (", ".join(baixa_var) if baixa_var else "nenhuma abaixo de 5%.")
            ),
            "tratamento": "MIN concentra-se em 240 min/jogo (varia apenas em prorrogações); colunas com variância zero são descartadas automaticamente.",
        },
        {
            "numero": "7",
            "problema": "Outliers",
            "status": "Alerta" if total_outliers > 0 else "Controlado",
            "diagnostico": (
                f"{total_outliers} pontos fora dos limites de Tukey (1,5×IQR) nas preditoras. "
                f"Mais frequentes em: {', '.join(x[1] for x in vars_mais_outliers[:4]) or 'nenhuma'}."
            ),
            "tratamento": "Combinação de Pearson com métodos robustos a extremos (Spearman por postos, Random Forest e Mutual Information) sem apagar jogos reais (ex.: prorrogações).",
        },
        {
            "numero": "8",
            "problema": "Dados Ausentes",
            "status": "Alerta" if nulos_brutos > 0 else "Controlado",
            "diagnostico": f"{nulos_brutos} valores ausentes (NaN) encontrados nas colunas numéricas analisadas.",
            "tratamento": "Coerção numérica tipada, normalização de frações (0–1) e filtro .dropna() antes do ajuste dos estimadores.",
        },
        {
            "numero": "9",
            "problema": "Distribuições Assimétricas",
            "status": "Alerta" if assimetricas else "Controlado",
            "diagnostico": (
                "Variáveis com assimetria forte (|G₁| ≥ 1,0): " + (", ".join(assimetricas) if assimetricas else "nenhuma com |G₁| ≥ 1,0.")
            ),
            "tratamento": "Uso complementar de Spearman (invariante a transformações monotônicas), Mutual Information e árvores (Random Forest).",
        },
        {
            "numero": "10",
            "problema": "Instabilidade das Variáveis",
            "status": "Alerta" if instaveis else "Controlado",
            "diagnostico": (
                "Variáveis com variação |Δr| ≥ 0,30 entre a 1ª e a 2ª metade da temporada: "
                + (", ".join(instaveis[:5]) if instaveis else "nenhuma acima do limiar 0,30.")
            ),
            "tratamento": "Validação temporal (1ª vs. 2ª metade) + reamostragem (150 árvores bootstrap no RF e 15 permutações) para priorizar variáveis estáveis.",
        },
        {
            "numero": "11",
            "problema": "Variáveis com Escalas Diferentes",
            "status": "Tratado",
            "diagnostico": (
                f"Amplitude entre médias de {razao_escalas:.1f}×: maior em {col_maior_escala} "
                f"({medias_abs[col_maior_escala]:.2f}) vs. menor em {col_menor_escala} ({medias_abs[col_menor_escala]:.2f})."
            ),
            "tratamento": "Padronização z-score (StandardScaler: média 0, DP 1) aplicada antes da Regressão OLS (p-value) e do LASSO (L1).",
        },
        {
            "numero": "12",
            "problema": "Viés de Seleção",
            "status": "Mitigado",
            "diagnostico": (
                "Selecionar variáveis com toda a amostra e avaliar no mesmo conjunto infla métricas preditivas "
                "(otimismo de seleção)."
            ),
            "tratamento": "Validação cruzada interna no LassoCV, erro Out-of-Bag no Random Forest e holdout (25%) na Permutation Importance; em produção, encapsular seleção em Pipeline dentro da CV.",
        },
    ]

    # Lista consolidada de variáveis problemáticas / redundantes / inadequadas e tratamento
    variaveis_problematicas: list[dict[str, str]] = list(COLUNAS_INADEQUADAS_FIXAS) + list(removidas_neste_modo)
    for r in vifs_criticos:
        variaveis_problematicas.append({
            "variavel": r["variavel"],
            "problema": f"Multicolinearidade crítica (VIF = {r['valor_metrica']:.2f})",
            "motivo": f"R² auxiliar de {r['r2_auxiliar']:.4f} em função das demais preditoras (ex.: relação direta com aproveitamento ou volume).",
            "tratamento": "Monitorada via VIF; em regressão linear clássica, remover redundante ou aplicar regularização LASSO.",
        })
    for comp in comps_presentes:
        variaveis_problematicas.append({
            "variavel": comp,
            "problema": f"Potencial Data Leakage algébrico para {alvo}",
            "motivo": f"'{comp}' integra diretamente a definição contábil de '{alvo}' no mesmo jogo.",
            "tratamento": "Voltar ao modo padrão (prevenção de Data Leakage) ou usar médias defasadas (lags de jogos anteriores) em modelos preditivos reais.",
        })
    if baixa_var:
        for bv in baixa_var:
            cod_bv = bv.split(" ")[0]
            variaveis_problematicas.append({
                "variavel": cod_bv,
                "problema": f"Baixa variabilidade ({bv})",
                "motivo": "Concentração extrema em um valor típico (ex.: 240 minutos em jogos sem prorrogação).",
                "tratamento": "Baixo poder discriminativo em jogos regulares; priorizar apenas se o modelo tiver interesse explícito em prorrogações.",
            })

    return {
        "alvo": alvo,
        "modo_tratamento": modo_tratamento,
        "n_observacoes": n,
        "n_variaveis_ativas": p,
        "verificacoes_12": verificacoes_12,
        "variaveis_problematicas": variaveis_problematicas,
    }


def obter_relatorio_tecnico_p3() -> dict[str, Any]:
    """Retorna os critérios matemáticos (HTML limpo, sem LaTeX cru), distinção vs. PCA e limitações."""
    return {
        "tecnicas_matematica": [
            {
                "nome": "1. Correlação de Pearson (r)",
                "tipo": "Estatístico / Filtro Linear",
                "formula_html": (
                    'r = <span class="fracao">'
                    '<span>∑<sub>i=1</sub><sup>n</sup> (x<sub>i</sub> − x̄)(y<sub>i</sub> − ȳ)</span>'
                    '<span><span class="raiz">√( ∑ (x<sub>i</sub> − x̄)<sup>2</sup> )</span> · '
                    '<span class="raiz">√( ∑ (y<sub>i</sub> − ȳ)<sup>2</sup> )</span></span></span>'
                ),
                "resumo": "Mede a covariação linear padronizada entre X e Y no intervalo [−1, +1].",
                "limitacao": "Incapaz de detectar relações não lineares e sensível a outliers severos.",
            },
            {
                "nome": "2. Correlação de Spearman (ρ)",
                "tipo": "Estatístico / Filtro Monotônico (Postos)",
                "formula_html": (
                    'ρ = Corr( rank(X), rank(Y) ) &nbsp;≈&nbsp; 1 − '
                    '<span class="fracao"><span>6 · ∑ d<sub>i</sub><sup>2</sup></span>'
                    '<span>n(n<sup>2</sup> − 1)</span></span>'
                ),
                "resumo": "Aplica Pearson sobre os postos (ranks), capturando qualquer relação monotônica crescente ou decrescente.",
                "limitacao": "Não detecta relações não monotônicas (ex.: formato em U) e ignora interações multivariadas.",
            },
            {
                "nome": "3. Teste de Significância Estatística (p-value OLS)",
                "tipo": "Seleção Estatística de Modelos (Inferencial)",
                "formula_html": (
                    't<sub>j</sub> = <span class="fracao"><span>β̂<sub>j</sub></span>'
                    '<span>SE(β̂<sub>j</sub>)</span></span> &nbsp;,&nbsp;&nbsp; '
                    'p<sub>j</sub> = 2 · P( |T<sub>n−p−1</sub>| ≥ |t<sub>j</sub>| )'
                ),
                "resumo": "Testa H₀: βⱼ = 0 na regressão múltipla controlando simultaneamente por todas as demais variáveis.",
                "limitacao": "Erros-padrão SE(β̂ⱼ) ficam inflados sob multicolinearidade alta, podendo mascarar variáveis relevantes.",
            },
            {
                "nome": "4. VIF (Variance Inflation Factor)",
                "tipo": "Diagnóstico de Multicolinearidade",
                "formula_html": (
                    'VIF<sub>j</sub> = <span class="fracao"><span>1</span>'
                    '<span>1 − R<sub>j</sub><sup>2</sup></span></span>'
                ),
                "resumo": "R²ⱼ é o coeficiente de determinação ao regredir a preditora Xⱼ contra todas as demais preditoras. VIF ≥ 10 indica colinearidade crítica.",
                "limitacao": "Mede redundância apenas entre as variáveis independentes X (não mede relação direta com o alvo Y).",
            },
            {
                "nome": "5. Mutual Information (Informação Mútua)",
                "tipo": "Teoria da Informação (Não Linear)",
                "formula_html": (
                    'I(X; Y) = ∬ p(x, y) · ln <span class="fracao">'
                    '<span>p(x, y)</span><span>p(x) · p(y)</span></span> dx dy'
                ),
                "resumo": "Quantifica em nats a redução de incerteza sobre Y ao conhecer X, capturando dependências lineares e não lineares.",
                "limitacao": "Estimativa não paramétrica (k-NN) tem maior variância em amostras pequenas (n ≈ 74) e é univariada.",
            },
            {
                "nome": "6. Random Forest Feature Importance",
                "tipo": "Machine Learning (Redução de Impureza / MSE)",
                "formula_html": (
                    'Imp(X<sub>j</sub>) = <span class="fracao"><span>1</span><span>T</span></span> '
                    '∑<sub>t=1</sub><sup>T</sup> ∑<sub>v ∈ nós(X<sub>j</sub>)</sub> '
                    '<span class="fracao"><span>n<sub>v</sub></span><span>n</span></span> · ΔMSE<sub>v</sub>'
                ),
                "resumo": "Soma ponderada da redução de erro quadrático médio (MSE) em todas as divisões que utilizam Xⱼ nas T árvores.",
                "limitacao": "Pode favorecer variáveis contínuas de alta cardinalidade e dividir importância entre preditoras fortemente correlacionadas.",
            },
            {
                "nome": "7. LASSO Regression (Regularização L1)",
                "tipo": "Machine Learning (Método Embutido / Penalização L1)",
                "formula_html": (
                    'min<sub>β</sub> [ <span class="fracao"><span>1</span><span>2n</span></span> '
                    '‖y − Xβ‖<sub>2</sub><sup>2</sup> + λ ∑<sub>j=1</sub><sup>p</sup> |β<sub>j</sub>| ]'
                ),
                "resumo": "A geometria da norma L1 empurra coeficientes fracos ou redundantes exatamente para zero, realizando seleção automática.",
                "limitacao": "Entre duas variáveis altamente colineares, tende a selecionar arbitrariamente uma e zerar a outra; assume relação linear.",
            },
            {
                "nome": "8. Permutation Importance",
                "tipo": "Machine Learning (Agnóstico em Validação)",
                "formula_html": (
                    'PI<sub>j</sub> = R<sup>2</sup><sub>val</sub>(X) − '
                    '<span class="fracao"><span>1</span><span>K</span></span> '
                    '∑<sub>k=1</sub><sup>K</sup> R<sup>2</sup><sub>val</sub>(X<sup>(π<sub>j,k</sub>)</sup>)'
                ),
                "resumo": "Mede a perda real de R² fora da amostra (holdout) ao embaralhar os valores da coluna Xⱼ em K repetições.",
                "limitacao": "Se duas variáveis forem muito correlacionadas, permutar apenas uma pode subestimar sua importância real.",
            },
        ],
        "selecao_vs_pca": {
            "titulo": "Seleção de Variáveis (Feature Selection) vs. Redução de Dimensionalidade (PCA)",
            "diferencas": [
                {
                    "dimensao": "Preservação das variáveis originais",
                    "feature_selection": "Mantém um subconjunto exato das variáveis originais (ex.: FGM, AST, FG3M).",
                    "pca": "Transforma as variáveis originais em novos componentes artificiais (PC1, PC2...) que são combinações lineares de todas as colunas.",
                },
                {
                    "dimensao": "Interpretabilidade no basquete",
                    "feature_selection": "Alta: comissão técnica entende diretamente o impacto de assistências, rebotes ou arremessos.",
                    "pca": "Baixa/média: exige interpretar pesos (loadings) misturados de várias estatísticas.",
                },
                {
                    "dimensao": "Uso do alvo (Target Y)",
                    "feature_selection": "Supervisionada (com exceção do VIF): escolhe features focadas em explicar Y.",
                    "pca": "Não supervisionada: maximiza apenas a variância de X, podendo descartar direções de baixa variância que sejam cruciais para prever Y.",
                },
                {
                    "dimensao": "Quando utilizar",
                    "feature_selection": "Antes de modelos preditivos que exigem explicabilidade, menor custo de coleta e eliminação de ruído.",
                    "pca": "Para visualização 2D (como no Projeto 2) ou compressão quando interpretabilidade individual não é prioritária.",
                },
            ],
        },
        "limitacoes": [
            "Tamanho amostral por equipe (n = 74 jogos para Mavericks e n = 75 para Pacers): impõe cautela em modelos com muitas preditoras simultâneas (razão n/p próxima de 5), justificando priorizar Top 3 ou Top 5.",
            "Dados contemporâneos de box-score vs. previsão pré-jogo: estatísticas do mesmo jogo ajudam a entender os determinantes da variável alvo (explicação estrutural), mas para prever o PRÓXIMO jogo em produção deve-se usar médias móveis/defasadas (lags de t−1, t−3, t−5) para evitar data leakage.",
            "Colinearidade natural do basquete: arremessos convertidos (FGM), tentados (FGA) e aproveitamento (FG_PCT) carregam informação sobreposta; por isso o sistema disponibiliza o modo padrão (prevenção de Data Leakage), o modo sem prevenção (para comparação) e o modo Bruto.",
            "Divergência entre paradigmas: nenhum método isolado é universalmente ótimo (Teorema No Free Lunch). O Ranking Híbrido mitiga o viés individual de cada técnica.",
        ],
    }
