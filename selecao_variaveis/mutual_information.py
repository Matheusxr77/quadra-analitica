"""Módulo independente 5: Mutual Information (Informação Mútua).

Estima a dependência estatística geral (linear ou não linear) entre cada
variável independente e a variável alvo com base na entropia conjunta (estimador k-NN de Kraskov).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.feature_selection import mutual_info_regression

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "mutual_information"
NOME_MODULO = "Mutual Information (Informação Mútua)"
CATEGORIA_MODULO = "Método não linear baseado em teoria da informação"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Alto Ganho Informacional",
        "criterio": "MI ≥ 0,30 nats",
        "significado": "Forte redução de incerteza sobre o alvo (captura relações lineares e não lineares).",
    },
    {
        "faixa": "Top 3 / Top 5 (Moderado)",
        "criterio": "0,10 ≤ MI < 0,30 nats",
        "significado": "Ganho informacional moderado; variável relevante mesmo que Pearson seja baixo.",
    },
    {
        "faixa": "Top 10 (Baixo)",
        "criterio": "0,02 ≤ MI < 0,10 nats",
        "significado": "Dependência discreta; pode ajudar em modelos de árvores ou redes neurais.",
    },
    {
        "faixa": "Independência aproximada",
        "criterio": "MI < 0,02 nats (≈ 0)",
        "significado": "Variável praticamente independente do alvo sob a métrica de informação mútua.",
    },
]


def _classificar_mi(mi: float) -> str:
    if mi >= 0.30:
        return "Alto ganho informacional (≥ 0,30 nats)"
    if mi >= 0.10:
        return "Ganho informacional moderado (0,10–0,30 nats)"
    if mi >= 0.02:
        return "Ganho informacional baixo (0,02–0,10 nats)"
    return "Ganho desprezível / independência (MI ≈ 0)"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Calcula a Informação Mútua em nats para cada variável independente."""
    X_arr = X.to_numpy(dtype=float)
    y_arr = y.to_numpy(dtype=float)
    n_viz = min(3, max(2, len(X_arr) // 20))

    mi_scores = mutual_info_regression(
        X_arr,
        y_arr,
        n_neighbors=n_viz,
        random_state=42,
    )
    mi_total = float(np.sum(mi_scores)) or 1.0

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(X.columns):
        mi_val = max(0.0, float(mi_scores[idx]))
        r_val, _ = stats.pearsonr(X_arr[:, idx], y_arr)
        if np.isnan(r_val):
            r_val = 0.0
        sinal_nao_linear = mi_val >= 0.08 and abs(float(r_val)) < 0.25

        linhas.append({
            "variavel": col,
            "score": round(mi_val, 4),
            "valor_metrica": round(mi_val, 4),
            "participacao_pct": round(mi_val / mi_total * 100.0, 2),
            "pearson_ref": round(float(r_val), 4),
            "nao_linear_destaque": sinal_nao_linear,
            "classificacao": _classificar_mi(mi_val),
        })

    linhas.sort(key=lambda item: item["score"], reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    lider = ranking[0]
    nao_lineares = [r["variavel"] for r in ranking if r["nao_linear_destaque"]]
    extra_nl = (
        f" Destaque não linear (MI relevante com |r| de Pearson < 0,25): {', '.join(nao_lineares)}."
        if nao_lineares
        else " As principais variáveis capturadas pela Informação Mútua alinham-se às relações monotônicas/lineares."
    )

    interpretacao = (
        f"Pela Informação Mútua (estimador k-NN com k = {n_viz}, random_state = 42) para o alvo {alvo} "
        f"({rotulo_variavel(alvo)}), a variável líder (Top 1) é {lider['variavel']} ({lider['nome']}), "
        f"com MI = {lider['valor_metrica']:.4f} nats ({lider['participacao_pct']:.2f}% do ganho informacional total). "
        f"O Top 3 reúne {', '.join(pacote['top_3'])}.{extra_nl}"
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Informação Mútua (MI)",
        "metrica_unidade": "nats (≥ 0; 0 = independência)",
        "direcao_melhor": "maior MI",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
