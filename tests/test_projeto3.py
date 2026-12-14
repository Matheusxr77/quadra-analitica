"""Testes automatizados dos requisitos integrais do Projeto 3 (Feature Selection)."""

from pathlib import Path
import pytest

from app import criar_aplicacao
from configuracao import Configuracao


@pytest.fixture(scope="module")
def cliente():
    configuracao = Configuracao(
        caminho_dados=Path(__file__).parents[1] / "dados" / "stats_times_regular_final.csv",
        limite_requisicao=1024 * 1024,
    )
    return criar_aplicacao(configuracao).test_client()


def test_rotas_html_projeto3_respondem_200_sem_latex_cru(cliente):
    rotas = [
        "/projeto3",
        "/projeto3/metodos",
        "/projeto3/hibrido",
        "/projeto3/diagnostico",
        "/projeto3/relatorio",
    ]
    for rota in rotas:
        resposta = cliente.get(rota)
        assert resposta.status_code == 200, f"Falha na rota {rota}"
        html = resposta.data.decode("utf-8")
        assert "PROJETO 3" in html or "Projeto 3" in html
        for token_proibido in ("\\frac", "\\sum", "\\mathbb", "\\mathcal", "$O(", "$D("):
            assert token_proibido not in html, f"LaTeX cru '{token_proibido}' encontrado em {rota}"


def test_menu_contem_divisao_projeto1_projeto2_e_projeto3(cliente):
    resposta = cliente.get("/projeto3")
    assert resposta.status_code == 200
    assert b"menu-projeto-3" in resposta.data
    assert b"menu-projeto-2" in resposta.data
    assert b"menu-projeto-1" in resposta.data
    assert b"tag-p3" in resposta.data
    assert b"filtro-projeto-menu" in resposta.data


def test_modulos_independentes_projeto3_retornam_tops_e_criterios(cliente):
    modulos = [
        "pearson",
        "spearman",
        "pvalue",
        "vif",
        "mutual_information",
        "random_forest",
        "lasso",
        "permutation",
    ]
    for mod in modulos:
        resp = cliente.get(f"/api/projeto3/modulo/{mod}?time=Dallas%20Mavericks&alvo=PTS&modo=tratado")
        assert resp.status_code == 200, f"Falha no módulo {mod}"
        dados = resp.get_json()
        assert dados["id"] == mod
        assert len(dados["top_3"]) == 3
        assert len(dados["top_5"]) == 5
        assert len(dados["top_10"]) == 10
        assert len(dados["criterios"]) >= 3
        assert len(dados["interpretacao"]) > 40
        assert dados["n_observacoes"] == 74


def test_alvos_e_times_distintos_atualizam_selecao(cliente):
    # Mesmo time, alvos diferentes (PTS vs AST)
    r_pts = cliente.get("/api/projeto3/modulo/pearson?time=Indiana%20Pacers&alvo=PTS").get_json()
    r_ast = cliente.get("/api/projeto3/modulo/pearson?time=Indiana%20Pacers&alvo=AST").get_json()
    assert r_pts["alvo"] == "PTS"
    assert r_ast["alvo"] == "AST"
    assert r_pts["top_3"] != r_ast["top_3"]

    # Qualquer time da liga NBA também funciona (ex.: Denver Nuggets)
    r_den = cliente.get("/api/projeto3/modulo/random_forest?time=Denver%20Nuggets&alvo=PTS")
    assert r_den.status_code == 200
    assert r_den.get_json()["time_selecionado"] == "Denver Nuggets"


def test_modos_de_tratamento_leakage_e_multicolinearidade(cliente):
    # Prevenção estrita de data leakage para PTS remove FGM, FG3M, FTM e mantém >= 10 variáveis
    r_estrito = cliente.get("/api/projeto3/analise?time=Dallas%20Mavericks&alvo=PTS&modo=sem_leakage_estrito")
    assert r_estrito.status_code == 200
    d_est = r_estrito.get_json()
    for vazamento in ("FGM", "FG3M", "FTM"):
        assert vazamento not in d_est["variaveis_independentes"]
    assert d_est["n_variaveis_independentes"] >= 10

    # Modo bruto inclui OREB, DREB e REB juntos -> VIF crítico detectado
    r_bruto = cliente.get("/api/projeto3/modulo/vif?time=Dallas%20Mavericks&alvo=PTS&modo=bruto")
    assert r_bruto.status_code == 200
    d_bruto = r_bruto.get_json()
    assert d_bruto["qtd_criticas"] >= 3


def test_ranking_hibrido_customizavel_e_comparacao_obs2(cliente):
    resp = cliente.get(
        "/api/projeto3/hibrido?time=Dallas%20Mavericks&time_comparacao=Indiana%20Pacers"
        "&alvo=AST&metodos=pearson,random_forest,permutation,lasso"
    )
    assert resp.status_code == 200
    dados = resp.get_json()
    hib = dados["hibrido"]
    assert hib["metodos_selecionados"] == ["pearson", "random_forest", "permutation", "lasso"]
    assert len(hib["top_3"]) == 3
    assert len(hib["top_5"]) == 5
    assert len(hib["top_10"]) == 10
    # Cada item traz a posição em todos os métodos selecionados
    primeiro = hib["ranking"][0]
    for m in ("pearson", "random_forest", "permutation", "lasso"):
        assert m in primeiro["posicoes_por_metodo"]

    comp = dados["comparativo_times"]
    assert comp["time_a"] == "Dallas Mavericks"
    assert comp["time_b"] == "Indiana Pacers"
    assert 0.0 <= comp["jaccard_top5"] <= 1.0
    assert len(comp["tabela_comparativa"]) > 0


def test_diagnostico_12_problemas_e_relatorio_tecnico(cliente):
    r_diag = cliente.get("/api/projeto3/diagnostico?time=Dallas%20Mavericks&alvo=PTS")
    assert r_diag.status_code == 200
    diag = r_diag.get_json()
    assert len(diag["verificacoes_12"]) == 12
    assert len(diag["variaveis_problematicas"]) >= 4

    r_rel = cliente.get("/api/projeto3/relatorio")
    assert r_rel.status_code == 200
    rel = r_rel.get_json()
    assert len(rel["tecnicas_matematica"]) == 8
    assert len(rel["selecao_vs_pca"]["diferencas"]) == 4
    assert len(rel["limitacoes"]) >= 3
    for tec in rel["tecnicas_matematica"]:
        assert "\\frac" not in tec["formula_html"]


def test_validacao_erros_projeto3(cliente):
    assert cliente.get("/api/projeto3/analise?time=TimeInvalido&alvo=PTS").status_code == 400
    assert cliente.get("/api/projeto3/analise?time=Dallas%20Mavericks&alvo=INEXISTENTE").status_code == 400
    assert cliente.get("/api/projeto3/modulo/invalido?time=Dallas%20Mavericks&alvo=PTS").status_code == 400
    assert cliente.get("/api/projeto3/analise?time=Dallas%20Mavericks&alvo=PTS&modo=invalido").status_code == 400


def test_modo_padrao_remove_leakage_indireto_de_pts(cliente):
    # Sem parâmetro de modo, o padrão é a prevenção de leakage.
    dados = cliente.get("/api/projeto3/analise?time=Dallas%20Mavericks&alvo=PTS").get_json()
    assert dados["modo_tratamento"] == "sem_leakage_estrito"
    # Aproveitamento × tentativas reconstrói FGM/FG3M/FTM: os percentuais também saem.
    for vazamento in ("FGM", "FG3M", "FTM", "FG_PCT", "FG3_PCT", "FT_PCT"):
        assert vazamento not in dados["variaveis_independentes"]
    assert dados["modulos"]["pvalue"]["r2_modelo"] < 0.99

    # O modo sem prevenção continua disponível só para demonstrar o R² inflado.
    sem = cliente.get("/api/projeto3/analise?time=Dallas%20Mavericks&alvo=PTS&modo=tratado").get_json()
    assert sem["modulos"]["pvalue"]["r2_modelo"] > 0.999


def test_vif_fica_fora_do_ranking_hibrido(cliente):
    dados = cliente.get(
        "/api/projeto3/hibrido?time=Dallas%20Mavericks&alvo=AST&metodos=pearson,vif,lasso"
    ).get_json()
    hib = dados["hibrido"]
    assert hib["metodos_selecionados"] == ["pearson", "lasso"]
    assert hib["metodos_ignorados"] == ["vif"]
    assert "vif" not in hib["ranking"][0]["posicoes_por_metodo"]
