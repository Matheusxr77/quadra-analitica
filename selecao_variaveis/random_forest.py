"""Módulo independente 6: Random Forest Feature Importance.

Calcula a importância das variáveis pela redução média de impureza (variância / MSE)
nas divisões das árvores de decisão de um ensemble Random Forest, capturando
relações não lineares e interações entre preditoras.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "random_forest"
NOME_MODULO = "Random Forest Feature Importance"
CATEGORIA_MODULO = "Método baseado em Machine Learning (ensemble de árvores)"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Dominante",
        "criterio": "Importância ≥ 0,20 (≥ 20% da redução de variância)",
        "significado": "Variável central nas primeiras divisões das árvores; alto poder preditivo e de interação.",
    },
    {
        "faixa": "Top 3 / Top 5 (Alta/Moderada)",
        "criterio": "0,05 ≤ Importância < 0,20 (5% a 20%)",
        "significado": "Contribuição consistente na redução de erro quadrático das árvores.",
    },
    {
        "faixa": "Top 10 (Secundária)",
        "criterio": "0,02 ≤ Importância < 0,05 (2% a 5%)",
        "significado": "Ajuda no refinamento de subgrupos e interações locais.",
    },
    {
        "faixa": "Baixa relevância no ensemble",
        "criterio": "Importância < 0,02 (< 2%)",
        "significado": "Pouco utilizada nas divisões das árvores; candidata a simplificação.",
    },
]


def _classificar_rf(imp: float) -> str:
    if imp >= 0.20:
        return "Importância dominante (≥ 20%)"
    if imp >= 0.05:
        return "Importância moderada/alta (5%–20%)"
    if imp >= 0.02:
        return "Importância complementar (2%–5%)"
    return "Baixa importância (< 2%)"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Treina RandomForestRegressor (150 árvores, OOB score) e extrai importâncias."""
    X_arr = X.to_numpy(dtype=float)
    y_arr = y.to_numpy(dtype=float)

    rf = RandomForestRegressor(
        n_estimators=150,
        min_samples_leaf=2,
        oob_score=True,
        random_state=42,
        n_jobs=1,
    )
    rf.fit(X_arr, y_arr)
    importancias = rf.feature_importances_
    r2_oob = float(rf.oob_score_)

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(X.columns):
        imp = float(importancias[idx])
        linhas.append({
            "variavel": col,
            "score": round(imp, 4),
            "valor_metrica": round(imp, 4),
            "importancia_pct": round(imp * 100.0, 2),
            "classificacao": _classificar_rf(imp),
        })

    linhas.sort(key=lambda item: item["score"], reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    lider = ranking[0]
    soma_top3 = sum(r["importancia_pct"] for r in ranking[:3])
    soma_top5 = sum(r["importancia_pct"] for r in ranking[:5])

    interpretacao = (
        f"No Random Forest Regressor (150 árvores, R² Out-of-Bag = {r2_oob:.4f}, random_state = 42) "
        f"para prever {alvo} ({rotulo_variavel(alvo)}), a variável mais importante (Top 1) é {lider['variavel']} "
        f"({lider['nome']}), respondendo por {lider['importancia_pct']:.2f}% da redução de variância. "
        f"As Top 3 ({', '.join(pacote['top_3'])}) concentram {soma_top3:.2f}% da importância total, "
        f"enquanto as Top 5 somam {soma_top5:.2f}%."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Importância (Redução de Variância)",
        "metrica_unidade": "proporção (0 a 1; soma = 1,00)",
        "direcao_melhor": "maior importância",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "r2_oob": round(r2_oob, 4),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
