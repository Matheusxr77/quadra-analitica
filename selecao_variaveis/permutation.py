"""Módulo independente 8: Permutation Importance (Importância por Permutação).

Mede a queda no R² preditivo de um modelo não linear (Random Forest) em conjunto
de validação holdout quando os valores de cada variável são embaralhados
aleatoriamente — método agnóstico de modelo citado na tabela de comparação da pág. 5.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel, unidade_variavel


ID_MODULO = "permutation"
NOME_MODULO = "Permutation Importance"
CATEGORIA_MODULO = "Método agnóstico baseado em perturbação preditiva (holdout)"

TABELA_CRITERIOS: list[dict[str, str]] = [
    {
        "faixa": "Top 1 / Essencial",
        "criterio": "ΔR² ≥ 0,15 ao permutar a variável",
        "significado": "Embaralhar a variável degrada severamente a previsão fora da amostra.",
    },
    {
        "faixa": "Top 3 / Top 5 (Relevante)",
        "criterio": "0,03 ≤ ΔR² < 0,15",
        "significado": "Impacto mensurável e consistente sobre a generalização do modelo.",
    },
    {
        "faixa": "Top 10 (Discreta)",
        "criterio": "0,005 ≤ ΔR² < 0,03",
        "significado": "Contribuição pequena; pode estar parcialmente compensada por variáveis correlacionadas.",
    },
    {
        "faixa": "Sem impacto / Ruído",
        "criterio": "ΔR² < 0,005 (ou negativo)",
        "significado": "Permutar a variável não prejudica (ou até melhora) o desempenho em validação.",
    },
]


def _classificar_perm(imp: float) -> str:
    if imp >= 0.15:
        return "Essencial para generalização (ΔR² ≥ 0,15)"
    if imp >= 0.03:
        return "Relevante em validação (0,03 ≤ ΔR² < 0,15)"
    if imp >= 0.005:
        return "Contribuição discreta (0,005 ≤ ΔR² < 0,03)"
    return "Sem impacto positivo fora da amostra (ΔR² < 0,005)"


def _importancia_por_permutacao(
    modelo: RandomForestRegressor,
    X_val: np.ndarray,
    y_val: np.ndarray,
    n_repeticoes: int = 15,
    semente: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Queda média de R² ao embaralhar cada coluna (mesma definição de sklearn.permutation_importance).

    Todas as cópias permutadas são empilhadas e previstas numa única chamada a
    ``predict``: o resultado é o mesmo do laço coluna a coluna, mas evita
    centenas de passagens pelas 120 árvores (crítico na CPU compartilhada do Render).
    """
    rng = np.random.RandomState(semente)
    n, p = X_val.shape
    r2_base = r2_score(y_val, modelo.predict(X_val))

    blocos = np.empty((p, n_repeticoes, n, p), dtype=float)
    for j in range(p):
        for r in range(n_repeticoes):
            copia = X_val.copy()
            copia[:, j] = X_val[rng.permutation(n), j]
            blocos[j, r] = copia
    previsoes = modelo.predict(blocos.reshape(-1, p)).reshape(p, n_repeticoes, n)

    quedas = np.empty((p, n_repeticoes), dtype=float)
    for j in range(p):
        for r in range(n_repeticoes):
            quedas[j, r] = r2_base - r2_score(y_val, previsoes[j, r])
    return quedas.mean(axis=1), quedas.std(axis=1)


def executar(X: pd.DataFrame, y: pd.Series, alvo: str) -> dict[str, Any]:
    """Executa Permutation Importance em validação holdout (75% treino / 25% validação)."""
    X_arr = X.to_numpy(dtype=float)
    y_arr = y.to_numpy(dtype=float)

    X_tr, X_val, y_tr, y_val = train_test_split(
        X_arr, y_arr, test_size=0.25, random_state=42
    )
    modelo = RandomForestRegressor(
        n_estimators=120,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=1,
    )
    modelo.fit(X_tr, y_tr)
    r2_val = float(modelo.score(X_val, y_val))

    importancias_media, importancias_dp = _importancia_por_permutacao(
        modelo, X_val, y_val, n_repeticoes=15, semente=42
    )

    linhas: list[dict[str, Any]] = []
    for idx, col in enumerate(X.columns):
        media_imp = float(importancias_media[idx])
        dp_imp = float(importancias_dp[idx])
        linhas.append({
            "variavel": col,
            "score": round(max(0.0, media_imp), 4),
            "valor_metrica": round(media_imp, 4),
            "desvio_padrao": round(dp_imp, 4),
            "classificacao": _classificar_perm(media_imp),
        })

    linhas.sort(key=lambda item: item["valor_metrica"], reverse=True)
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    lider = ranking[0]
    positivas = sum(1 for r in ranking if r["valor_metrica"] >= 0.005)

    interpretacao = (
        f"Pela Permutation Importance em validação holdout (25% dos jogos, R² de validação = {r2_val:.4f}, "
        f"15 permutações por variável) para {alvo} ({rotulo_variavel(alvo)}), {positivas} variável(is) "
        f"causaram queda relevante de desempenho ao serem embaralhadas. "
        f"O Top 1 é {lider['variavel']} ({lider['nome']}), cuja permutação reduziu o R² em "
        f"{lider['valor_metrica']:.4f} (± {lider['desvio_padrao']:.4f}). Top 3: {', '.join(pacote['top_3'])}."
    )

    return {
        "id": ID_MODULO,
        "nome": NOME_MODULO,
        "categoria": CATEGORIA_MODULO,
        "metrica_nome": "Queda Média de R² (ΔR²)",
        "metrica_unidade": "ΔR² em validação holdout",
        "direcao_melhor": "maior ΔR²",
        "alvo": alvo,
        "alvo_unidade": unidade_variavel(alvo),
        "r2_validacao": round(r2_val, 4),
        "criterios": TABELA_CRITERIOS,
        "interpretacao": interpretacao,
        **pacote,
    }
