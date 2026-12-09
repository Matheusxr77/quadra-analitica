"""Módulo independente 1: Correlação de Pearson.

Avalia a força e a direção da associação linear entre cada variável independente
e a variável alvo (Target).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "pearson"
NOME_MODULO = "Correlação de Pearson"
CATEGORIA_MODULO = "Método baseado em correlação linear"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Prioridade Máxima",
        "criterio": "|r| ≥ 0,70 e p-value < 0,05",
        "significado": "Relação linear forte (positiva ou negativa) estatisticamente significativa com o alvo.",
    },
    {
        "faixa": "Top 3 / Top 5 (Moderada)",
        "criterio": "0,40 ≤ |r| < 0,70 e p-value < 0,05",
        "significado": "Relação linear moderada; forte candidata a compor modelos lineares e de regressão.",
    },
    {
        "faixa": "Top 10 (Fraca / Complementar)",
        "criterio": "0,20 ≤ |r| < 0,40",
        "significado": "Associação linear discreta; pode contribuir em conjunto com outras variáveis ou relações não lineares.",
    },
    {
        "faixa": "Ausência de relação linear",
        "criterio": "|r| < 0,20 ou p-value ≥ 0,05",
        "significado": "Sem evidência de relação linear relevante; candidata a descarte em modelos lineares.",
    },
]


def _classificar_pearson(r: float, p_val: float) -> str:
    abs_r = abs(r)
    if p_val >= 0.05 or abs_r < 0.20:
        return "Ausência de relação linear significativa"
    direcao = "positiva" if r > 0 else "negativa"
    if abs_r >= 0.70:
        return f"Relação linear {direcao} forte"
    if abs_r >= 0.40:
        return f"Relação linear {direcao} moderada"
    return f"Relação linear {direcao} fraca"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Calcula a correlação de Pearson r e p-value para cada variável independente."""
    linhas: list[dict[str, Any]] = []
    for col in X.columns:
        r_val, p_val = stats.pearsonr(X[col].to_numpy(dtype=float), y.to_numpy(dtype=float))
        if np.isnan(r_val):
            r_val, p_val = 0.0, 1.0
        linhas.append({
            "variavel": col,
            "score": round(float(abs(r_val)), 4),
            "valor_metrica": round(float(r_val), 4),
            "r_quadrado": round(float(r_val ** 2), 4),
            "p_value": round(float(p_val), 4),
            "classificacao": _classificar_pearson(float(r_val), float(p_val)),
        })

    linhas.sort(key=lambda item: (item["score"], -item["p_value"]), reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    fortes_pos = [r for r in ranking if r["valor_metrica"] >= 0.70 and r["p_value"] < 0.05]
    fortes_neg = [r for r in ranking if r["valor_metrica"] <= -0.70 and r["p_value"] < 0.05]
    sem_relacao = [r for r in ranking if abs(r["valor_metrica"]) < 0.20 or r["p_value"] >= 0.05]
    lider = ranking[0]

    interpretacao = (
        f"Pela Correlação de Pearson para o alvo {alvo} ({rotulo_variavel(alvo)}), a variável líder (Top 1) "
        f"é {lider['variavel']} ({lider['nome']}), com r = {lider['valor_metrica']:.4f} (R² = {lider['r_quadrado']:.4f}, "
        f"p = {lider['p_value']:.4f} — {lider['classificacao']}). "
        f"O Top 3 reúne {', '.join(pacote['top_3'])}. "
        f"No conjunto analisado foram identificadas {len(fortes_pos)} variável(is) com relação linear positiva forte, "
        f"{len(fortes_neg)} com relação linear negativa forte e {len(sem_relacao)} sem relação linear significativa."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Correlação r (Pearson)",
        "metrica_unidade": "adimensional (−1 a +1)",
        "direcao_melhor": "maior |r|",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
