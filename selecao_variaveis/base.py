"""Contratos comuns, catálogo de variáveis e pré-processamento do Projeto 3.

Centraliza metadados, unidades, detecção de redundâncias/leakage e geração
padronizada de cortes Top 3, Top 5 e Top 10 para os módulos independentes.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


METADADOS_VARIAVEIS: dict[str, dict[str, str]] = {
    "PTS": {"nome": "Pontos", "unidade": "pontos/jogo", "categoria": "Pontuação"},
    "AST": {"nome": "Assistências", "unidade": "assistências/jogo", "categoria": "Criação"},
    "REB": {"nome": "Rebotes totais", "unidade": "rebotes/jogo", "categoria": "Rebotes"},
    "OREB": {"nome": "Rebotes ofensivos", "unidade": "rebotes/jogo", "categoria": "Rebotes"},
    "DREB": {"nome": "Rebotes defensivos", "unidade": "rebotes/jogo", "categoria": "Rebotes"},
    "FGM": {"nome": "Arremessos convertidos", "unidade": "arremessos/jogo", "categoria": "Arremessos"},
    "FGA": {"nome": "Arremessos tentados", "unidade": "arremessos/jogo", "categoria": "Arremessos"},
    "FG_PCT": {"nome": "Aproveitamento de quadra", "unidade": "fração (0–1)", "categoria": "Eficiência"},
    "FG3M": {"nome": "Cestas de 3 convertidas", "unidade": "cestas 3P/jogo", "categoria": "Arremessos"},
    "FG3A": {"nome": "Arremessos de 3 tentados", "unidade": "tentativas 3P/jogo", "categoria": "Arremessos"},
    "FG3_PCT": {"nome": "Aproveitamento de 3 pontos", "unidade": "fração (0–1)", "categoria": "Eficiência"},
    "FTM": {"nome": "Lances livres convertidos", "unidade": "lances/jogo", "categoria": "Arremessos"},
    "FTA": {"nome": "Lances livres tentados", "unidade": "tentativas/jogo", "categoria": "Arremessos"},
    "FT_PCT": {"nome": "Aproveitamento de lances livres", "unidade": "fração (0–1)", "categoria": "Eficiência"},
    "STL": {"nome": "Roubos de bola", "unidade": "roubos/jogo", "categoria": "Defesa"},
    "BLK": {"nome": "Bloqueios (tocos)", "unidade": "bloqueios/jogo", "categoria": "Defesa"},
    "TOV": {"nome": "Erros de posse (turnovers)", "unidade": "erros/jogo", "categoria": "Posse"},
    "PF": {"nome": "Faltas pessoais", "unidade": "faltas/jogo", "categoria": "Disciplina"},
    "MIN": {"nome": "Minutos jogados", "unidade": "minutos/jogo", "categoria": "Tempo"},
}

ALVOS_DISPONIVEIS: list[str] = [
    "PTS",
    "AST",
    "REB",
    "FG3M",
    "STL",
    "BLK",
    "TOV",
    "PF",
    "FGM",
    "FG_PCT",
    "FTM",
]

COLUNAS_JOGO_NUMERICAS: list[str] = [
    "FGM",
    "FGA",
    "FG_PCT",
    "FG3M",
    "FG3A",
    "FG3_PCT",
    "FTM",
    "FTA",
    "FT_PCT",
    "OREB",
    "DREB",
    "REB",
    "AST",
    "STL",
    "BLK",
    "TOV",
    "PF",
    "MIN",
    "PTS",
]

# Colunas removidas sempre antes da seleção (identificadores ou leakage temporal de campanha)
COLUNAS_INADEQUADAS_FIXAS: list[dict[str, str]] = [
    {
        "variavel": "Team_ID / Game_ID",
        "problema": "Identificador arbitrário",
        "motivo": "Chaves técnicas sem significado estatístico para predição.",
        "tratamento": "Removidas antes da modelagem.",
    },
    {
        "variavel": "GAME_DATE / MATCHUP / TEAM_NAME",
        "problema": "Metadados textuais / temporais",
        "motivo": "Atributos categóricos/contextuais de identificação da partida.",
        "tratamento": "Usados apenas para filtragem, ordenação temporal e identificação.",
    },
    {
        "variavel": "W / L / W_PCT",
        "problema": "Data Leakage temporal (acumuladores)",
        "motivo": "Registram vitórias, derrotas e aproveitamento acumulados na temporada até o jogo.",
        "tratamento": "Excluídas da matriz X para evitar vazamento de informação futura/acumulada.",
    },
    {
        "variavel": "WL",
        "problema": "Data Leakage contemporâneo",
        "motivo": "Indica o resultado final (vitória/derrota) da própria partida que se deseja prever.",
        "tratamento": "Excluída como preditora de estatísticas do mesmo jogo.",
    },
]

# Identidades contábeis exatas por alvo (para o modo de prevenção estrita de leakage)
COMPONENTES_CONTABEIS_ALVO: dict[str, list[str]] = {
    # PTS = 2*FGM + FG3M + FTM; e FGM = FG_PCT*FGA, FG3M = FG3_PCT*FG3A, FTM = FT_PCT*FTA.
    # Sem remover os aproveitamentos, PTS é reconstruído por (aproveitamento × tentativas) e o R² fica ≈ 0,99.
    "PTS": ["FGM", "FG3M", "FTM", "FG_PCT", "FG3_PCT", "FT_PCT"],
    "REB": ["OREB", "DREB"],        # REB = OREB + DREB
    "FG_PCT": ["FGM", "FGA"],       # FG_PCT = FGM / FGA
    "FG3_PCT": ["FG3M", "FG3A"],    # FG3_PCT = FG3M / FG3A
    "FT_PCT": ["FTM", "FTA"],       # FT_PCT = FTM / FTA
    "FGM": ["PTS", "FG_PCT", "FGA"],
    "FG3M": ["FG3_PCT", "FG3A"],
    "FTM": ["FT_PCT", "FTA"],
}

MODOS_TRATAMENTO: dict[str, str] = {
    "sem_leakage_estrito": "Padrão — prevenção de Data Leakage (remove IDs, W/L/WL, OREB/DREB redundantes e os componentes da fórmula do alvo)",
    "tratado": "Sem prevenção de leakage algébrico (mantém componentes da fórmula do alvo — apenas para demonstrar o R² inflado)",
    "bruto": "Sem remoção de redundâncias internas (mantém OREB, DREB e REB juntos para inspecionar VIF=∞)",
}


MODO_PADRAO: str = "sem_leakage_estrito"


def rotulo_variavel(codigo: str) -> str:
    info = METADADOS_VARIAVEIS.get(codigo)
    return info["nome"] if info else codigo


def unidade_variavel(codigo: str) -> str:
    info = METADADOS_VARIAVEIS.get(codigo)
    return info["unidade"] if info else "unidade/jogo"


def preparar_matriz_selecao(
    df: pd.DataFrame,
    alvo: str,
    modo_tratamento: str = MODO_PADRAO,
) -> dict[str, Any]:
    """Constrói X (independentes) e y (alvo) aplicando o tratamento selecionado."""
    if alvo not in METADADOS_VARIAVEIS:
        raise ValueError(f"Variável alvo inválida: {alvo}")
    if modo_tratamento not in MODOS_TRATAMENTO:
        modo_tratamento = MODO_PADRAO

    df_limpo = df.copy()
    for col in COLUNAS_JOGO_NUMERICAS:
        if col in df_limpo.columns:
            df_limpo[col] = pd.to_numeric(df_limpo[col], errors="coerce")
    for col in ("FG_PCT", "FG3_PCT", "FT_PCT"):
        if col in df_limpo.columns:
            s = df_limpo[col]
            df_limpo[col] = s.where(s <= 1.0, s / 1000.0)

    candidatas = [c for c in COLUNAS_JOGO_NUMERICAS if c in df_limpo.columns and c != alvo]
    removidas_neste_modo: list[dict[str, str]] = []

    if modo_tratamento in ("tratado", "sem_leakage_estrito"):
        # Resolver colinearidade linear perfeita: REB = OREB + DREB
        if alvo != "REB" and all(c in candidatas for c in ("REB", "OREB", "DREB")):
            for sub in ("OREB", "DREB"):
                candidatas.remove(sub)
                removidas_neste_modo.append({
                    "variavel": sub,
                    "problema": "Redundância linear exata (Multicolinearidade perfeita)",
                    "motivo": f"REB = OREB + DREB gera dependência linear perfeita (VIF → ∞) quando mantidos juntos.",
                    "tratamento": "Removida antes da modelagem, preservando o agregado REB na seleção.",
                })

    if modo_tratamento == "sem_leakage_estrito":
        for comp in COMPONENTES_CONTABEIS_ALVO.get(alvo, []):
            if comp in candidatas:
                candidatas.remove(comp)
                removidas_neste_modo.append({
                    "variavel": comp,
                    "problema": "Data Leakage algébrico / identidade contábil do alvo",
                    "motivo": f"'{comp}' entra na fórmula que define o alvo '{alvo}' no mesmo jogo (diretamente ou como aproveitamento × tentativas).",
                    "tratamento": "Excluída no modo padrão para evitar R² artificialmente inflado e revelar preditores genuínos.",
                })

    # Remover colunas com variância zero no recorte (evita NaN em correlações)
    finais: list[str] = []
    for col in candidatas:
        if float(df_limpo[col].std(ddof=1)) > 1e-12:
            finais.append(col)
        else:
            removidas_neste_modo.append({
                "variavel": col,
                "problema": "Variância nula (constante no recorte)",
                "motivo": f"A variável '{col}' assumiu valor constante em todos os jogos do recorte selecionado.",
                "tratamento": "Descartada automaticamente por não fornecer poder discriminativo.",
            })

    subset = df_limpo[finais + [alvo]].dropna()
    X_df = subset[finais].astype(float).reset_index(drop=True)
    y_sr = subset[alvo].astype(float).reset_index(drop=True)

    return {
        "X": X_df,
        "y": y_sr,
        "variaveis_independentes": finais,
        "alvo": alvo,
        "n_observacoes": int(len(X_df)),
        "modo_tratamento": modo_tratamento,
        "removidas_neste_modo": removidas_neste_modo,
    }


def enriquecer_ranking(ranking: list[dict[str, Any]]) -> dict[str, Any]:
    """Padroniza posições, metadados e cortes Top 3, Top 5 e Top 10."""
    enriquecido: list[dict[str, Any]] = []
    for idx, item in enumerate(ranking, start=1):
        cod = item["variavel"]
        if idx <= 3:
            faixa_top = "Top 3"
        elif idx <= 5:
            faixa_top = "Top 5"
        elif idx <= 10:
            faixa_top = "Top 10"
        else:
            faixa_top = "Fora do Top 10"

        enriquecido.append({
            "posicao": idx,
            "variavel": cod,
            "nome": rotulo_variavel(cod),
            "unidade": unidade_variavel(cod),
            "faixa_top": faixa_top,
            **{k: v for k, v in item.items() if k != "variavel"},
        })

    return {
        "ranking": enriquecido,
        "top_3": [r["variavel"] for r in enriquecido[:3]],
        "top_5": [r["variavel"] for r in enriquecido[:5]],
        "top_10": [r["variavel"] for r in enriquecido[:10]],
    }
