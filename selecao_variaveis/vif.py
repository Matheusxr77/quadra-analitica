"""Módulo independente 4: VIF (Variance Inflation Factor).

Quantifica a multicolinearidade entre as variáveis independentes, medindo
o quanto a variância do coeficiente estimado de cada preditora é inflada pela
sua correlação múltipla (R²ⱼ) com as demais variáveis independentes.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "vif"
NOME_MODULO = "VIF (Variance Inflation Factor)"
CATEGORIA_MODULO = "Diagnóstico de multicolinearidade entre preditoras"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Baixa Colinearidade (Ideal)",
        "criterio": "1,00 ≤ VIF < 2,50",
        "significado": "Variável praticamente ortogonal às demais; coeficientes altamente estáveis e interpretáveis.",
    },
    {
        "faixa": "Top 5 / Aceitável",
        "criterio": "2,50 ≤ VIF < 5,00",
        "significado": "Colinearidade leve a moderada; perfeitamente utilizável na maioria dos modelos.",
    },
    {
        "faixa": "Alerta (Multicolinearidade Moderada/Alta)",
        "criterio": "5,00 ≤ VIF < 10,00",
        "significado": "Inflação relevante da variância dos coeficientes; avaliar remoção ou regularização (LASSO/Ridge).",
    },
    {
        "faixa": "Crítica / Redundante",
        "criterio": "VIF ≥ 10,00 (ou → ∞)",
        "significado": "Multicolinearidade severa ou dependência linear exata; forte candidata à eliminação.",
    },
]


def _classificar_vif(vif_val: float) -> str:
    if vif_val >= 100.0:
        return "Colinearidade severa / quase exata (VIF ≥ 100)"
    if vif_val >= 10.0:
        return "Multicolinearidade crítica (VIF ≥ 10)"
    if vif_val >= 5.0:
        return "Multicolinearidade moderada/alta (5 ≤ VIF < 10)"
    if vif_val >= 2.5:
        return "Colinearidade leve (2,5 ≤ VIF < 5)"
    return "Baixa colinearidade / Ideal (VIF < 2,5)"


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Calcula VIF_j = 1 / (1 - R²_j) para cada preditora j em relação às demais."""
    colunas = list(X.columns)
    X_arr = X.to_numpy(dtype=float)

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(colunas):
        outras = [j for j in range(len(colunas)) if j != idx]
        if not outras:
            r2_j = 0.0
            vif_val = 1.0
        else:
            reg = LinearRegression().fit(X_arr[:, outras], X_arr[:, idx])
            r2_j = float(reg.score(X_arr[:, outras], X_arr[:, idx]))
            r2_j = max(0.0, min(0.9999, r2_j))
            vif_val = 1.0 / (1.0 - r2_j)

        tolerancia = max(0.0001, 1.0 - r2_j)
        linhas.append({
            "variavel": col,
            "score": round(float(tolerancia), 4),  # Menor VIF = maior tolerância (1/VIF) = melhor posição
            "valor_metrica": round(float(min(vif_val, 999.99)), 2),
            "r2_auxiliar": round(float(r2_j), 4),
            "tolerancia": round(float(tolerancia), 4),
            "problematica": vif_val >= 10.0,
            "alerta": 5.0 <= vif_val < 10.0,
            "classificacao": _classificar_vif(float(vif_val)),
        })

    # Ranking de estabilidade estrutural: do MENOR VIF (mais limpa) para o MAIOR VIF (mais redundante)
    linhas.sort(key=lambda item: item["valor_metrica"])
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    criticas = [r for r in ranking if r["problematica"]]
    alertas = [r for r in ranking if r["alerta"]]
    mais_limpa = ranking[0]
    pior = ranking[-1]

    interpretacao = (
        f"Na auditoria de multicolinearidade (VIF) das preditoras candidatas para o alvo {alvo} ({rotulo_variavel(alvo)}), "
        f"a variável mais independente (menor VIF) é {mais_limpa['variavel']} (VIF = {mais_limpa['valor_metrica']:.2f}), "
        f"enquanto o maior grau de colinearidade ocorre em {pior['variavel']} (VIF = {pior['valor_metrica']:.2f}). "
        f"Foram detectadas {len(criticas)} variável(is) com VIF crítico (≥ 10) e {len(alertas)} em faixa de alerta (5 a 10). "
        f"Variáveis com VIF elevado inflam a variância dos coeficientes em regressões clássicas e devem ser tratadas ou regularizadas."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "VIF (Fator de Inflação de Variância)",
        "metrica_unidade": "fator adimensional (≥ 1,00; menor = menos colinear)",
        "direcao_melhor": "menor VIF (maior independência)",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "qtd_criticas": len(criticas),
        "qtd_alertas": len(alertas),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
