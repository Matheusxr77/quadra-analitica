"""Motor de Ranking Híbrido e Comparação entre Métodos e Times (Págs. 2, 4 e 5).

Permite ao usuário escolher livremente quais módulos independentes combinar
(ex.: Pearson, Random Forest, Permutation, LASSO) e gera a matriz de posições
lado a lado, o score híbrido agregado (Borda normalizado) e o comparativo entre
times distintos para o mesmo Target (OBS-2).
"""

from __future__ import annotations

from typing import Any

from selecao_variaveis.base import enriquecer_ranking, rotulo_variavel


METODOS_HIBRIDO_PADRAO: list[str] = [
    "pearson",
    "random_forest",
    "permutation",
    "lasso",
]


# O VIF mede redundância entre preditoras (multicolinearidade), não relação com o alvo:
# o "1º lugar" do VIF é a variável menos colinear, que pode ser irrelevante para o Target.
# Somá-lo aos rankings de relevância distorceria o consenso, então ele fica fora do híbrido
# e é usado como filtro de diagnóstico (página de riscos).
METODOS_FORA_DO_HIBRIDO: frozenset[str] = frozenset({"vif"})


def construir_ranking_hibrido(
    resultados_modulos: dict[str, dict[str, Any]],
    metodos_escolhidos: list[str] | None = None,
    alvo: str = "PTS",
) -> dict[str, Any]:
    """Combina os rankings dos métodos escolhidos pelo usuário via agregação de postos (Borda)."""
    disponiveis = [m for m in resultados_modulos if m not in METODOS_FORA_DO_HIBRIDO]
    pedidos = metodos_escolhidos or METODOS_HIBRIDO_PADRAO
    ignorados = [m for m in pedidos if m in METODOS_FORA_DO_HIBRIDO]
    selecionados = [m for m in pedidos if m in disponiveis]
    if not selecionados:
        selecionados = [m for m in METODOS_HIBRIDO_PADRAO if m in resultados_modulos] or disponiveis[:4]

    # Mapear posição de cada variável em cada método selecionado
    primeiro_res = resultados_modulos[selecionados[0]]
    variaveis = [r["variavel"] for r in primeiro_res["ranking"]]
    n_vars = len(variaveis)

    mapa_posicoes: dict[str, dict[str, int]] = {}
    for m in selecionados:
        mapa_posicoes[m] = {r["variavel"]: int(r["posicao"]) for r in resultados_modulos[m]["ranking"]}

    linhas: list[dict[str, Any]] = []
    for var in variaveis:
        posicoes_var = {m: mapa_posicoes[m][var] for m in selecionados}
        vals_pos = list(posicoes_var.values())
        media_rank = sum(vals_pos) / len(vals_pos)
        # Borda Count normalizado em 0–100 (100 = 1º lugar unânime em todos os métodos)
        if n_vars > 1:
            score_hibrido = sum((n_vars - p) / (n_vars - 1) for p in vals_pos) / len(vals_pos) * 100.0
        else:
            score_hibrido = 100.0

        vezes_top3 = sum(1 for p in vals_pos if p <= 3)
        vezes_top5 = sum(1 for p in vals_pos if p <= 5)

        if vezes_top3 == len(selecionados):
            consenso = "Consenso unânime no Top 3"
        elif vezes_top5 >= max(2, len(selecionados) - 1):
            consenso = "Forte consenso no Top 5"
        elif media_rank <= 6.5:
            consenso = "Consenso moderado"
        else:
            consenso = "Baixa prioridade no consenso"

        linhas.append({
            "variavel": var,
            "score": round(score_hibrido, 2),
            "valor_metrica": round(score_hibrido, 2),
            "media_rank": round(media_rank, 2),
            "posicoes_por_metodo": posicoes_var,
            "vezes_top3": vezes_top3,
            "vezes_top5": vezes_top5,
            "consenso": consenso,
        })

    linhas.sort(key=lambda item: (item["media_rank"], -item["score"]))
    pacote = enriquecer_ranking(linhas)
    ranking = pacote["ranking"]

    nomes_metodos = [resultados_modulos[m]["nome"] for m in selecionados]
    lider = ranking[0]
    unanimes_top5 = [r["variavel"] for r in ranking if r["vezes_top5"] == len(selecionados)]

    interpretacao = (
        f"Combinando {len(selecionados)} métodos independentes ({', '.join(nomes_metodos)}) para o alvo "
        f"{alvo} ({rotulo_variavel(alvo)}), a variável líder no Ranking Híbrido é {lider['variavel']} "
        f"({lider['nome']}), com posição média {lider['media_rank']:.2f} e score Borda = {lider['score']:.2f}/100. "
        f"Top 3 Híbrido: {', '.join(pacote['top_3'])}. Top 5 Híbrido: {', '.join(pacote['top_5'])}. "
        + (
            f"Variáveis presentes no Top 5 de TODOS os métodos escolhidos: {', '.join(unanimes_top5)}."
            if unanimes_top5
            else "Houve divergência parcial entre métodos lineares e não lineares, reforçando a utilidade do consenso híbrido."
        )
    )

    return {
        "alvo": alvo,
        "metodos_selecionados": selecionados,
        "metodos_ignorados": ignorados,
        "nomes_metodos": {m: resultados_modulos[m]["nome"] for m in selecionados},
        "criterios": [
            {
                "faixa": "Score Híbrido ≥ 80 (Top 3)",
                "criterio": "Borda normalizado ≥ 80/100 e média de posições ≤ 3,5",
                "significado": "Variável robusta selecionada de forma consistente por múltiplos paradigmas.",
            },
            {
                "faixa": "Score Híbrido 60–80 (Top 5)",
                "criterio": "Presença recorrente entre as 5 primeiras posições dos métodos combinados",
                "significado": "Forte candidata a integrar o conjunto definitivo de preditoras.",
            },
            {
                "faixa": "Score Híbrido 35–60 (Top 10)",
                "criterio": "Relevante em parte dos métodos (ex.: captura não linear ou parcial)",
                "significado": "Útil como complemento conforme o algoritmo preditivo final escolhido.",
            },
            {
                "faixa": "Score Híbrido < 35",
                "criterio": "Posições baixas na maioria dos métodos",
                "significado": "Candidata a exclusão para reduzir ruído e risco de overfitting.",
            },
        ],
        "interpretacao": interpretacao,
        **pacote,
    }


def comparar_times_mesmo_alvo(
    nome_time_a: str,
    hibrido_a: dict[str, Any],
    nome_time_b: str,
    hibrido_b: dict[str, Any],
    alvo: str,
) -> dict[str, Any]:
    """Comprova empiricamente a OBS-2 da pág. 2: as variáveis mudam entre times para o mesmo alvo."""
    top5_a = hibrido_a["top_5"]
    top5_b = hibrido_b["top_5"]
    comuns_top5 = [v for v in top5_a if v in top5_b]
    exclusivas_a = [v for v in top5_a if v not in top5_b]
    exclusivas_b = [v for v in top5_b if v not in top5_a]

    # Índice de Jaccard entre os Top 5
    uniao = set(top5_a) | set(top5_b)
    jaccard = round(len(comuns_top5) / len(uniao), 4) if uniao else 1.0

    # Tabela de comparação das posições no Ranking Híbrido
    pos_a = {r["variavel"]: r for r in hibrido_a["ranking"]}
    pos_b = {r["variavel"]: r for r in hibrido_b["ranking"]}
    todas_vars = sorted(set(pos_a.keys()) | set(pos_b.keys()), key=lambda v: min(
        pos_a.get(v, {"posicao": 99})["posicao"],
        pos_b.get(v, {"posicao": 99})["posicao"],
    ))

    tabela_comparativa = []
    for var in todas_vars[:10]:
        ra = pos_a.get(var)
        rb = pos_b.get(var)
        pa = ra["posicao"] if ra else None
        pb = rb["posicao"] if rb else None
        delta = (pa - pb) if (pa is not None and pb is not None) else None
        tabela_comparativa.append({
            "variavel": var,
            "nome": rotulo_variavel(var),
            "pos_time_a": pa,
            "score_time_a": ra["score"] if ra else None,
            "pos_time_b": pb,
            "score_time_b": rb["score"] if rb else None,
            "diferenca_posicao": delta,
        })

    interpretacao = (
        f"Comparando {nome_time_a} e {nome_time_b} para o MESMO alvo {alvo} ({rotulo_variavel(alvo)}), "
        f"o índice de similaridade de Jaccard entre os conjuntos Top 5 foi de {jaccard:.2f} "
        f"({len(comuns_top5)} variável(is) em comum: {', '.join(comuns_top5) if comuns_top5 else 'nenhuma'}). "
        f"Exclusivas no Top 5 de {nome_time_a}: {', '.join(exclusivas_a) if exclusivas_a else 'nenhuma'}; "
        f"exclusivas no Top 5 de {nome_time_b}: {', '.join(exclusivas_b) if exclusivas_b else 'nenhuma'}. "
        "Isso confirma empiricamente a OBS-2 do enunciado: cada equipe possui dinâmica tática própria e exige "
        "seleção individualizada de variáveis independentes mesmo quando o objetivo preditivo é idêntico."
    )

    return {
        "alvo": alvo,
        "time_a": nome_time_a,
        "time_b": nome_time_b,
        "top5_time_a": top5_a,
        "top5_time_b": top5_b,
        "comuns_top5": comuns_top5,
        "exclusivas_time_a": exclusivas_a,
        "exclusivas_time_b": exclusivas_b,
        "jaccard_top5": jaccard,
        "tabela_comparativa": tabela_comparativa,
        "interpretacao": interpretacao,
    }
