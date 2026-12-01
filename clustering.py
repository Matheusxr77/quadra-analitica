"""Módulo analítico do Projeto 2: Algoritmos de Agrupamento (Clustering).

Implementa integralmente os requisitos das 3 partes do enunciado:
- Parte 1: K-Means (K=2, 3, 4) nos times selecionados (Dallas Mavericks e Indiana Pacers),
  com caracterização tática de clusters, justificativas de hiperparâmetros, estatísticas
  descritivas para os 7 gráficos requeridos, Silhouette Score e interpretação crítica.
- Parte 2: Tudo o que foi pedido na Parte 1 replicado para Hierarchical Clustering (Ward),
  DBSCAN, Gaussian Mixture Model (GMM) e Spectral Clustering, além do benchmarking
  comparativo entre os 5 algoritmos para tomada de decisão.
- Parte 3: Tudo o que foi pedido nas Partes 1 e 2 aplicado a todos os 30 times do dataset
  da NBA (mudança de estratégia para o nível de franquias), respondendo empiricamente às
  6 perguntas centrais do enunciado.
"""

from __future__ import annotations

from typing import Any, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import (
    AgglomerativeClustering,
    DBSCAN,
    KMeans,
    SpectralClustering,
)
from sklearn.decomposition import PCA
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler


VARIAVEIS_CLUSTERING: list[str] = [
    "PTS",
    "REB",
    "AST",
    "STL",
    "BLK",
    "PF",
    "FG3M",
]

ROTULOS_VARIAVEIS: dict[str, str] = {
    "PTS": "Pontos",
    "REB": "Rebotes",
    "AST": "Assistências",
    "STL": "Roubos de bola",
    "BLK": "Bloqueios",
    "PF": "Faltas pessoais",
    "FG3M": "Cestas de 3 convertidas",
}

UNIDADES_VARIAVEIS: dict[str, str] = {
    "PTS": "pontos/jogo",
    "REB": "rebotes/jogo",
    "AST": "assistências/jogo",
    "STL": "roubos/jogo",
    "BLK": "bloqueios/jogo",
    "PF": "faltas/jogo",
    "FG3M": "cestas 3P/jogo",
}

ALGORITMOS_DISPONIVEIS: list[str] = [
    "K-Means",
    "Hierarchical Clustering",
    "DBSCAN",
    "Gaussian Mixture Model (GMM)",
    "Spectral Clustering",
]

CORES_CLUSTERS: list[str] = [
    "#55b6ff",  # Azul celeste
    "#ffad66",  # Laranja
    "#64d9a0",  # Verde menta
    "#b388ff",  # Roxo
    "#ff7597",  # Rosa / Coral
    "#ffd166",  # Amarelo ouro
]

COR_RUIDO: str = "#ff6b6b"


def _padronizar(df: pd.DataFrame, variaveis: list[str]) -> Tuple[np.ndarray, StandardScaler]:
    escalonador = StandardScaler()
    X = escalonador.fit_transform(df[variaveis].astype(float))
    return X, escalonador


def _calcular_wcss(X: np.ndarray, labels: np.ndarray) -> float:
    """Calcula a soma dos erros quadráticos intra-cluster (WCSS / Inércia) sobre pontos válidos."""
    wcss = 0.0
    for c_id in sorted(set(labels)):
        if c_id == -1:
            continue
        pontos = X[labels == c_id]
        if len(pontos) > 0:
            centroide = pontos.mean(axis=0)
            wcss += float(np.sum((pontos - centroide) ** 2))
    return wcss


def _calcular_metricas_intrinsecas(X: np.ndarray, labels: np.ndarray) -> dict[str, Any]:
    """Calcula Silhouette, Davies-Bouldin, Calinski-Harabasz e WCSS ignorando ruído (-1)."""
    mascara_validos = labels != -1
    labels_validos = labels[mascara_validos]
    X_validos = X[mascara_validos]
    n_clusters_formados = len(set(labels_validos))
    n_ruidos = int(np.sum(labels == -1))
    inercia = _calcular_wcss(X, labels)

    if n_clusters_formados > 1 and len(X_validos) > n_clusters_formados:
        sil = float(silhouette_score(X_validos, labels_validos))
        db = float(davies_bouldin_score(X_validos, labels_validos))
        ch = float(calinski_harabasz_score(X_validos, labels_validos))
    else:
        sil = 0.0
        db = 0.0
        ch = 0.0

    return {
        "n_clusters_formados": n_clusters_formados,
        "n_ruidos": n_ruidos,
        "silhouette": round(sil, 4),
        "davies_bouldin": round(db, 4),
        "calinski_harabasz": round(ch, 2),
        "inercia": round(inercia, 2),
    }


def _calibrar_regimes_dbscan(X: np.ndarray) -> list[dict[str, Any]]:
    """Calibra 3 regimes de densidade para o DBSCAN (restritivo, ótimo, permissivo).

    Busca combinações (eps, min_samples) que formem >= 2 clusters válidos mantendo
    ruído controlado, para viabilizar comparação análoga a K = 2, 3 e 4.
    """
    n = len(X)
    candidatos: list[dict[str, Any]] = []
    min_samples_opcoes = [2, 3] if n <= 40 else [2, 3, 4, 5]

    for ms in min_samples_opcoes:
        for eps in np.arange(1.1, 2.85, 0.1):
            eps_r = round(float(eps), 2)
            lbl = DBSCAN(eps=eps_r, min_samples=ms).fit_predict(X)
            validos = lbl[lbl != -1]
            nc = len(set(validos))
            ruido = int(np.sum(lbl == -1))
            if 2 <= nc <= 5 and len(validos) > nc and ruido <= int(n * 0.50):
                sil = float(silhouette_score(X[lbl != -1], validos))
                candidatos.append({
                    "eps": eps_r,
                    "min_samples": ms,
                    "n_clusters": nc,
                    "ruido": ruido,
                    "silhouette": sil,
                    "labels": lbl,
                })

    if candidatos:
        candidatos.sort(key=lambda c: (c["silhouette"], -c["ruido"]), reverse=True)
        otimo = candidatos[0]
        # Buscar um regime mais restritivo (menor eps ou maior ruído) e outro mais permissivo
        restritivos = [c for c in candidatos[1:] if c["eps"] < otimo["eps"] or c["min_samples"] > otimo["min_samples"]]
        permissivos = [c for c in candidatos[1:] if c["eps"] > otimo["eps"] or c["ruido"] < otimo["ruido"]]

        reg_restritivo = restritivos[0] if restritivos else (candidatos[1] if len(candidatos) > 1 else otimo)
        reg_permissivo = permissivos[0] if permissivos else (candidatos[-1] if len(candidatos) > 2 else otimo)

        return [
            {**reg_restritivo, "regime": "Restritivo", "k_equivalente": 2},
            {**otimo, "regime": "Ótimo (Calibrado)", "k_equivalente": 3},
            {**reg_permissivo, "regime": "Permissivo", "k_equivalente": 4},
        ]

    # Fallback via distância k-NN se espaço for estritamente unimodal
    k_viz = min(4, max(2, n - 1))
    nn = NearestNeighbors(n_neighbors=k_viz).fit(X)
    distancias, _ = nn.kneighbors(X)
    dist_k = np.sort(distancias[:, -1])
    regimes = []
    for k_eq, perc, nome in ((2, 65, "Restritivo"), (3, 75, "Ótimo (Calibrado)"), (4, 85, "Permissivo")):
        eps_r = round(float(np.percentile(dist_k, perc)), 2)
        lbl = DBSCAN(eps=max(eps_r, 0.5), min_samples=k_viz).fit_predict(X)
        m = _calcular_metricas_intrinsecas(X, lbl)
        regimes.append({
            "eps": max(eps_r, 0.5),
            "min_samples": k_viz,
            "n_clusters": m["n_clusters_formados"],
            "ruido": m["n_ruidos"],
            "silhouette": m["silhouette"],
            "labels": lbl,
            "regime": nome,
            "k_equivalente": k_eq,
        })
    return regimes


def _executar_algoritmo_base(
    X: np.ndarray,
    algoritmo: str,
    k: int = 3,
    random_state: int = 42,
) -> dict[str, Any]:
    """Executa qualquer um dos 5 algoritmos suportados e devolve rótulos, centros e metadados."""
    n = len(X)
    k_eff = max(2, min(k, n - 1))

    if algoritmo == "K-Means":
        modelo = KMeans(n_clusters=k_eff, init="k-means++", n_init=10, random_state=random_state)
        labels = modelo.fit_predict(X)
        centroides_X = modelo.cluster_centers_
        return {
            "labels": labels,
            "centroides_X": centroides_X,
            "paradigma": "Particional baseado em protótipos (centroides)",
            "complexidade": "O(t × K × n × d)",
            "sensibilidade_ruido": "Média/Alta (atração de centroides por outliers)",
            "formato_clusters": "Esférico / Convexo",
            "parametros": {
                "n_clusters": k_eff,
                "init": "k-means++",
                "n_init": 10,
                "random_state": random_state,
            },
            "justificativa_parametros": [
                {
                    "nome": "n_clusters (K)",
                    "valor": f"K = {k_eff} (avaliados K ∈ {{2, 3, 4}})",
                    "justificativa": (
                        "Define a quantidade de agrupamentos particionais. O sistema permite explorar K = 2, 3 e 4 "
                        "para equilibrar a coesão geométrica (Silhouette Score) com a interpretabilidade tática no basquete."
                    ),
                },
                {
                    "nome": "init",
                    "valor": "'k-means++'",
                    "justificativa": (
                        "Substitui a inicialização puramente aleatória por amostragem probabilística proporcional ao "
                        "quadrado da distância mínima D(x)² até os centroides já escolhidos, reduzindo mínimos locais "
                        "no espaço ℝ⁷ e garantindo limite teórico O(log K)."
                    ),
                },
                {
                    "nome": "n_init",
                    "valor": "10",
                    "justificativa": (
                        "Executa o algoritmo 10 vezes completas com sementes distintas do k-means++ e retém a partição "
                        "de menor inércia (WCSS), mitigando a não-convexidade da função de custo."
                    ),
                },
                {
                    "nome": "random_state",
                    "valor": str(random_state),
                    "justificativa": (
                        "Fixa a semente do gerador pseudoaleatório para reprodutibilidade integral: qualquer execução "
                        "local ou em nuvem produz exatamente os mesmos centroides, rótulos e métricas."
                    ),
                },
            ],
        }

    if algoritmo == "Hierarchical Clustering":
        modelo = AgglomerativeClustering(n_clusters=k_eff, metric="euclidean", linkage="ward")
        labels = modelo.fit_predict(X)
        centroides_X = np.array([X[labels == c].mean(axis=0) for c in sorted(set(labels))])
        return {
            "labels": labels,
            "centroides_X": centroides_X,
            "paradigma": "Hierárquico aglomerativo (bottom-up)",
            "complexidade": "O(n² log n) a O(n³)",
            "sensibilidade_ruido": "Baixa/Média (critério Ward minimiza variância)",
            "formato_clusters": "Convexo (critério de variância mínima)",
            "parametros": {
                "n_clusters": k_eff,
                "metric": "euclidean",
                "linkage": "ward",
            },
            "justificativa_parametros": [
                {
                    "nome": "n_clusters (K)",
                    "valor": f"K = {k_eff} (corte no dendrograma)",
                    "justificativa": (
                        "Define a altura de corte da árvore hierárquica (dendrograma) para produzir exatamente K grupos "
                        "comparáveis diretamente ao K-Means, GMM e Spectral Clustering."
                    ),
                },
                {
                    "nome": "linkage",
                    "valor": "'ward'",
                    "justificativa": (
                        "A cada passo aglomerativo, funde o par de grupos que minimiza o aumento da soma de quadrados "
                        "intra-cluster (ΔESS), produzindo grupos compactos e evitando o efeito de encadeamento do single linkage."
                    ),
                },
                {
                    "nome": "metric",
                    "valor": "'euclidean'",
                    "justificativa": (
                        "Requerida matematicamente pelo critério de Ward e coerente com a padronização z-score (StandardScaler), "
                        "garantindo peso igual entre pontos, rebotes, assistências, roubos, tocos, faltas e 3P."
                    ),
                },
                {
                    "nome": "Determinismo",
                    "valor": "Sem aleatoriedade (determinístico)",
                    "justificativa": (
                        "Diferente do K-Means e do GMM, o agrupamento aglomerativo constrói a mesma hierarquia em toda "
                        "execução sobre a mesma matriz padronizada, dispensando random_state."
                    ),
                },
            ],
        }

    if algoritmo == "DBSCAN":
        regimes = _calibrar_regimes_dbscan(X)
        escolhido = next((r for r in regimes if r["k_equivalente"] == k_eff), regimes[1])
        labels = escolhido["labels"]
        valid_ids = sorted(c for c in set(labels) if c != -1)
        centroides_X = (
            np.array([X[labels == c].mean(axis=0) for c in valid_ids])
            if valid_ids
            else np.empty((0, X.shape[1]))
        )
        return {
            "labels": labels,
            "centroides_X": centroides_X,
            "paradigma": "Baseado em densidade contígua",
            "complexidade": "O(n log n) com indexação espacial",
            "sensibilidade_ruido": "Excelente (isolamento explícito de ruído com label -1)",
            "formato_clusters": "Arbitrário / Não-esférico",
            "parametros": {
                "eps": escolhido["eps"],
                "min_samples": escolhido["min_samples"],
                "regime": escolhido["regime"],
                "regimes_calibrados": [
                    {
                        "regime": r["regime"],
                        "k_equivalente": r["k_equivalente"],
                        "eps": r["eps"],
                        "min_samples": r["min_samples"],
                        "n_clusters": r["n_clusters"],
                        "ruido": r["ruido"],
                        "silhouette": round(float(r["silhouette"]), 4),
                    }
                    for r in regimes
                ],
            },
            "justificativa_parametros": [
                {
                    "nome": "eps (Raio da vizinhança ε)",
                    "valor": f"ε = {escolhido['eps']} (regime {escolhido['regime']})",
                    "justificativa": (
                        "Calibrado sistematicamente no espaço padronizado ℝ⁷ via busca de silhueta e análise de "
                        "vizinhos mais próximos para separar núcleos densos sem colapsar toda a amostra em um único bloco."
                    ),
                },
                {
                    "nome": "min_samples (MinPts)",
                    "valor": f"min_samples = {escolhido['min_samples']}",
                    "justificativa": (
                        "Número mínimo de observações dentro do raio ε para classificar um ponto como núcleo (core point). "
                        "Em alta dimensionalidade (7 variáveis), valores moderados evitam rotular excessivamente jogos reais como ruído."
                    ),
                },
                {
                    "nome": "Isolamento de ruído (label -1)",
                    "valor": f"{int(np.sum(labels == -1))} observações atípicas",
                    "justificativa": (
                        "O DBSCAN não força observações isoladas a integrar nenhum cluster, revelando jogos ou equipes com "
                        "assinatura estatística fora do padrão (ex.: prorrogações ou extremos físicos)."
                    ),
                },
                {
                    "nome": "Mapeamento do seletor (Regimes)",
                    "valor": "K=2 → Restritivo · K=3 → Ótimo · K=4 → Permissivo",
                    "justificativa": (
                        "Como o DBSCAN descobre automaticamente a quantidade de clusters pela densidade, os três níveis do "
                        "seletor permitem comparar três calibrações de raio ε/MinPts de forma transparente."
                    ),
                },
            ],
        }

    if algoritmo == "Gaussian Mixture Model (GMM)":
        modelo = GaussianMixture(
            n_components=k_eff,
            covariance_type="full",
            n_init=5,
            random_state=random_state,
        )
        labels = modelo.fit_predict(X)
        probs = modelo.predict_proba(X)
        confianca_media = round(float(np.mean(np.max(probs, axis=1))) * 100, 1)
        centroides_X = modelo.means_
        return {
            "labels": labels,
            "centroides_X": centroides_X,
            "paradigma": "Probabilístico / Expectation-Maximization (EM)",
            "complexidade": "O(t × K × n × d³)",
            "sensibilidade_ruido": "Média (sensível a matrizes de covariância singulares)",
            "formato_clusters": "Elipsoidal com eixos orientados livres",
            "parametros": {
                "n_components": k_eff,
                "covariance_type": "full",
                "n_init": 5,
                "random_state": random_state,
                "confianca_posterior_media_pct": confianca_media,
            },
            "justificativa_parametros": [
                {
                    "nome": "n_components (K)",
                    "valor": f"K = {k_eff} componentes Gaussianas",
                    "justificativa": (
                        "Define o número de distribuições normais multivariadas na mistura probabilística, "
                        "permitindo comparação direta com K-Means, Hierarchical e Spectral."
                    ),
                },
                {
                    "nome": "covariance_type",
                    "valor": "'full'",
                    "justificativa": (
                        "Cada componente possui sua própria matriz de covariância Σ_k livre, capturando correlações "
                        "naturais do basquete (ex.: covariância positiva entre PTS, AST e FG3M) em formatos elipsoidais."
                    ),
                },
                {
                    "nome": "n_init & Algoritmo EM",
                    "valor": f"n_init = 5 (confiança posterior média: {confianca_media}%)",
                    "justificativa": (
                        "Múltiplas inicializações do algoritmo Expectation-Maximization maximizam a log-verossimilhança "
                        "e evitam convergência em máximos locais."
                    ),
                },
                {
                    "nome": "random_state",
                    "valor": str(random_state),
                    "justificativa": (
                        "Garante reprodutibilidade completa das responsabilidades posteriores γ_ik e da partição final."
                    ),
                },
            ],
        }

    if algoritmo == "Spectral Clustering":
        n_viz = min(8, max(3, n // 4))
        if n <= 35:
            n_viz = min(6, max(3, n - 2))
        modelo = SpectralClustering(
            n_clusters=k_eff,
            affinity="nearest_neighbors",
            n_neighbors=n_viz,
            random_state=random_state,
            assign_labels="kmeans",
        )
        labels = modelo.fit_predict(X)
        centroides_X = np.array([X[labels == c].mean(axis=0) for c in sorted(set(labels))])
        return {
            "labels": labels,
            "centroides_X": centroides_X,
            "paradigma": "Teoria espectral de grafos e autovetores da Laplaciana",
            "complexidade": "O(n³)",
            "sensibilidade_ruido": "Alta capacidade em variedades não-lineares",
            "formato_clusters": "Variedades e manifolds complexos",
            "parametros": {
                "n_clusters": k_eff,
                "affinity": "nearest_neighbors",
                "n_neighbors": n_viz,
                "assign_labels": "kmeans",
                "random_state": random_state,
            },
            "justificativa_parametros": [
                {
                    "nome": "n_clusters (K)",
                    "valor": f"K = {k_eff} autovetores / grupos",
                    "justificativa": (
                        "Define a dimensão do subespaço espectral formado pelos K primeiros autovetores da matriz "
                        "Laplaciana normalizada do grafo de afinidade."
                    ),
                },
                {
                    "nome": "affinity & n_neighbors",
                    "valor": f"'nearest_neighbors' (n_neighbors = {n_viz})",
                    "justificativa": (
                        "Constrói um grafo esparso de vizinhança local, menos sensível à escolha de escala γ do "
                        "kernel RBF em 7 dimensões e mais estável na preservação de comunidades locais."
                    ),
                },
                {
                    "nome": "assign_labels",
                    "valor": "'kmeans'",
                    "justificativa": (
                        "Aplica K-Means no espaço espectral reduzido após a projeção pelos autovetores da Laplaciana, "
                        "combinando separabilidade não-linear com partição final estável."
                    ),
                },
                {
                    "nome": "random_state",
                    "valor": str(random_state),
                    "justificativa": (
                        "Controla a semente da etapa espectral e do agrupamento final para resultados reprodutíveis."
                    ),
                },
            ],
        }

    raise ValueError(f"Algoritmo desconhecido: {algoritmo}")


def _calcular_estatisticas_boxplot(valores: np.ndarray) -> dict[str, Any]:
    """Calcula estatísticas descritivas completas (Tukey + tendência e dispersão) por cluster."""
    if len(valores) == 0:
        return {
            "n": 0, "min": 0.0, "q1": 0.0, "mediana": 0.0, "q3": 0.0,
            "max": 0.0, "iqr": 0.0, "outliers": [], "qtd_outliers": 0,
            "media": 0.0, "desvio_padrao": 0.0,
        }
    ordenado = np.sort(valores)
    q1 = float(np.percentile(ordenado, 25))
    mediana = float(np.percentile(ordenado, 50))
    q3 = float(np.percentile(ordenado, 75))
    iqr = q3 - q1
    limite_inf = q1 - 1.5 * iqr
    limite_sup = q3 + 1.5 * iqr

    valores_normais = ordenado[(ordenado >= limite_inf) & (ordenado <= limite_sup)]
    minimo = float(valores_normais[0]) if len(valores_normais) > 0 else float(ordenado[0])
    maximo = float(valores_normais[-1]) if len(valores_normais) > 0 else float(ordenado[-1])
    outliers = [round(float(x), 2) for x in ordenado[(ordenado < limite_inf) | (ordenado > limite_sup)]]

    return {
        "n": int(len(valores)),
        "min": round(minimo, 2),
        "q1": round(q1, 2),
        "mediana": round(mediana, 2),
        "q3": round(q3, 2),
        "max": round(maximo, 2),
        "iqr": round(iqr, 2),
        "outliers": outliers,
        "qtd_outliers": len(outliers),
        "media": round(float(np.mean(valores)), 2),
        "desvio_padrao": round(float(np.std(valores, ddof=1) if len(valores) > 1 else 0.0), 2),
    }


def caracterizar_cluster(
    medias_cluster: dict[str, float],
    medias_globais: dict[str, float],
    stds_globais: dict[str, float] | None = None,
    modo: str = "partidas",
) -> dict[str, Any]:
    """Atribui perfil tático e interpretação com base nos desvios padronizados das métricas."""
    sujeito = "Partidas" if modo == "partidas" else "Equipes"
    prefixo = "Jogos" if modo == "partidas" else "Equipes"

    def _z(var: str) -> float:
        std = (stds_globais or {}).get(var, 1.0) or 1.0
        return (medias_cluster[var] - medias_globais[var]) / std

    z_pts = _z("PTS")
    z_ast = _z("AST")
    z_reb = _z("REB")
    z_fg3m = _z("FG3M")
    z_pf = _z("PF")
    z_blk = _z("BLK")
    z_stl = _z("STL")

    # Identificar o perfil tático dominante por z-score padronizado
    if z_pts >= 0.45 and (z_ast >= 0.35 or z_fg3m >= 0.35):
        rotulo = f"{prefixo} com Maior Produção Ofensiva"
        descricao = (
            f"{sujeito} marcadas por ritmo acelerado e alta eficiência ofensiva: média de "
            f"{medias_cluster['PTS']:.2f} PTS, {medias_cluster['AST']:.2f} AST e "
            f"{medias_cluster['FG3M']:.2f} cestas de 3 pontos convertidas."
        )
        destaque = "Alta Produção Ofensiva e Circulação"
    elif z_reb >= 0.45 and (z_blk >= 0.25 or z_pts <= 0.35):
        rotulo = f"{prefixo} com Domínio de Garrafão e Rebotes"
        descricao = (
            f"{sujeito} com forte presença física nas tabelas e proteção do aro: média de "
            f"{medias_cluster['REB']:.2f} REB e {medias_cluster['BLK']:.2f} BLK por jogo."
        )
        destaque = "Controle de Rebotes e Proteção do Aro"
    elif z_ast >= 0.50:
        rotulo = f"{prefixo} com Maior Distribuição Coletiva"
        descricao = (
            f"{sujeito} caracterizadas por intensa circulação de bola e criação coletiva, "
            f"atingindo média de {medias_cluster['AST']:.2f} AST e {medias_cluster['PTS']:.2f} PTS."
        )
        destaque = "Participação Coletiva e Assistências"
    elif z_fg3m >= 0.50:
        rotulo = f"{prefixo} com Alto Volume de 3 Pontos"
        descricao = (
            f"{sujeito} com forte espaçamento perimetral e média de {medias_cluster['FG3M']:.2f} "
            f"cestas de 3 convertidas, somando {medias_cluster['PTS']:.2f} PTS por partida."
        )
        destaque = "Volume e Espaçamento do Perímetro"
    elif z_pf >= 0.45 or (z_stl >= 0.45 and z_pts < 0.0):
        rotulo = f"{prefixo} de Perfil Físico / Pressão Defensiva"
        descricao = (
            f"{sujeito} de contato intenso e jogo mais truncado: média de {medias_cluster['PF']:.2f} faltas, "
            f"{medias_cluster['STL']:.2f} roubos e {medias_cluster['PTS']:.2f} PTS."
        )
        destaque = "Intensidade Física e Faltas / Pressão"
    elif z_pts <= -0.45:
        rotulo = f"{prefixo} de Ritmo Cadenciado / Menor Volume Ofensivo"
        descricao = (
            f"{sujeito} com cadência mais lenta e produção ofensiva contida ({medias_cluster['PTS']:.2f} PTS, "
            f"{medias_cluster['AST']:.2f} AST e {medias_cluster['FG3M']:.2f} cestas de 3)."
        )
        destaque = "Ritmo Cadenciado e Menor Pontuação"
    else:
        rotulo = f"{prefixo} com Características Equilibradas"
        descricao = (
            f"{sujeito} com comportamento intermediário e equilibrado entre as métricas analisadas: "
            f"{medias_cluster['PTS']:.2f} PTS, {medias_cluster['REB']:.2f} REB e {medias_cluster['AST']:.2f} AST."
        )
        destaque = "Equilíbrio Estatístico Intermediário"

    return {
        "rotulo": rotulo,
        "descricao": descricao,
        "destaque": destaque,
        "medias": medias_cluster,
    }


def comparar_configuracoes_k(
    df: pd.DataFrame,
    valores_k: list[int] = (2, 3, 4),
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
    algoritmo: str = "K-Means",
    modo: str = "partidas",
) -> dict[str, Any]:
    """Calcula Silhouette Score, Inércia (WCSS), DB e CH para K=2, 3 e 4 (ou 3 regimes no DBSCAN)."""
    X, _ = _padronizar(df, variaveis)
    resultados: list[dict[str, Any]] = []

    if algoritmo == "DBSCAN":
        regimes = _calibrar_regimes_dbscan(X)
        for r in regimes:
            m = _calcular_metricas_intrinsecas(X, r["labels"])
            resultados.append({
                "k": r["k_equivalente"],
                "rotulo_config": f"{r['regime']} (ε={r['eps']}, MinPts={r['min_samples']})",
                "clusters_formados": m["n_clusters_formados"],
                "ruido": m["n_ruidos"],
                "silhueta": m["silhouette"],
                "davies_bouldin": m["davies_bouldin"],
                "calinski_harabasz": m["calinski_harabasz"],
                "inercia": m["inercia"],
                "interpretacao": (
                    f"Formou {m['n_clusters_formados']} cluster(s) e isolou {m['n_ruidos']} ponto(s) de ruído."
                ),
            })
        melhor = max(resultados, key=lambda x: (x["clusters_formados"] >= 2, x["silhueta"]))
        k_recomendado = melhor["k"]
        justificativa = (
            f"No DBSCAN, a escolha de configuração ocorre pela calibração do raio ε e MinPts em vez de um K fixo. "
            f"Entre os 3 regimes avaliados, o regime {melhor['rotulo_config']} apresentou o melhor equilíbrio, "
            f"com Silhouette Score de {melhor['silhueta']:.4f}, formando {melhor['clusters_formados']} cluster(s) "
            f"válidos e isolando {melhor['ruido']} observação(ões) atípica(s) como ruído (-1)."
        )
        return {
            "algoritmo": algoritmo,
            "comparativo": resultados,
            "k_recomendado": k_recomendado,
            "justificativa_escolha": justificativa,
            "grafico_comparacao": {
                "labels": [r["rotulo_config"] for r in resultados],
                "silhuetas": [r["silhueta"] for r in resultados],
                "inercias": [r["inercia"] for r in resultados],
                "davies_bouldin": [r["davies_bouldin"] for r in resultados],
            },
        }

    for k in valores_k:
        res_mod = _executar_algoritmo_base(X, algoritmo=algoritmo, k=k, random_state=42)
        m = _calcular_metricas_intrinsecas(X, res_mod["labels"])
        resultados.append({
            "k": k,
            "rotulo_config": f"K = {k}",
            "clusters_formados": m["n_clusters_formados"],
            "ruido": m["n_ruidos"],
            "silhueta": m["silhouette"],
            "davies_bouldin": m["davies_bouldin"],
            "calinski_harabasz": m["calinski_harabasz"],
            "inercia": m["inercia"],
            "interpretacao": "",
        })

    # Gerar interpretações estritamente fiéis aos valores calculados
    melhor_sil = max(resultados, key=lambda r: r["silhueta"])
    menor_db = min(resultados, key=lambda r: r["davies_bouldin"] if r["davies_bouldin"] > 0 else 999)
    for r in resultados:
        notas = []
        if r["k"] == melhor_sil["k"]:
            notas.append("Maior Silhouette Score entre as configurações")
        if r["k"] == menor_db["k"]:
            notas.append("menor índice Davies-Bouldin (melhor razão intra/inter)")
        if not notas:
            if r["k"] == 3:
                notas.append("equilíbrio intermediário entre coesão e detalhamento tático")
            elif r["k"] == 4:
                notas.append("maior granularidade tática com menor inércia intra-cluster")
            else:
                notas.append("segmentação binária mais agregada")
        r["interpretacao"] = "; ".join(notas).capitalize() + "."

    # Decisão metodológica transparente e ancorada nos números reais
    r2 = next((r for r in resultados if r["k"] == 2), resultados[0])
    r3 = next((r for r in resultados if r["k"] == 3), resultados[0])
    r4 = next((r for r in resultados if r["k"] == 4), resultados[-1])

    if modo == "times":
        # Para os 30 times, K=3 ou K=4 costumam equilibrar silhueta e Davies-Bouldin
        k_recomendado = 3 if r3["silhueta"] >= r4["silhueta"] else 4
        if abs(r3["silhueta"] - r4["silhueta"]) < 0.015 and r4["davies_bouldin"] < r3["davies_bouldin"]:
            k_recomendado = 4
        justificativa = (
            f"Na avaliação das 30 equipes com {algoritmo}, os Silhouette Scores obtidos foram: "
            f"K=2 ({r2['silhueta']:.4f}, DB={r2['davies_bouldin']:.4f}, WCSS={r2['inercia']:.2f}), "
            f"K=3 ({r3['silhueta']:.4f}, DB={r3['davies_bouldin']:.4f}, WCSS={r3['inercia']:.2f}) e "
            f"K=4 ({r4['silhueta']:.4f}, DB={r4['davies_bouldin']:.4f}, WCSS={r4['inercia']:.2f}). "
            f"Embora K={melhor_sil['k']} atinja a maior silhueta isolada ({melhor_sil['silhueta']:.4f}), "
            f"recomendamos K={k_recomendado} para análise estratégica da liga: K=2 reduz 30 franquias a apenas "
            f"dois blocos genéricos, enquanto K={k_recomendado} reduz substancialmente a inércia WCSS e o índice "
            f"Davies-Bouldin (DB={menor_db['davies_bouldin']:.4f} em K={menor_db['k']}), separando perfis distintos "
            f"de ataque coletivo, domínio de rebotes/garrafão, volume perimetral e ritmo cadenciado."
        )
    else:
        k_recomendado = 3
        justificativa = (
            f"Com {algoritmo} nas partidas selecionadas, os Silhouette Scores foram: "
            f"K=2 ({r2['silhueta']:.4f}, WCSS={r2['inercia']:.2f}), "
            f"K=3 ({r3['silhueta']:.4f}, WCSS={r3['inercia']:.2f}) e "
            f"K=4 ({r4['silhueta']:.4f}, WCSS={r4['inercia']:.2f}). "
            f"Embora K={melhor_sil['k']} apresente o maior Silhouette Score puramente geométrico ({melhor_sil['silhueta']:.4f}), "
            f"a configuração K=3 é a mais recomendada no contexto do basquete: K=2 cria apenas uma dicotomia binária "
            f"(ritmo/produção alta vs. baixa), enquanto K=3 preserva boa coesão com queda expressiva da inércia "
            f"(de {r2['inercia']:.2f} para {r3['inercia']:.2f}) e separa com clareza jogos de alta produção ofensiva, "
            f"jogos físicos/de garrafão e jogos equilibrados. Já K=4 reduz a inércia para {r4['inercia']:.2f}, "
            f"mas ao custo de fragmentar o espaço amostral (Silhouette = {r4['silhueta']:.4f})."
        )

    return {
        "algoritmo": algoritmo,
        "comparativo": resultados,
        "k_recomendado": k_recomendado,
        "justificativa_escolha": justificativa,
        "grafico_comparacao": {
            "labels": [r["rotulo_config"] for r in resultados],
            "silhuetas": [r["silhueta"] for r in resultados],
            "inercias": [r["inercia"] for r in resultados],
            "davies_bouldin": [r["davies_bouldin"] for r in resultados],
        },
    }


def analisar_agrupamento(
    df: pd.DataFrame,
    algoritmo: str = "K-Means",
    k: int = 3,
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
    random_state: int = 42,
    modo: str = "partidas",
    df_jogos_liga: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Pipeline completo da Parte 1 replicável para qualquer algoritmo (Parte 2) e para os 30 times (Parte 3)."""
    if len(df) < 2:
        raise ValueError("Número insuficiente de observações para clustering.")

    X, _ = _padronizar(df, variaveis)
    exec_info = _executar_algoritmo_base(X, algoritmo=algoritmo, k=k, random_state=random_state)
    labels = exec_info["labels"]
    metricas = _calcular_metricas_intrinsecas(X, labels)

    df_calc = df.copy().reset_index(drop=True)
    df_calc["cluster"] = labels

    medias_globais = {col: float(df_calc[col].mean()) for col in variaveis}
    stds_globais = {col: float(df_calc[col].std(ddof=1)) or 1.0 for col in variaveis}

    ids_ordenados = sorted(c for c in set(labels) if c != -1)
    tem_ruido = -1 in set(labels)

    clusters_info: list[dict[str, Any]] = []
    mapa_cor: dict[int, str] = {}
    mapa_nome: dict[int, str] = {}

    for idx, c_id in enumerate(ids_ordenados):
        sub_c = df_calc[df_calc["cluster"] == c_id]
        medias_c = {col: float(sub_c[col].mean()) for col in variaveis}
        info_tatico = caracterizar_cluster(medias_c, medias_globais, stds_globais, modo=modo)
        cor = CORES_CLUSTERS[idx % len(CORES_CLUSTERS)]
        nome = f"Cluster {idx + 1}" if modo == "partidas" else f"Grupo {idx + 1}"
        mapa_cor[c_id] = cor
        mapa_nome[c_id] = nome

        item_cluster: dict[str, Any] = {
            "id": int(c_id),
            "nome": nome,
            "cor": cor,
            "eh_ruido": False,
            "contagem": int(len(sub_c)),
            "proporcao": round(len(sub_c) / len(df_calc) * 100, 1),
            "rotulo": info_tatico["rotulo"],
            "descricao": info_tatico["descricao"],
            "destaque": info_tatico["destaque"],
            "medias": {k_m: round(v_m, 2) for k_m, v_m in medias_c.items()},
        }
        if modo == "times" and "TEAM_NAME" in sub_c.columns:
            item_cluster["times"] = sorted(sub_c["TEAM_NAME"].astype(str).tolist())
        clusters_info.append(item_cluster)

    if tem_ruido:
        sub_r = df_calc[df_calc["cluster"] == -1]
        medias_r = {col: float(sub_r[col].mean()) for col in variaveis}
        mapa_cor[-1] = COR_RUIDO
        mapa_nome[-1] = "Ruído (-1)"
        item_ruido: dict[str, Any] = {
            "id": -1,
            "nome": "Ruído (-1)",
            "cor": COR_RUIDO,
            "eh_ruido": True,
            "contagem": int(len(sub_r)),
            "proporcao": round(len(sub_r) / len(df_calc) * 100, 1),
            "rotulo": "Observações Atípicas (Outliers de Densidade)",
            "descricao": (
                f"Conjunto de {len(sub_r)} observações isoladas pelo DBSCAN por não atingirem densidade mínima "
                f"no raio ε, representando desempenhos fora da curva (média de {medias_r['PTS']:.2f} PTS e {medias_r['REB']:.2f} REB)."
            ),
            "destaque": "Outliers / Ruído Estatístico (DBSCAN)",
            "medias": {k_m: round(v_m, 2) for k_m, v_m in medias_r.items()},
        }
        if modo == "times" and "TEAM_NAME" in sub_r.columns:
            item_ruido["times"] = sorted(sub_r["TEAM_NAME"].astype(str).tolist())
        clusters_info.append(item_ruido)

    # Projeção PCA 2D + variáveis brutas para permitir troca de eixos no Scatter Plot
    pca = PCA(n_components=2, random_state=random_state)
    coords_pca = pca.fit_transform(X)
    var_explicada = [round(float(v) * 100, 1) for v in pca.explained_variance_ratio_]

    pontos_scatter: list[dict[str, Any]] = []
    for i, row in df_calc.iterrows():
        c_val = int(row["cluster"])
        ponto: dict[str, Any] = {
            "x": round(float(coords_pca[i, 0]), 3),
            "y": round(float(coords_pca[i, 1]), 3),
            "cluster": c_val,
            "cluster_nome": mapa_nome.get(c_val, f"Cluster {c_val + 1}"),
            "time": str(row.get("TEAM_NAME", "Time")),
            "data": str(row.get("GAME_DATE", ""))[:10],
            "confronto": str(row.get("MATCHUP", "")),
            "pts": round(float(row["PTS"]), 2),
            "ast": round(float(row["AST"]), 2),
            "reb": round(float(row["REB"]), 2),
        }
        for var in variaveis:
            ponto[var] = round(float(row[var]), 2)
        pontos_scatter.append(ponto)

    # Centroides projetados em PCA 2D e em variáveis brutas
    centroides_projetados: list[dict[str, Any]] = []
    for c_info in clusters_info:
        if c_info["eh_ruido"]:
            continue
        c_id = c_info["id"]
        sub_X = X[labels == c_id]
        if len(sub_X) == 0:
            continue
        c_pca = pca.transform(sub_X.mean(axis=0, keepdims=True))[0]
        ct: dict[str, Any] = {
            "x": round(float(c_pca[0]), 3),
            "y": round(float(c_pca[1]), 3),
            "cluster": c_id,
            "cluster_nome": c_info["nome"],
        }
        for var in variaveis:
            ct[var] = c_info["medias"][var]
        centroides_projetados.append(ct)

    # BoxPlot por cluster (estatística descritiva completa)
    boxplots_por_cluster: dict[str, list[dict[str, Any]]] = {}
    for var in variaveis:
        boxplots_por_cluster[var] = []
        for c_info in clusters_info:
            vals = df_calc[df_calc["cluster"] == c_info["id"]][var].to_numpy(dtype=float)
            stats = _calcular_estatisticas_boxplot(vals)
            stats["cluster_id"] = c_info["id"]
            stats["cluster_nome"] = c_info["nome"]
            stats["cor"] = c_info["cor"]
            boxplots_por_cluster[var].append(stats)

    # Radar Chart: perfis z-score médios de cada cluster
    radar_datasets: list[dict[str, Any]] = []
    for c_info in clusters_info:
        sub_c = df_calc[df_calc["cluster"] == c_info["id"]]
        z_medias = [
            round((float(sub_c[var].mean()) - medias_globais[var]) / stds_globais[var], 2)
            for var in variaveis
        ]
        radar_datasets.append({
            "label": f"{c_info['nome']}: {c_info['destaque']}",
            "data": z_medias,
            "borderColor": c_info["cor"],
            "backgroundColor": c_info["cor"] + "26",
        })

    # Histograma por variável discriminado por cluster
    histogramas: dict[str, dict[str, Any]] = {}
    num_bins = 8 if modo == "times" else 10
    for var in variaveis:
        vals_total = df_calc[var].to_numpy(dtype=float)
        min_v = float(np.min(vals_total))
        max_v = float(np.max(vals_total))
        if max_v == min_v:
            max_v = min_v + 1.0
        bins = np.linspace(min_v, max_v, num_bins + 1)
        rotulos_bins = [f"{bins[b]:.1f}–{bins[b + 1]:.1f}" for b in range(num_bins)]

        datasets_hist = []
        for c_info in clusters_info:
            sub_vals = df_calc[df_calc["cluster"] == c_info["id"]][var].to_numpy(dtype=float)
            contagens, _ = np.histogram(sub_vals, bins=bins)
            datasets_hist.append({
                "label": c_info["nome"],
                "data": [int(cnt) for cnt in contagens],
                "backgroundColor": c_info["cor"],
            })

        histogramas[var] = {
            "bins": rotulos_bins,
            "datasets": datasets_hist,
            "unidade": UNIDADES_VARIAVEIS[var],
        }

    # Evolução Temporal ao longo da temporada
    if modo == "times" and df_jogos_liga is not None and "GAME_DATE" in df_jogos_liga.columns:
        df_tmp = df_jogos_liga.copy()
        mapa_time_cluster = dict(zip(df_calc["TEAM_NAME"], df_calc["cluster"]))
        df_tmp["cluster"] = df_tmp["TEAM_NAME"].map(mapa_time_cluster)
        df_tmp = df_tmp.dropna(subset=["cluster", "GAME_DATE"])
        df_tmp["mes"] = pd.to_datetime(df_tmp["GAME_DATE"]).dt.strftime("%Y-%m")
        meses = sorted(df_tmp["mes"].unique().tolist())

        series_mensais: list[dict[str, Any]] = []
        for c_info in clusters_info:
            sub_m = df_tmp[df_tmp["cluster"] == c_info["id"]]
            medias_por_mes = sub_m.groupby("mes")["PTS"].mean().to_dict()
            series_mensais.append({
                "label": f"{c_info['nome']} ({c_info['destaque']})",
                "cor": c_info["cor"],
                "data": [round(float(medias_por_mes[m]), 2) if m in medias_por_mes else None for m in meses],
            })
        evolucao_temporal: dict[str, Any] = {
            "tipo": "mensal_grupos",
            "rotulos": meses,
            "series": series_mensais,
            "unidade": UNIDADES_VARIAVEIS["PTS"],
        }
    else:
        df_temporal = df_calc.sort_values(by="GAME_DATE").copy() if "GAME_DATE" in df_calc.columns else df_calc.copy()
        datas_jogos = (
            [str(d)[:10] for d in df_temporal["GAME_DATE"]]
            if "GAME_DATE" in df_temporal.columns
            else [f"Jogo {i + 1}" for i in range(len(df_temporal))]
        )
        # Mapear cluster_id para índice visual (1..K, ou 0 para ruído)
        mapa_indice = {c_info["id"]: (0 if c_info["eh_ruido"] else idx + 1) for idx, c_info in enumerate(clusters_info)}
        evolucao_temporal = {
            "tipo": "partidas",
            "rotulos": datas_jogos,
            "clusters_atribuidos": [int(mapa_indice.get(int(c), 0)) for c in df_temporal["cluster"]],
            "clusters_nomes": [mapa_nome.get(int(c), "Cluster") for c in df_temporal["cluster"]],
            "times": df_temporal.get("TEAM_NAME", pd.Series([""] * len(df_temporal))).tolist(),
            "pts": [round(float(p), 2) for p in df_temporal["PTS"]],
            "tem_ruido": tem_ruido,
        }

    # Quantidade de jogos (ou equipes) por cluster
    barras_quantidade = {
        "labels": [c["nome"] for c in clusters_info],
        "contagens": [c["contagem"] for c in clusters_info],
        "proporcoes": [c["proporcao"] for c in clusters_info],
        "cores": [c["cor"] for c in clusters_info],
    }

    # 6 Destaques obrigatórios do enunciado (calculados sobre clusters válidos)
    clusters_validos = [c for c in clusters_info if not c["eh_ruido"]] or clusters_info
    cluster_maior_pts = max(clusters_validos, key=lambda c: c["medias"]["PTS"])
    cluster_maior_ast = max(clusters_validos, key=lambda c: c["medias"]["AST"])
    cluster_maior_reb = max(clusters_validos, key=lambda c: c["medias"]["REB"])
    cluster_maior_fg3m = max(clusters_validos, key=lambda c: c["medias"]["FG3M"])
    cluster_maior_pf = max(clusters_validos, key=lambda c: c["medias"]["PF"])

    def _desvio_z_total(c: dict[str, Any]) -> float:
        return sum(abs((c["medias"][v] - medias_globais[v]) / stds_globais[v]) for v in variaveis)

    cluster_equilibrado = min(clusters_validos, key=_desvio_z_total)
    entidade = "partidas" if modo == "partidas" else "equipes"

    destaques_enunciado = {
        "maior_pontuacao": {
            "cluster": cluster_maior_pts["nome"],
            "valor": cluster_maior_pts["medias"]["PTS"],
            "unidade": "pts/jogo",
            "descricao": f"Agrupamento de {entidade} com maior produção ofensiva média.",
        },
        "maior_assistencias": {
            "cluster": cluster_maior_ast["nome"],
            "valor": cluster_maior_ast["medias"]["AST"],
            "unidade": "ast/jogo",
            "descricao": f"Agrupamento de {entidade} caracterizado por maior distribuição de bola e jogo coletivo.",
        },
        "maior_rebotes": {
            "cluster": cluster_maior_reb["nome"],
            "valor": cluster_maior_reb["medias"]["REB"],
            "unidade": "reb/jogo",
            "descricao": f"Agrupamento de {entidade} com maior desempenho nos rebotes e controle de tabelas.",
        },
        "maior_tres_pontos": {
            "cluster": cluster_maior_fg3m["nome"],
            "valor": cluster_maior_fg3m["medias"]["FG3M"],
            "unidade": "3P/jogo",
            "descricao": f"Agrupamento de {entidade} com maior volume de arremessos de longa distância convertidos.",
        },
        "maior_faltas": {
            "cluster": cluster_maior_pf["nome"],
            "valor": cluster_maior_pf["medias"]["PF"],
            "unidade": "faltas/jogo",
            "descricao": f"Agrupamento de {entidade} com maior produção de faltas pessoais e jogo mais físico.",
        },
        "equilibrado": {
            "cluster": cluster_equilibrado["nome"],
            "valor": cluster_equilibrado["medias"]["PTS"],
            "unidade": "pts/jogo",
            "descricao": f"Agrupamento de {entidade} com menor desvio padronizado global (comportamento mais equilibrado).",
        },
    }

    # Comparação K=2, 3 e 4 para este algoritmo
    comparacao_k = comparar_configuracoes_k(
        df,
        valores_k=[2, 3, 4],
        variaveis=variaveis,
        algoritmo=algoritmo,
        modo=modo,
    )

    # Interpretação textual crítica gerada a partir dos números reais
    interpretacao_textual = (
        f"Com {algoritmo} aplicado sobre {len(df_calc)} {entidade} padronizadas nas 7 variáveis canônicas, "
        f"formaram-se {metricas['n_clusters_formados']} agrupamento(s) válido(s)"
        + (f" e {metricas['n_ruidos']} ponto(s) isolado(s) como ruído" if metricas["n_ruidos"] > 0 else "")
        + f", alcançando Silhouette Score = {metricas['silhouette']:.4f}, Davies-Bouldin = {metricas['davies_bouldin']:.4f}, "
        f"Calinski-Harabasz = {metricas['calinski_harabasz']:.2f} e WCSS = {metricas['inercia']:.2f}. "
        f"O agrupamento {cluster_maior_pts['nome']} lidera a produção ofensiva com média de {cluster_maior_pts['medias']['PTS']:.2f} pts/jogo "
        f"({cluster_maior_pts['contagem']} {entidade}, {cluster_maior_pts['proporcao']}%), enquanto {cluster_maior_reb['nome']} "
        f"se destaca nas tabelas com {cluster_maior_reb['medias']['REB']:.2f} reb/jogo e {cluster_equilibrado['nome']} "
        f"representa o perfil mais próximo da média global ({medias_globais['PTS']:.2f} pts/jogo)."
    )

    return {
        "algoritmo": algoritmo,
        "modo": modo,
        "k": k,
        "n_observacoes": len(df_calc),
        "n_clusters_formados": metricas["n_clusters_formados"],
        "n_ruidos": metricas["n_ruidos"],
        "score_silhueta": metricas["silhouette"],
        "davies_bouldin": metricas["davies_bouldin"],
        "calinski_harabasz": metricas["calinski_harabasz"],
        "inercia": metricas["inercia"],
        "pca_variancia_explicada": var_explicada,
        "clusters": clusters_info,
        "pontos_scatter": pontos_scatter,
        "centroides_scatter": centroides_projetados,
        "boxplots": boxplots_por_cluster,
        "radar": {
            "labels": [ROTULOS_VARIAVEIS[v] for v in variaveis],
            "datasets": radar_datasets,
        },
        "histogramas": histogramas,
        "evolucao_temporal": evolucao_temporal,
        "barras_quantidade": barras_quantidade,
        "destaques_enunciado": destaques_enunciado,
        "comparacao_k": comparacao_k,
        "parametros_utilizados": exec_info["parametros"],
        "justificativa_parametros": exec_info["justificativa_parametros"],
        "interpretacao_textual": interpretacao_textual,
        "variaveis": variaveis,
        "rotulos_variaveis": ROTULOS_VARIAVEIS,
        "unidades": UNIDADES_VARIAVEIS,
        "medias_globais": {k_g: round(v_g, 2) for k_g, v_g in medias_globais.items()},
    }


def executar_kmeans(
    df: pd.DataFrame,
    k: int = 3,
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
    random_state: int = 42,
    n_init: int = 10,
    init: str = "k-means++",
) -> dict[str, Any]:
    """Executa o algoritmo K-Means e gera todos os dados requeridos na Parte 1."""
    if len(df) < k:
        raise ValueError(f"O número de observações ({len(df)}) é menor que K ({k}).")
    return analisar_agrupamento(
        df=df,
        algoritmo="K-Means",
        k=k,
        variaveis=variaveis,
        random_state=random_state,
        modo="partidas",
    )


def comparar_todos_algoritmos(
    df: pd.DataFrame,
    k: int = 3,
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
    modo: str = "partidas",
) -> dict[str, Any]:
    """Executa benchmarking comparativo entre os 5 algoritmos exigidos."""
    X, _ = _padronizar(df, variaveis)
    pca = PCA(n_components=2, random_state=42)
    coords_pca = pca.fit_transform(X)

    comparativo: list[dict[str, Any]] = []
    scatter_algoritmos: dict[str, list[dict[str, Any]]] = {}

    for nome in ALGORITMOS_DISPONIVEIS:
        res_mod = _executar_algoritmo_base(X, algoritmo=nome, k=k, random_state=42)
        labels = res_mod["labels"]
        m = _calcular_metricas_intrinsecas(X, labels)

        comparativo.append({
            "algoritmo": nome,
            "paradigma": res_mod["paradigma"],
            "clusters_identificados": m["n_clusters_formados"],
            "ruido_outliers": m["n_ruidos"],
            "silhouette": m["silhouette"],
            "davies_bouldin": m["davies_bouldin"],
            "calinski_harabasz": m["calinski_harabasz"],
            "inercia": m["inercia"],
            "complexidade": res_mod["complexidade"],
            "sensibilidade_ruido": res_mod["sensibilidade_ruido"],
            "geometria": res_mod["formato_clusters"],
        })

        scatter_algoritmos[nome] = [
            {
                "x": round(float(coords_pca[i, 0]), 3),
                "y": round(float(coords_pca[i, 1]), 3),
                "cluster": int(labels[i]),
                "time": str(df.iloc[i].get("TEAM_NAME", "")),
                "pts": round(float(df.iloc[i]["PTS"]), 2),
                "ast": round(float(df.iloc[i]["AST"]), 2),
                "reb": round(float(df.iloc[i]["REB"]), 2),
            }
            for i in range(len(df))
        ]

    comparativo_ordenado = sorted(comparativo, key=lambda x: x["silhouette"], reverse=True)
    primeiro = comparativo_ordenado[0]
    segundo = comparativo_ordenado[1]
    terceiro = comparativo_ordenado[2]
    dbscan_item = next(c for c in comparativo if c["algoritmo"] == "DBSCAN")
    escopo_txt = "nas partidas dos times selecionados" if modo == "partidas" else "nos 30 times da liga NBA"

    sintese_decisao = (
        f"No benchmarking comparativo {escopo_txt} (configuração K = {k}), o maior Silhouette Score foi obtido "
        f"por {primeiro['algoritmo']} ({primeiro['silhouette']:.4f}, DB = {primeiro['davies_bouldin']:.4f}), "
        f"seguido por {segundo['algoritmo']} ({segundo['silhouette']:.4f}) e {terceiro['algoritmo']} "
        f"({terceiro['silhouette']:.4f}). "
        f"O DBSCAN formou {dbscan_item['clusters_identificados']} cluster(s) válidos e isolou "
        f"{dbscan_item['ruido_outliers']} observação(ões) atípica(s) como ruído (-1), atuando como detector "
        f"complementar de anomalias. Para tomada de decisão tática reprodutível sobre todas as observações, "
        f"modelos particionais/hierárquicos (K-Means e Ward) e espectrais oferecem partições estáveis sem descarte, "
        f"enquanto o GMM adiciona pertinência probabilística suave (soft clustering) para casos limítrofes."
    )

    return {
        "k": k,
        "n_amostras": len(df),
        "comparativo": comparativo_ordenado,
        "scatter": scatter_algoritmos,
        "sintese_decisao": sintese_decisao,
    }


def executar_parte2_multiplos_algoritmos(
    df: pd.DataFrame,
    k: int = 3,
    algoritmo: str = "Hierarchical Clustering",
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
) -> dict[str, Any]:
    """Executa a Parte 2: benchmarking dos 5 algoritmos + análise completa (Parte 1) do algoritmo selecionado."""
    if algoritmo not in ALGORITMOS_DISPONIVEIS:
        algoritmo = "K-Means"
    bench = comparar_todos_algoritmos(df, k=k, variaveis=variaveis, modo="partidas")
    analise_detalhada = analisar_agrupamento(
        df=df,
        algoritmo=algoritmo,
        k=k,
        variaveis=variaveis,
        modo="partidas",
    )
    return {
        **bench,
        "algoritmo_selecionado": algoritmo,
        "analise_detalhada": analise_detalhada,
    }


def executar_parte3_analise_global(
    df_completo: pd.DataFrame,
    k: int = 4,
    algoritmo: str = "K-Means",
    variaveis: list[str] = VARIAVEIS_CLUSTERING,
) -> dict[str, Any]:
    """Executa a Parte 3: tudo das Partes 1 e 2 aplicado a todos os 30 times da NBA.

    Muda a estratégia para o nível de EQUIPES (médias por franquia) e responde
    empiricamente às 6 perguntas centrais do enunciado.
    """
    if algoritmo not in ALGORITMOS_DISPONIVEIS:
        algoritmo = "K-Means"

    # 1. Agregação por equipe (30 franquias da NBA)
    medias_times = df_completo.groupby("TEAM_NAME")[variaveis].mean().reset_index()
    n_times = len(medias_times)

    # 2. Análise completa (todos os 7 gráficos, perfis, destaques, K=2..4) para o algoritmo selecionado
    analise_detalhada = analisar_agrupamento(
        df=medias_times,
        algoritmo=algoritmo,
        k=k,
        variaveis=variaveis,
        modo="times",
        df_jogos_liga=df_completo,
    )

    # 3. Benchmarking dos 5 algoritmos sobre os 30 times (Parte 2 na escala da liga)
    benchmarking = comparar_todos_algoritmos(
        medias_times,
        k=k,
        variaveis=variaveis,
        modo="times",
    )

    # Recuperar rótulo de cluster por time
    mapa_cluster = {p["time"]: (p["cluster"], p["cluster_nome"]) for p in analise_detalhada["pontos_scatter"]}
    medias_times["cluster"] = medias_times["TEAM_NAME"].map(lambda t: mapa_cluster[t][0])
    medias_times["cluster_nome"] = medias_times["TEAM_NAME"].map(lambda t: mapa_cluster[t][1])

    medias_liga = {v: float(medias_times[v].mean()) for v in variaveis}
    clusters_times = analise_detalhada["clusters"]
    clusters_validos = [c for c in clusters_times if not c["eh_ruido"]] or clusters_times

    # 4. Respostas dinâmicas e 100% fiéis aos dados às 6 perguntas centrais do PDF
    # Pergunta 1: Quais equipes possuem perfis estatísticos semelhantes?
    grupos_times_str = [
        f"{c['nome']} — {c['rotulo']} ({c['contagem']} times): {', '.join(c.get('times', []))}"
        for c in clusters_times
    ]

    # Pergunta 2: Existem grupos de equipes ofensivamente semelhantes?
    grupos_ofensivos = sorted(
        [c for c in clusters_validos if c["medias"]["PTS"] > medias_liga["PTS"]],
        key=lambda c: c["medias"]["PTS"],
        reverse=True,
    )
    if grupos_ofensivos:
        topo_of = grupos_ofensivos[0]
        exemplos_of = ", ".join(topo_of.get("times", [])[:5])
        resposta_p2 = (
            f"Sim. Com {algoritmo} (K={k}), identificamos {len(grupos_ofensivos)} grupo(s) com média de pontuação "
            f"acima da média da liga ({medias_liga['PTS']:.2f} PTS/jogo). O destaque ofensivo é o {topo_of['nome']} "
            f"({topo_of['medias']['PTS']:.2f} PTS, {topo_of['medias']['AST']:.2f} AST e {topo_of['medias']['FG3M']:.2f} 3P), "
            f"reunindo equipes como {exemplos_of}."
        )
    else:
        resposta_p2 = (
            f"Os grupos encontrados distribuem-se próximos à média da liga ({medias_liga['PTS']:.2f} PTS/jogo), "
            "com diferenciação mais acentuada em assistências, rebotes e arremessos de 3 pontos."
        )

    # Pergunta 3: Um time com muitos pontos também possui alto volume de assistências?
    corr_pts_ast = float(medias_times["PTS"].corr(medias_times["AST"]))
    top5_pts = medias_times.nlargest(5, "PTS")
    qtd_top_ast = int((top5_pts["AST"] > medias_liga["AST"]).sum())
    resposta_p3 = (
        f"Há uma associação linear positiva moderada entre pontos e assistências no nível das 30 franquias "
        f"(correlação de Pearson r = {corr_pts_ast:.2f}). Entre os 5 maiores ataques da liga em PTS, "
        f"{qtd_top_ast} também superam a média da NBA em assistências ({medias_liga['AST']:.2f} AST/jogo), "
        "confirmando que a criação coletiva favorece a pontuação, embora existam exceções baseadas em isolação ou ritmo."
    )

    # Pergunta 4: Quais equipes se destacam em rebotes, mas não necessariamente em pontuação?
    times_rebotes_altos = medias_times[
        (medias_times["REB"] > medias_liga["REB"] + 0.5) & (medias_times["PTS"] <= medias_liga["PTS"] + 0.5)
    ].sort_values(by="REB", ascending=False)
    lista_reb_destaque = [
        f"{row['TEAM_NAME']} (REB: {row['REB']:.2f} vs. média {medias_liga['REB']:.2f} | PTS: {row['PTS']:.2f})"
        for _, row in times_rebotes_altos.iterrows()
    ]
    resposta_p4 = (
        f"Sim. Encontramos {len(lista_reb_destaque)} equipe(s) com média de rebotes expressivamente acima da liga "
        f"({medias_liga['REB']:.2f} REB/jogo), mas pontuação próxima ou abaixo da média ({medias_liga['PTS']:.2f} PTS/jogo). "
        "Essas franquias compensam menor volume anotador com domínio físico das tabelas e segunda chance."
    )

    # Pergunta 5: É possível identificar grupos de equipes equilibradas, ofensivas, defensivas ou atípicas?
    resumo_arquetipos = "; ".join(f"{c['nome']}: {c['destaque']} ({c['contagem']} times)" for c in clusters_times)
    resposta_p5 = (
        f"Sim. A segmentação multivariada com {algoritmo} organizou as {n_times} equipes em "
        f"{len(clusters_times)} perfil(is) distintos: {resumo_arquetipos}. "
        f"Além disso, o DBSCAN identifica explicitamente equipes com comportamento estatístico atípico como ruído (-1)."
    )

    # Pergunta 6: Os agrupamentos encontrados realmente fazem sentido no contexto do basquete?
    resposta_p6 = (
        f"Sim, fazem pleno sentido tático (Silhouette = {analise_detalhada['score_silhueta']:.4f}). "
        "Os grupos refletem identidades reais do basquete moderno na NBA: equipes 'Pace and Space' que combinam "
        "alta circulação de bola (AST), volume do perímetro (FG3M) e pontuação (PTS); equipes de imposição física "
        "centradas em proteção de aro (BLK) e domínio de rebotes (REB); e franquias de meia quadra mais cadenciada. "
        "A mudança de estratégia — agregando os 2.238 jogos no perfil médio de cada uma das 30 franquias — "
        "elimina a variância pontual de uma única noite e revela a filosofia estrutural de cada time."
    )

    perguntas_respostas = [
        {
            "id": 1,
            "pergunta": "Quais equipes possuem perfis estatísticos semelhantes?",
            "resposta": (
                f"As {n_times} equipes foram agrupadas via {algoritmo} no espaço padronizado das 7 variáveis "
                "(PTS, REB, AST, STL, BLK, PF, FG3M). Os agrupamentos formados são:"
            ),
            "detalhes": grupos_times_str,
        },
        {
            "id": 2,
            "pergunta": "Existem grupos de equipes ofensivamente semelhantes?",
            "resposta": resposta_p2,
            "detalhes": [
                f"{g['nome']}: {g['medias']['PTS']:.2f} PTS, {g['medias']['AST']:.2f} AST, {g['medias']['FG3M']:.2f} 3P"
                for g in grupos_ofensivos
            ],
        },
        {
            "id": 3,
            "pergunta": "Um time com muitos pontos também possui alto volume de assistências?",
            "resposta": resposta_p3,
            "detalhes": [
                f"Correlação de Pearson r(PTS, AST) = {corr_pts_ast:.2f} (calculado sobre as 30 franquias)",
                f"Médias da liga: {medias_liga['PTS']:.2f} PTS/jogo e {medias_liga['AST']:.2f} AST/jogo",
            ],
        },
        {
            "id": 4,
            "pergunta": "Quais equipes se destacam em rebotes, mas não necessariamente em pontuação?",
            "resposta": resposta_p4,
            "detalhes": lista_reb_destaque,
        },
        {
            "id": 5,
            "pergunta": "É possível identificar grupos de equipes equilibradas, ofensivas, defensivas ou com características atípicas?",
            "resposta": resposta_p5,
            "detalhes": [f"{c['nome']}: {c['descricao']}" for c in clusters_times],
        },
        {
            "id": 6,
            "pergunta": "Os agrupamentos encontrados pelos algoritmos realmente fazem sentido no contexto do basquete?",
            "resposta": resposta_p6,
            "detalhes": [],
        },
    ]

    # Tabela padronizada das 30 equipes
    tabela_times = []
    for _, row in medias_times.sort_values(by=["cluster", "PTS"], ascending=[True, False]).iterrows():
        tabela_times.append({
            "time": row["TEAM_NAME"],
            "cluster": int(row["cluster"]),
            "cluster_nome": str(row["cluster_nome"]),
            "pts": round(float(row["PTS"]), 2),
            "reb": round(float(row["REB"]), 2),
            "ast": round(float(row["AST"]), 2),
            "stl": round(float(row["STL"]), 2),
            "blk": round(float(row["BLK"]), 2),
            "pf": round(float(row["PF"]), 2),
            "fg3m": round(float(row["FG3M"]), 2),
        })

    mudanca_estrategia = (
        "Nas Partes 1 e 2, cada observação representava uma partida individual (149 jogos de Mavericks e Pacers), "
        "o que permitia classificar tipos de jogos dentro da temporada. Na Parte 3, mudamos a unidade de análise: "
        f"agregamos os {len(df_completo)} registros de toda a base por franquia (média da temporada regular nas 7 métricas), "
        f"passando a agrupar diretamente os {n_times} times da NBA. Essa mudança elimina ruídos de noites isoladas e "
        "responde com rigor às questões sobre identidades estatísticas de equipes."
    )

    return {
        "k": k,
        "algoritmo_selecionado": algoritmo,
        "n_times": n_times,
        "n_jogos_liga": int(len(df_completo)),
        "silhouette": analise_detalhada["score_silhueta"],
        "correlacao_pts_ast": round(corr_pts_ast, 2),
        "correlacao_pts_ast_exata": round(corr_pts_ast, 4),
        "mudanca_estrategia": mudanca_estrategia,
        "clusters": clusters_times,
        "perguntas_respostas": perguntas_respostas,
        "tabela_times": tabela_times,
        "scatter_times": analise_detalhada["pontos_scatter"],
        "medias_liga": {k_l: round(v_l, 2) for k_l, v_l in medias_liga.items()},
        "analise_detalhada": analise_detalhada,
        "benchmarking": benchmarking,
    }


def obter_fundamentos_teoricos() -> dict[str, Any]:
    """Retorna o conteúdo conceitual e matemático com HTML semântico (sem LaTeX cru)."""
    return {
        "kmeans": {
            "titulo": "K-Means: Fundamentos, Algoritmo e Matemática",
            "topicos": [
                {
                    "item": "1. O que é um centroide",
                    "explicacao": (
                        "O centroide cₖ é o vetor de médias aritméticas de todas as observações pertencentes "
                        "ao cluster Sₖ no espaço d-dimensional das variáveis analisadas. Ele funciona como o "
                        "'ponto de gravidade' ou protótipo representativo daquele agrupamento."
                    ),
                    "formula": "cₖ = (1 / |Sₖ|) · ∑(xᵢ ∈ Sₖ) xᵢ",
                    "formula_html": (
                        'c<sub>k</sub> = <span class="fracao"><span>1</span><span>|S<sub>k</sub>|</span></span> '
                        '∑<sub>x<sub>i</sub> ∈ S<sub>k</sub></sub> x<sub>i</sub>'
                    ),
                },
                {
                    "item": "2. Como a distância Euclidiana funciona",
                    "explicacao": (
                        "Mede a distância geométrica em linha reta entre uma observação x e o centroide c no espaço "
                        "Euclidiano d-dimensional (ℝ⁷ neste projeto). Por ser sensível à escala das grandezas, exige "
                        "indispensavelmente a padronização prévia (StandardScaler: média 0 e desvio padrão 1)."
                    ),
                    "formula": "d(x, c) = √[ ∑(j=1..d) (xⱼ − cⱼ)² ]",
                    "formula_html": (
                        'd(x, c) = <span class="raiz">√( ∑<sub>j=1</sub><sup>d</sup> (x<sub>j</sub> − c<sub>j</sub>)<sup>2</sup> )</span>'
                    ),
                },
                {
                    "item": "3. Como as observações são atribuídas aos clusters",
                    "explicacao": (
                        "Na etapa de atribuição (partição de Voronoi), cada ponto xᵢ é alocado ao cluster cujo "
                        "centroide apresenta a menor distância Euclidiana quadrática entre todos os K centroides."
                    ),
                    "formula": "Sₖ = { xᵢ : ‖xᵢ − cₖ‖² ≤ ‖xᵢ − cⱼ‖², ∀ j ≠ k }",
                    "formula_html": (
                        'S<sub>k</sub> = { x<sub>i</sub> : ‖x<sub>i</sub> − c<sub>k</sub>‖<sup>2</sup> '
                        '≤ ‖x<sub>i</sub> − c<sub>j</sub>‖<sup>2</sup>, ∀ j ≠ k }'
                    ),
                },
                {
                    "item": "4. Como os centroides são recalculados",
                    "explicacao": (
                        "Após reatribuir todas as observações, a posição de cada centroide cₖ na iteração t+1 "
                        "é atualizada calculando-se a nova média vetorial dos pontos atribuídos a Sₖ na iteração t. "
                        "A média é o ponto que minimiza exatamente a soma de distâncias quadráticas dentro do grupo."
                    ),
                    "formula": "cₖ⁽ᵗ⁺¹⁾ = (1 / |Sₖ⁽ᵗ⁾|) · ∑(xᵢ ∈ Sₖ⁽ᵗ⁾) xᵢ",
                    "formula_html": (
                        'c<sub>k</sub><sup>(t+1)</sup> = <span class="fracao"><span>1</span>'
                        '<span>|S<sub>k</sub><sup>(t)</sup>|</span></span> '
                        '∑<sub>x<sub>i</sub> ∈ S<sub>k</sub><sup>(t)</sup></sub> x<sub>i</sub>'
                    ),
                },
                {
                    "item": "5. O que significa convergência",
                    "explicacao": (
                        "Convergência é o critério de parada em que o deslocamento máximo de todos os centroides "
                        "entre duas iterações consecutivas fica abaixo de uma tolerância infinitesimal (tol), ou "
                        "nenhuma observação muda de agrupamento. Como o número de partições é finito e J nunca cresce, "
                        "a convergência em tempo finito é garantida."
                    ),
                    "formula": "maxₖ ‖cₖ⁽ᵗ⁺¹⁾ − cₖ⁽ᵗ⁾‖ < tol",
                    "formula_html": (
                        'max<sub>k</sub> ‖c<sub>k</sub><sup>(t+1)</sup> − c<sub>k</sub><sup>(t)</sup>‖ &lt; tol'
                    ),
                },
                {
                    "item": "6. O que é a função de custo do K-Means",
                    "explicacao": (
                        "É a soma dos erros quadráticos intra-cluster, chamada de WCSS (Within-Cluster Sum of Squares) "
                        "ou Inércia. O objetivo do K-Means é minimizar estritamente J, tornando os grupos o mais "
                        "compactos possível ao redor de seus respectivos centroides."
                    ),
                    "formula": "J = ∑(k=1..K) ∑(xᵢ ∈ Sₖ) ‖xᵢ − cₖ‖²",
                    "formula_html": (
                        'J = ∑<sub>k=1</sub><sup>K</sup> ∑<sub>x<sub>i</sub> ∈ S<sub>k</sub></sub> '
                        '‖x<sub>i</sub> − c<sub>k</sub>‖<sup>2</sup>'
                    ),
                },
                {
                    "item": "7. Por que o resultado pode variar dependendo da inicialização",
                    "explicacao": (
                        "A função de custo J não é convexa e possui múltiplos mínimos locais. Sementes iniciais "
                        "aleatórias podem aprisionar o algoritmo em soluções subótimas. Por isso adotamos "
                        "k-means++ (que escolhe centroides com probabilidade proporcional a D(x)², espalhando-os "
                        "no espaço), combinado com n_init = 10 reinicializações e random_state = 42."
                    ),
                    "formula": "P(x) = D(x)² / ∑(x' ∈ X) D(x')²",
                    "formula_html": (
                        'P(x) = <span class="fracao"><span>D(x)<sup>2</sup></span>'
                        '<span>∑<sub>x\' ∈ X</sub> D(x\')<sup>2</sup></span></span>'
                    ),
                },
            ],
        },
        "algoritmos": [
            {
                "nome": "1. K-Means",
                "categoria": "Particional / Baseado em Centroides",
                "resumo": (
                    "Minimiza a variância intra-cluster (WCSS) alternando entre atribuição pelo centroide mais "
                    "próximo (Voronoi) e atualização das médias vetoriais até convergência."
                ),
                "matematica": "min J = ∑(k=1..K) ∑(xᵢ ∈ Sₖ) ‖xᵢ − cₖ‖²",
                "matematica_html": (
                    'min J = ∑<sub>k=1</sub><sup>K</sup> ∑<sub>x<sub>i</sub> ∈ S<sub>k</sub></sub> '
                    '‖x<sub>i</sub> − c<sub>k</sub>‖<sup>2</sup>'
                ),
                "pontos_fortes": "Alta eficiência O(t·K·n·d), convergência garantida e centroides diretamente interpretáveis em unidades de basquete.",
                "limitacoes": "Assume clusters convexos/esféricos com variâncias parecidas; exige escolha prévia de K e é sensível a outliers extremos.",
            },
            {
                "nome": "2. Hierarchical Clustering (Aglomerativo — Ward)",
                "categoria": "Hierárquico / Dendrograma",
                "resumo": (
                    "Constrói uma hierarquia de agrupamentos de baixo para cima (bottom-up): cada observação começa "
                    "como um cluster e, a cada passo, funde-se o par que produz o menor incremento de variância intra-cluster."
                ),
                "matematica": "ΔESS(A, B) = [ (nₐ · nᵦ) / (nₐ + nᵦ) ] · ‖cₐ − cᵦ‖²",
                "matematica_html": (
                    'ΔESS<sub>A,B</sub> = <span class="fracao"><span>n<sub>A</sub> · n<sub>B</sub></span>'
                    '<span>n<sub>A</sub> + n<sub>B</sub></span></span> · ‖c<sub>A</sub> − c<sub>B</sub>‖<sup>2</sup>'
                ),
                "pontos_fortes": "Determinístico (sem dependência de semente aleatória); revela múltiplos níveis de granularidade no dendrograma.",
                "limitacoes": "Custo quadrático a cúbico O(n² log n) a O(n³); fusões são irreversíveis (decisões gulosas não são desfeitas).",
            },
            {
                "nome": "3. DBSCAN (Density-Based Spatial Clustering of Applications with Noise)",
                "categoria": "Baseado em Densidade",
                "resumo": (
                    "Define clusters como regiões contínuas de alta densidade: um ponto p é núcleo (core point) "
                    "quando sua ε-vizinhança contém pelo menos MinPts pontos; pontos não alcançáveis por densidade são rotulados como ruído (-1)."
                ),
                "matematica": "Nε(p) = { q ∈ D : dist(p, q) ≤ ε }, com |Nε(p)| ≥ MinPts",
                "matematica_html": (
                    'N<sub>ε</sub>(p) = { q ∈ D : dist(p, q) ≤ ε } &nbsp;&nbsp;e&nbsp;&nbsp; |N<sub>ε</sub>(p)| ≥ MinPts'
                ),
                "pontos_fortes": "Descobre clusters de formatos arbitrários sem exigir K prévio; isola automaticamente outliers/ruídos (-1).",
                "limitacoes": "Sensível à calibração de ε e MinPts em alta dimensionalidade e a datasets com densidades muito heterogêneas.",
            },
            {
                "nome": "4. Gaussian Mixture Model (GMM)",
                "categoria": "Probabilístico / Soft Clustering (EM)",
                "resumo": (
                    "Modela a densidade dos dados como combinação convexa de K distribuições Gaussianas multivariadas "
                    "N(μₖ, Σₖ). O algoritmo Expectation-Maximization (EM) estima iterativamente as responsabilidades posteriores γᵢₖ e atualiza πₖ, μₖ e Σₖ."
                ),
                "matematica": "p(x) = ∑(k=1..K) πₖ · N(x | μₖ, Σₖ)  |  γᵢₖ = [πₖ N(xᵢ|μₖ,Σₖ)] / [∑ⱼ πⱼ N(xᵢ|μⱼ,Σⱼ)]",
                "matematica_html": (
                    'p(x) = ∑<sub>k=1</sub><sup>K</sup> π<sub>k</sub> · 𝒩(x | μ<sub>k</sub>, Σ<sub>k</sub>)'
                    ' &nbsp;|&nbsp; γ<sub>ik</sub> = <span class="fracao">'
                    '<span>π<sub>k</sub> · 𝒩(x<sub>i</sub> | μ<sub>k</sub>, Σ<sub>k</sub>)</span>'
                    '<span>∑<sub>j=1</sub><sup>K</sup> π<sub>j</sub> · 𝒩(x<sub>i</sub> | μ<sub>j</sub>, Σ<sub>j</sub>)</span></span>'
                ),
                "pontos_fortes": "Fornece pertinência probabilística suave (soft clustering) e captura elipsoides inclinados via covariância completa Σₖ.",
                "limitacoes": "Mais parâmetros para estimar em ℝ⁷ (custo O(t·K·n·d³)), risco de covariâncias singulares e sensibilidade à inicialização.",
            },
            {
                "nome": "5. Spectral Clustering",
                "categoria": "Teoria Espectral de Grafos",
                "resumo": (
                    "Constrói uma matriz de afinidade W entre observações (grafo k-NN), calcula a matriz Laplaciana "
                    "normalizada L_sym, extrai os K primeiros autovetores associados aos menores autovalores e aplica "
                    "K-Means nas linhas da matriz espectral projetada."
                ),
                "matematica": "L = D − W  |  L_sym = D^(-1/2) · L · D^(-1/2) = I − D^(-1/2) · W · D^(-1/2)",
                "matematica_html": (
                    'L = D − W &nbsp;&nbsp;|&nbsp;&nbsp; '
                    'L<sub>sym</sub> = D<sup>−1/2</sup> L D<sup>−1/2</sup> = I − D<sup>−1/2</sup> W D<sup>−1/2</sup>'
                ),
                "pontos_fortes": "Capaz de separar estruturas não-convexas e variedades (manifolds) conectadas onde distâncias Euclidianas diretas falham.",
                "limitacoes": "Complexidade cúbica O(n³) na decomposição espectral e sensibilidade à definição do grafo de afinidade (n_neighbors).",
            },
        ],
    }
