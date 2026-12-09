"""Módulo independente 7: LASSO Regression (Regularização L1).

Aplica regressão linear com penalidade L1 (λ · ∑|βⱼ|) sobre as preditoras
padronizadas, calibrando λ via validação cruzada (LassoCV). Seu diferencial
é zerar exatamente os coeficientes de variáveis redundantes ou irrelevantes.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LassoCV
from sklearn.preprocessing import StandardScaler

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "lasso"
NOME_MODULO = "LASSO Regression (Regularização L1)"
CATEGORIA_MODULO = "Método embutido (embedded) com regularização L1"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Coeficiente Dominante",
        "criterio": "|β_LASSO| no topo do ranking (selecionada sob penalidade L1)",
        "significado": "Maior impacto padronizado sobre o alvo; sobrevive mesmo sob forte regularização.",
    },
    {
        "faixa": "Top 3 / Top 5 (Selecionada)",
        "criterio": "|β_LASSO| > 0,05 (coeficiente ativo não nulo)",
        "significado": "Retida automaticamente pelo LASSO após penalização de variáveis redundantes.",
    },
    {
        "faixa": "Contribuição residual",
        "criterio": "0 < |β_LASSO| ≤ 0,05",
        "significado": "Mantida com peso reduzido; contribuição marginal na predição.",
    },
    {
        "faixa": "Eliminada pelo LASSO",
        "criterio": "β_LASSO = 0,0000",
        "significado": "Coeficiente reduzido exatamente a zero pela penalidade L1 (descartada automaticamente).",
    },
]


def _classificar_lasso(coef: float, max_abs: float) -> str:
    abs_c = abs(coef)
    if abs_c < 1e-6:
        return "Eliminada pelo LASSO (coeficiente = 0)"
    sinal = "positivo" if coef > 0 else "negativo"
    if max_abs > 0 and abs_c >= 0.45 * max_abs:
        return f"Selecionada — impacto {sinal} forte"
    if abs_c >= 0.05:
        return f"Selecionada — impacto {sinal} moderado"
    return f"Selecionada — impacto {sinal} residual"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Executa LassoCV sobre X padronizado (StandardScaler) e extrai coeficientes L1."""
    X_std = StandardScaler().fit_transform(X.to_numpy(dtype=float))
    y_arr = y.to_numpy(dtype=float)

    cv_folds = min(5, max(3, len(X_std) // 10))
    modelo = LassoCV(cv=cv_folds, random_state=42, max_iter=10000)
    modelo.fit(X_std, y_arr)

    coefs = modelo.coef_
    max_abs = float(np.max(np.abs(coefs))) if len(coefs) > 0 else 1.0
    r2_lasso = float(modelo.score(X_std, y_arr))
    alpha_otimo = float(modelo.alpha_)

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(X.columns):
        c_val = float(coefs[idx])
        zerada = abs(c_val) < 1e-6
        linhas.append({
            "variavel": col,
            "score": round(abs(c_val), 4),
            "valor_metrica": 0.0 if zerada else round(c_val, 4),
            "zerada": zerada,
            "classificacao": _classificar_lasso(c_val, max_abs),
        })

    linhas.sort(key=lambda item: item["score"], reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    qtd_zeradas = sum(1 for r in ranking if r["zerada"])
    qtd_ativas = len(ranking) - qtd_zeradas
    lider = ranking[0]

    interpretacao = (
        f"Na Regressão LASSO com validação cruzada ({cv_folds}-fold CV, λ ótimo = {alpha_otimo:.4f}, "
        f"R² = {r2_lasso:.4f}) sobre preditoras padronizadas para prever {alvo} ({rotulo_variavel(alvo)}), "
        f"a penalização L1 manteve {qtd_ativas} variável(is) ativa(s) e zerou exatamente {qtd_zeradas} "
        f"variável(is) redundante(s) ou de baixo poder explicativo. "
        f"A variável Top 1 é {lider['variavel']} ({lider['nome']}), com coeficiente padronizado β = {lider['valor_metrica']:.4f}. "
        f"Top 3 LASSO: {', '.join(pacote['top_3'])}."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Coeficiente Padronizado β (LASSO)",
        "metrica_unidade": f"Δ {unidade_variavel(alvo)} por +1 DP de X",
        "direcao_melhor": "maior |β| (β = 0 eliminada)",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "alpha_otimo": round(alpha_otimo, 4),
        "r2_lasso": round(r2_lasso, 4),
        "qtd_ativas": qtd_ativas,
        "qtd_zeradas": qtd_zeradas,
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
