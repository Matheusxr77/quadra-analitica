"""Testes automatizados dos requisitos integrais do Projeto 2 (Clustering)."""

from pathlib import Path
import pytest
from app import criar_aplicacao
from configuracao import Configuracao


@pytest.fixture
def cliente():
    configuracao = Configuracao(
        caminho_dados=Path(__file__).parents[1] / "dados" / "stats_times_regular_final.csv",
        limite_requisicao=1024 * 1024,
    )
    return criar_aplicacao(configuracao).test_client()


def test_rotas_html_projeto2_respondem_200_sem_latex_cru(cliente):
    rotas = [
        "/projeto2",
        "/projeto2/parte1",
        "/projeto2/parte2",
        "/projeto2/parte3",
        "/projeto2/teoria",
    ]
    for rota in rotas:
        resposta = cliente.get(rota)
        assert resposta.status_code == 200, f"Falha na rota {rota}"
        html = resposta.data.decode("utf-8")
        assert "PROJETO 2" in html or "Projeto 2" in html
        # Garante que nenhuma fórmula LaTeX crua vazou para o navegador
        for token_proibido in ("\\frac", "\\sum", "\\mathbb", "\\mathcal", "$O(", "$D("):
            assert token_proibido not in html, f"LaTeX cru '{token_proibido}' encontrado em {rota}"


def test_menu_contem_divisao_projeto1_e_projeto2(cliente):
    resposta = cliente.get("/projeto2")
    assert resposta.status_code == 200
    assert b"menu-projeto-2" in resposta.data
    assert b"menu-projeto-1" in resposta.data
    assert b"tag-p2" in resposta.data
    assert b"tag-p1" in resposta.data
    assert b"filtro-projeto-menu" in resposta.data


def test_api_projeto2_parte1_kmeans_retorna_dados_completos(cliente):
    for k in (2, 3, 4):
        resposta = cliente.get(f"/api/projeto2/parte1?time=Todos&k={k}")
        assert resposta.status_code == 200
        dados = resposta.get_json()
        assert dados["k"] == k
        assert len(dados["clusters"]) == k
        assert -1.0 <= dados["score_silhueta"] <= 1.0
        assert dados["inercia"] > 0
        assert len(dados["pontos_scatter"]) == 149
        # Pontos do scatter possuem todas as 7 variáveis brutas para troca de eixos
        for var in ("PTS", "REB", "AST", "STL", "BLK", "PF", "FG3M"):
            assert var in dados["pontos_scatter"][0]
        assert len(dados["centroides_scatter"]) == k
        assert "radar" in dados
        assert "boxplots" in dados
        # Boxplots possuem estatística descritiva completa (incluindo IQR)
        assert "iqr" in dados["boxplots"]["PTS"][0]
        assert "media" in dados["boxplots"]["PTS"][0]
        assert "desvio_padrao" in dados["boxplots"]["PTS"][0]
        assert "histogramas" in dados
        assert "evolucao_temporal" in dados
        assert "barras_quantidade" in dados
        assert "comparacao_k" in dados
        assert len(dados["justificativa_parametros"]) == 4
        assert len(dados["interpretacao_textual"]) > 40
        destaques = dados["destaques_enunciado"]
        for chave in (
            "maior_pontuacao",
            "maior_assistencias",
            "maior_rebotes",
            "maior_tres_pontos",
            "maior_faltas",
            "equilibrado",
        ):
            assert chave in destaques


def test_api_projeto2_parte1_filtro_por_time(cliente):
    for time in ("Dallas Mavericks", "Indiana Pacers"):
        resposta = cliente.get(f"/api/projeto2/parte1?time={time}&k=3")
        assert resposta.status_code == 200
        dados = resposta.get_json()
        assert dados["time_selecionado"] == time
        assert dados["n_observacoes"] in (74, 75)


def test_api_projeto2_validacao_erros(cliente):
    resp_time = cliente.get("/api/projeto2/parte1?time=TimeInexistente&k=3")
    assert resp_time.status_code == 400
    assert "erro" in resp_time.get_json()

    resp_k = cliente.get("/api/projeto2/parte1?time=Todos&k=1")
    assert resp_k.status_code == 400

    resp_algo = cliente.get("/api/projeto2/parte2?algoritmo=Inexistente&k=3")
    assert resp_algo.status_code == 400


def test_api_projeto2_comparar_k(cliente):
    resposta = cliente.get("/api/projeto2/comparar-k?time=Todos&algoritmo=K-Means")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert len(dados["comparativo"]) == 3
    assert [c["k"] for c in dados["comparativo"]] == [2, 3, 4]
    assert dados["k_recomendado"] == 3
    assert len(dados["justificativa_escolha"]) > 50


def test_api_projeto2_parte2_replica_tudo_para_todos_algoritmos(cliente):
    algoritmos = [
        "Hierarchical Clustering",
        "DBSCAN",
        "Gaussian Mixture Model (GMM)",
        "Spectral Clustering",
        "K-Means",
    ]
    for algo in algoritmos:
        resposta = cliente.get(f"/api/projeto2/parte2?time=Todos&k=3&algoritmo={algo}")
        assert resposta.status_code == 200, f"Falha em Parte 2 para {algo}"
        dados = resposta.get_json()
        assert len(dados["comparativo"]) == 5
        assert dados["algoritmo_selecionado"] == algo
        assert "sintese_decisao" in dados
        det = dados["analise_detalhada"]
        assert det["algoritmo"] == algo
        assert "boxplots" in det
        assert "radar" in det
        assert "histogramas" in det
        assert "evolucao_temporal" in det
        assert "barras_quantidade" in det
        assert "comparacao_k" in det
        assert "destaques_enunciado" in det
        assert len(det["justificativa_parametros"]) >= 3
        if algo == "DBSCAN":
            # Garante calibração efetiva formando >= 2 clusters com silhueta positiva
            assert det["n_clusters_formados"] >= 2
            assert det["score_silhueta"] > 0


def test_api_projeto2_parte2_filtro_por_time(cliente):
    resposta = cliente.get("/api/projeto2/parte2?time=Dallas%20Mavericks&k=3&algoritmo=Hierarchical%20Clustering")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["time_selecionado"] == "Dallas Mavericks"
    assert dados["n_amostras"] == 74


def test_api_projeto2_parte3_analise_global_completa(cliente):
    # Valida K = 2, 3 e 4 (requisito mínimo do edital) e múltiplos algoritmos na liga
    for k in (2, 3, 4):
        resposta = cliente.get(f"/api/projeto2/parte3?k={k}&algoritmo=K-Means")
        assert resposta.status_code == 200
        dados = resposta.get_json()
        assert dados["n_times"] == 30
        assert len(dados["clusters"]) == k
        assert len(dados["tabela_times"]) == 30
        assert len(dados["perguntas_respostas"]) == 6
        assert [p["id"] for p in dados["perguntas_respostas"]] == [1, 2, 3, 4, 5, 6]
        # Verifica correlação real calculada (não mais 0.55 hardcoded)
        assert abs(dados["correlacao_pts_ast"] - 0.50) <= 0.01
        assert "0.55" not in str(dados["perguntas_respostas"])
        # Verifica benchmarking dos 5 algoritmos sobre os 30 times
        assert len(dados["benchmarking"]["comparativo"]) == 5
        # Verifica os 7 gráficos completos na escala de equipes
        det = dados["analise_detalhada"]
        assert det["evolucao_temporal"]["tipo"] == "mensal_grupos"
        assert len(det["evolucao_temporal"]["rotulos"]) >= 4
        assert "boxplots" in det
        assert "radar" in det
        assert "histogramas" in det
        assert "barras_quantidade" in det
        assert "comparacao_k" in det
        assert len(dados["mudanca_estrategia"]) > 50

    # Valida outro algoritmo (DBSCAN) na Parte 3
    resp_db = cliente.get("/api/projeto2/parte3?k=3&algoritmo=DBSCAN")
    assert resp_db.status_code == 200
    dados_db = resp_db.get_json()
    assert dados_db["algoritmo_selecionado"] == "DBSCAN"
    assert dados_db["analise_detalhada"]["n_clusters_formados"] >= 2


def test_api_projeto2_teoria(cliente):
    resposta = cliente.get("/api/projeto2/teoria")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert "kmeans" in dados
    assert len(dados["kmeans"]["topicos"]) == 7
    assert len(dados["algoritmos"]) == 5
    for topico in dados["kmeans"]["topicos"]:
        assert "formula_html" in topico
        assert "\\frac" not in topico["formula_html"]
    for algo in dados["algoritmos"]:
        assert "matematica_html" in algo
        assert "\\sum" not in algo["matematica_html"]
