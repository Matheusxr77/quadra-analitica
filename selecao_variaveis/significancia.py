"""Módulo independente 3: Teste de Significância Estatística (p-value em Regressão OLS).

Verifica se cada variável independente apresenta contribuição estatisticamente
significativa no modelo linear múltiplo (teste t parcial controlando pelas
demais variáveis incluídas), além de reportar a estatística |t| e o coeficiente β padronizado.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.preprocessing import StandardScaler

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "pvalue"
NOME_MODULO = "Teste de Significância (p-value OLS)"
CATEGORIA_MODULO = "Método estatístico inferencial (regressão múltipla)"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Altamente Significativa",
        "criterio": "p-value < 0,001 (α = 0,1%)",
        "significado": "Evidência estatística fortíssima de contribuição parcial controlando pelas demais variáveis.",
    },
    {
        "faixa": "Top 3 / Top 5 (Significativa)",
        "criterio": "0,001 ≤ p-value < 0,05 (α = 5%)",
        "significado": "Rejeita-se H₀ (βⱼ = 0) ao nível de 5%; variável estatisticamente relevante no modelo.",
    },
    {
        "faixa": "Top 10 (Marginal)",
        "criterio": "0,05 ≤ p-value < 0,10",
        "significado": "Evidência marginal; requer cautela e validação cruzada ou avaliação de colinearidade.",
    },
    {
        "faixa": "Não significativa",
        "criterio": "p-value ≥ 0,10",
        "significado": "Não há evidência estatística de efeito parcial após controlar pelas demais variáveis.",
    },
]


def _classificar_pvalue(p_val: float) -> str:
    if p_val < 0.001:
        return "Altamente significativa (p < 0,001)"
    if p_val < 0.01:
        return "Muito significativa (p < 0,01)"
    if p_val < 0.05:
        return "Significativa (p < 0,05)"
    if p_val < 0.10:
        return "Evidência marginal (0,05 ≤ p < 0,10)"
    return "Não significativa (p ≥ 0,10)"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Ajusta regressão linear múltipla (OLS) padronizada via pseudoinversa estável e calcula p-values."""
    colunas = list(X.columns)
    n, p = X.shape

    X_std = StandardScaler().fit_transform(X.to_numpy(dtype=float))
    y_arr = y.to_numpy(dtype=float)

    # Matriz de desenho com intercepto
    design = np.column_stack([np.ones(n), X_std])
    # Uso de lstsq (SVD) para estabilidade numérica mesmo se houver colinearidade (modo bruto)
    beta, _, rank, _ = np.linalg.lstsq(design, y_arr, rcond=None)
    y_pred = design @ beta
    residuos = y_arr - y_pred

    gl = max(1, n - rank)
    s2 = float(np.sum(residuos ** 2)) / gl
    ss_tot = float(np.sum((y_arr - np.mean(y_arr)) ** 2)) or 1.0
    r2_modelo = max(0.0, min(1.0, 1.0 - float(np.sum(residuos ** 2)) / ss_tot))

    cov_beta = s2 * np.linalg.pinv(design.T @ design)
    erros_padrao = np.sqrt(np.maximum(np.diag(cov_beta), 1e-18))

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(colunas):
        coef = float(beta[idx + 1])
        se = float(erros_padrao[idx + 1])
        t_stat = coef / se if se > 1e-12 else 0.0
        p_val = float(2.0 * stats.t.sf(abs(t_stat), df=gl))
        # Score de ordenação: -log10(p) limitado para gráficos limpos e desempate por |t|
        neg_log_p = float(-np.log10(max(p_val, 1e-16)))

        linhas.append({
            "variavel": col,
            "score": round(neg_log_p, 4),
            "valor_metrica": round(p_val, 4),
            "t_stat": round(float(t_stat), 4),
            "beta_padronizado": round(coef, 4),
            "significativa": p_val < 0.05,
            "classificacao": _classificar_pvalue(p_val),
        })

    # Ordena do menor p-value (maior |t|) para o maior p-value
    linhas.sort(key=lambda item: (item["valor_metrica"], -abs(item["t_stat"])))
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    qtd_sig = sum(1 for r in ranking if r["significativa"])
    lider = ranking[0]

    interpretacao = (
        f"No teste de significância parcial (OLS múltiplo, R² = {r2_modelo:.4f}, gl = {gl}) para o alvo "
        f"{alvo} ({rotulo_variavel(alvo)}), {qtd_sig} de {len(ranking)} variáveis atingiram significância estatística "
        f"(p < 0,05) controlando simultaneamente pelas demais preditoras. "
        f"O maior poder de evidência (Top 1) pertence a {lider['variavel']} ({lider['nome']}), com "
        f"|t| = {abs(lider['t_stat']):.2f}, β padronizado = {lider['beta_padronizado']:.2f} e p = {lider['valor_metrica']:.4f}. "
        f"Top 3 inferencial: {', '.join(pacote['top_3'])}."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "−log₁₀(p-value) OLS",
        "metrica_unidade": "escala −log₁₀(p) (≥ 1,30 equivale a p < 0,05)",
        "direcao_melhor": "menor p-value (maior −log₁₀p)",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "r2_modelo": round(r2_modelo, 4),
        "graus_liberdade": int(gl),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
