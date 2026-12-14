"""Pacote modular do Projeto 3: Seleção de Variáveis Independentes (Feature Selection).

Cada técnica está implementada em um módulo independente e exposta em um
registro unificado para execução individual, comparação e ranking híbrido.
"""

from __future__ import annotations

from typing import Any, Callable

import pandas as pd

from selecao_variaveis import (
    base,
    diagnostico,
    hibrido,
    lasso,
    mutual_information,
    pearson,
    permutation,
    random_forest,
    significancia,
    spearman,
    vif,
)

MODULOS_INDEPENDENTES: dict[str, dict[str, Any]] = {
    pearson.ID_MODULO: {"nome": pearson.NOME_MODULO, "executar": pearson.executar},
    spearman.ID_MODULO: {"nome": spearman.NOME_MODULO, "executar": spearman.executar},
    significancia.ID_MODULO: {"nome": significancia.NOME_MODULO, "executar": significancia.executar},
    vif.ID_MODULO: {"nome": vif.NOME_MODULO, "executar": vif.executar},
    mutual_information.ID_MODULO: {"nome": mutual_information.NOME_MODULO, "executar": mutual_information.executar},
    random_forest.ID_MODULO: {"nome": random_forest.NOME_MODULO, "executar": random_forest.executar},
    lasso.ID_MODULO: {"nome": lasso.NOME_MODULO, "executar": lasso.executar},
    permutation.ID_MODULO: {"nome": permutation.NOME_MODULO, "executar": permutation.executar},
}

ORDEM_MODULOS: list[str] = list(MODULOS_INDEPENDENTES.keys())


def executar_modulo_individual(
    df: pd.DataFrame,
    alvo: str,
    modulo_id: str,
    modo_tratamento: str = base.MODO_PADRAO,
) -> dict[str, Any]:
    """Executa um único módulo independente de seleção de variáveis."""
    if modulo_id not in MODULOS_INDEPENDENTES:
        raise ValueError(f"Módulo de seleção desconhecido: {modulo_id}")
    prep = base.preparar_matriz_selecao(df, alvo=alvo, modo_tratamento=modo_tratamento)
    fn: Callable[[pd.DataFrame, pd.Series, str], dict[str, Any]] = MODULOS_INDEPENDENTES[modulo_id]["executar"]
    resultado = fn(prep["X"], prep["y"], alvo)
    resultado["n_observacoes"] = prep["n_observacoes"]
    resultado["modo_tratamento"] = prep["modo_tratamento"]
    resultado["removidas_neste_modo"] = prep["removidas_neste_modo"]
    return resultado


def executar_todos_modulos(
    df: pd.DataFrame,
    alvo: str,
    modo_tratamento: str = base.MODO_PADRAO,
) -> dict[str, Any]:
    """Executa todos os 8 módulos independentes sobre o mesmo recorte preparado."""
    prep = base.preparar_matriz_selecao(df, alvo=alvo, modo_tratamento=modo_tratamento)
    X_df = prep["X"]
    y_sr = prep["y"]

    resultados: dict[str, dict[str, Any]] = {}
    for mod_id in ORDEM_MODULOS:
        fn = MODULOS_INDEPENDENTES[mod_id]["executar"]
        resultados[mod_id] = fn(X_df, y_sr, alvo)

    auditoria = diagnostico.auditar_problemas_selecao(
        df_bruto_time=df,
        X=X_df,
        y=y_sr,
        alvo=alvo,
        resultados_modulos=resultados,
        removidas_neste_modo=prep["removidas_neste_modo"],
        modo_tratamento=prep["modo_tratamento"],
    )

    return {
        "alvo": alvo,
        "alvo_nome": base.rotulo_variavel(alvo),
        "alvo_unidade": base.unidade_variavel(alvo),
        "n_observacoes": prep["n_observacoes"],
        "n_variaveis_independentes": len(prep["variaveis_independentes"]),
        "variaveis_independentes": prep["variaveis_independentes"],
        "modo_tratamento": prep["modo_tratamento"],
        "modos_disponiveis": base.MODOS_TRATAMENTO,
        "removidas_neste_modo": prep["removidas_neste_modo"],
        "modulos": resultados,
        "ordem_modulos": ORDEM_MODULOS,
        "diagnostico": auditoria,
    }


__all__ = [
    "MODULOS_INDEPENDENTES",
    "ORDEM_MODULOS",
    "base",
    "diagnostico",
    "hibrido",
    "executar_modulo_individual",
    "executar_todos_modulos",
]
