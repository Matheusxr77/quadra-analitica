"""Módulo independente 2: Correlação de Spearman.

Trabalha com a correlação entre os postos (ranks) das observações,
identificando relações monotônicas mesmo quando não são estritamente lineares
e oferecendo maior robustez na presença de outliers e assimetria.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "spearman"
NOME_MODULO = "Correlação de Spearman"
CATEGORIA_MODULO = "Método baseado em correlação de postos (monotônica)"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Prioridade Máxima",
        "criterio": "|ρ| ≥ 0,70 e p-value < 0,05",
        "significado": "Associação monotônica forte entre os postos da variável independente e do alvo.",
    },
    {
        "faixa": "Top 3 / Top 5 (Moderada)",
        "criterio": "0,40 ≤ |ρ| < 0,70 e p-value < 0,05",
        "significado": "Associação monotônica moderada; consistente mesmo sob distribuições assimétricas ou outliers.",
    },
    {
        "faixa": "Top 10 (Fraca)",
        "criterio": "0,20 ≤ |ρ| < 0,40",
        "significado": "Tendência monotônica discreta, útil como preditora secundária.",
    },
    {
        "faixa": "Sem associação monotônica",
        "criterio": "|ρ| < 0,20 ou p-value ≥ 0,05",
        "significado": "Ordem dos valores não acompanha o alvo de forma consistente.",
    },
]


def _classificar_spearman(rho: float, p_val: float) -> str:
    abs_rho = abs(rho)
    if p_val >= 0.05 or abs_rho < 0.20:
        return "Ausência de associação monotônica significativa"
    direcao = "positiva" if rho > 0 else "negativa"
    if abs_rho >= 0.70:
        return f"Associação monotônica {direcao} forte"
    if abs_rho >= 0.40:
        return f"Associação monotônica {direcao} moderada"
    return f"Associação monotônica {direcao} fraca"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Calcula a correlação de postos de Spearman ρ e compara divergência com Pearson."""
    linhas: list[dict[str, Any]] = []
    y_arr = y.to_numpy(dtype=float)

    for col in X.columns:
        x_arr = X[col].to_numpy(dtype=float)
        rho_val, p_val = stats.spearmanr(x_arr, y_arr)
        r_val, _ = stats.pearsonr(x_arr, y_arr)
        if np.isnan(rho_val):
            rho_val, p_val = 0.0, 1.0
        if np.isnan(r_val):
            r_val = 0.0
        diff_nao_linear = abs(abs(float(rho_val)) - abs(float(r_val)))

        linhas.append({
            "variavel": col,
            "score": round(float(abs(rho_val)), 4),
            "valor_metrica": round(float(rho_val), 4),
            "p_value": round(float(p_val), 4),
            "diferenca_pearson": round(float(diff_nao_linear), 4),
            "classificacao": _classificar_spearman(float(rho_val), float(p_val)),
        })

    linhas.sort(key=lambda item: (item["score"], -item["p_value"]), reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    lider = ranking[0]
    maior_divergencia = max(ranking, key=lambda r: r["diferenca_pearson"])

    interpretacao = (
        f"Pela Correlação de Spearman (postos) para {alvo} ({rotulo_variavel(alvo)}), a variável Top 1 "
        f"é {lider['variavel']} ({lider['nome']}) com ρ = {lider['valor_metrica']:.4f} (p = {lider['p_value']:.4f}). "
        f"O Top 3 monotônico é composto por {', '.join(pacote['top_3'])}. "
        f"A maior diferença entre Spearman e Pearson ocorreu em {maior_divergencia['variavel']} "
        f"(Δ = {maior_divergencia['diferenca_pearson']:.4f}), sinalizando presença de assimetria, outliers ou curvatura monotônica."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Correlação ρ (Spearman)",
        "metrica_unidade": "adimensional (−1 a +1)",
        "direcao_melhor": "maior |ρ|",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
