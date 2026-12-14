"""Rotas das páginas e da API."""

from flask import Blueprint, jsonify, render_template, request

from analise import VARIAVEIS_ANALISADAS, TIMES_ANALISADOS
from selecao_variaveis import base as sv_base
from selecao_variaveis import MODULOS_INDEPENDENTES, ORDEM_MODULOS
from servicos.servico_relatorio import ServicoRelatorio
from servicos.servico_projeto2 import ServicoProjeto2
from servicos.servico_projeto3 import ServicoProjeto3


def criar_blueprint(
    servico: ServicoRelatorio,
    servico_p2: ServicoProjeto2 | None = None,
    servico_p3: ServicoProjeto3 | None = None,
) -> Blueprint:
    rotas = Blueprint("relatorio", __name__)
    if servico_p2 is None:
        servico_p2 = ServicoProjeto2(servico._repositorio)
    if servico_p3 is None:
        servico_p3 = ServicoProjeto3(servico._repositorio)

    @rotas.get("/health")
    def verificacao_de_saude():
        return jsonify({"status": "ok", "servico": "quadra-analitica"})

    @rotas.get("/")
    def pagina_principal():
        return render_template(
            "visao_geral.html",
            times=TIMES_ANALISADOS,
            variaveis=VARIAVEIS_ANALISADAS,
            pagina_ativa="visao_geral",
        )

    @rotas.get("/comparativo")
    def pagina_comparativo():
        return render_template(
            "comparativo.html",
            times=TIMES_ANALISADOS,
            variaveis=VARIAVEIS_ANALISADAS,
            pagina_ativa="comparativo",
        )

    @rotas.get("/qualidade")
    def pagina_qualidade():
        return render_template(
            "qualidade.html",
            pagina_ativa="qualidade",
        )

    @rotas.get("/dicionario")
    def pagina_dicionario():
        return render_template(
            "dicionario.html",
            pagina_ativa="dicionario",
        )

    @rotas.get("/api/dicionario")
    def api_dicionario():
        return jsonify(servico.dicionario())

    @rotas.get("/api/qualidade")
    def api_qualidade():
        return jsonify(servico.qualidade())

    @rotas.get("/assimetria")
    def pagina_assimetria():
        return render_template(
            "assimetria.html",
            times=TIMES_ANALISADOS,
            variaveis=VARIAVEIS_ANALISADAS,
            pagina_ativa="assimetria",
        )

    @rotas.get("/cv")
    def pagina_cv():
        return render_template("cv.html", pagina_ativa="cv")

    @rotas.get("/iqr")
    def pagina_iqr():
        return render_template("iqr.html", pagina_ativa="iqr")

    @rotas.get("/api/assimetria")
    def api_assimetria():
        return jsonify(servico.assimetria())

    @rotas.get("/api/cv")
    def api_cv():
        return jsonify(servico.cv())

    @rotas.get("/api/iqr")
    def api_iqr():
        return jsonify(servico.iqr())

    @rotas.get("/sintese")
    def pagina_sintese():
        return render_template("sintese.html", pagina_ativa="sintese")

    @rotas.get("/api/sintese")
    def api_sintese():
        return jsonify(servico.sintese())

    @rotas.get("/api/perfil-z")
    def api_perfil_z():
        return jsonify(servico.perfil_z())

    @rotas.get("/api/descritivas")
    def api_descritivas():
        return jsonify(servico.tabela_descritiva())

    @rotas.get("/api/estatisticas")
    def api_estatisticas():
        time = request.args.get("time", "Todos", type=str).strip()
        variavel = request.args.get(
            "variavel", VARIAVEIS_ANALISADAS[0], type=str
        ).strip()
        return jsonify(servico.estatisticas(time, variavel))

    # =========================================================================
    # ROTAS DO PROJETO 2 (CLUSTERING)
    # =========================================================================

    @rotas.get("/projeto2")
    def pagina_projeto2_visao_geral():
        """Painel de Avaliação de Requisitos e Visão Geral do Projeto 2."""
        return render_template(
            "projeto2_visao_geral.html",
            pagina_ativa="projeto2_visao_geral",
            projeto_ativo=2,
            times=TIMES_ANALISADOS,
        )

    @rotas.get("/projeto2/parte1")
    def pagina_projeto2_parte1():
        """Parte 1: K-Means (Dallas Mavericks & Indiana Pacers) com k=2,3,4."""
        return render_template(
            "projeto2_parte1.html",
            pagina_ativa="projeto2_parte1",
            projeto_ativo=2,
            times=TIMES_ANALISADOS,
        )

    @rotas.get("/projeto2/parte2")
    def pagina_projeto2_parte2():
        """Parte 2: Múltiplos algoritmos (Hierarchical, DBSCAN, GMM, Spectral)."""
        return render_template(
            "projeto2_parte2.html",
            pagina_ativa="projeto2_parte2",
            projeto_ativo=2,
            times=TIMES_ANALISADOS,
        )

    @rotas.get("/projeto2/parte3")
    def pagina_projeto2_parte3():
        """Parte 3: Análise global da liga (todos os 30 times da NBA)."""
        return render_template(
            "projeto2_parte3.html",
            pagina_ativa="projeto2_parte3",
            projeto_ativo=2,
        )

    @rotas.get("/projeto2/teoria")
    def pagina_projeto2_teoria():
        """Fundamentos teóricos e matemática dos 5 algoritmos."""
        teoria_dados = servico_p2.teoria()
        return render_template(
            "projeto2_teoria.html",
            pagina_ativa="projeto2_teoria",
            projeto_ativo=2,
            teoria=teoria_dados,
        )

    # API Endpoints do Projeto 2

    @rotas.get("/api/projeto2/parte1")
    def api_projeto2_parte1():
        time = request.args.get("time", "Todos", type=str).strip()
        k = request.args.get("k", 3, type=int)
        return jsonify(servico_p2.parte1_kmeans(time=time, k=k))

    @rotas.get("/api/projeto2/comparar-k")
    def api_projeto2_comparar_k():
        time = request.args.get("time", "Todos", type=str).strip()
        algoritmo = request.args.get("algoritmo", "K-Means", type=str).strip()
        return jsonify(servico_p2.parte1_comparar_k(time=time, algoritmo=algoritmo))

    @rotas.get("/api/projeto2/parte2")
    def api_projeto2_parte2():
        time = request.args.get("time", "Todos", type=str).strip()
        k = request.args.get("k", 3, type=int)
        algoritmo = request.args.get(
            "algoritmo", "Hierarchical Clustering", type=str
        ).strip()
        return jsonify(
            servico_p2.parte2_multiplos_algoritmos(
                time=time, k=k, algoritmo=algoritmo
            )
        )

    @rotas.get("/api/projeto2/parte3")
    def api_projeto2_parte3():
        k = request.args.get("k", 4, type=int)
        algoritmo = request.args.get("algoritmo", "K-Means", type=str).strip()
        return jsonify(
            servico_p2.parte3_analise_global(k=k, algoritmo=algoritmo)
        )

    @rotas.get("/api/projeto2/teoria")
    def api_projeto2_teoria():
        return jsonify(servico_p2.teoria())

    # =========================================================================
    # ROTAS DO PROJETO 3 (SELEÇÃO DE VARIÁVEIS / FEATURE SELECTION)
    # =========================================================================

    def _contexto_p3() -> dict:
        times_p3 = servico_p3.listar_times()
        return {
            "projeto_ativo": 3,
            "times_grupo": times_p3["grupo"],
            "times_liga": times_p3["liga"],
            "alvos": [
                {
                    "codigo": cod,
                    "nome": sv_base.rotulo_variavel(cod),
                    "unidade": sv_base.unidade_variavel(cod),
                }
                for cod in sv_base.ALVOS_DISPONIVEIS
            ],
            "modulos_lista": [
                {"id": mid, "nome": MODULOS_INDEPENDENTES[mid]["nome"]}
                for mid in ORDEM_MODULOS
            ],
            "modos_tratamento": sv_base.MODOS_TRATAMENTO,
        }

    @rotas.get("/projeto3")
    def pagina_projeto3_visao_geral():
        """Hub de Avaliação e Visão Geral do Projeto 3."""
        return render_template(
            "projeto3_visao_geral.html",
            pagina_ativa="projeto3_visao_geral",
            **_contexto_p3(),
        )

    @rotas.get("/projeto3/metodos")
    def pagina_projeto3_metodos():
        """Módulos independentes (Pearson, Spearman, p-value, VIF, MI, RF, LASSO, Permutation)."""
        return render_template(
            "projeto3_metodos.html",
            pagina_ativa="projeto3_metodos",
            **_contexto_p3(),
        )

    @rotas.get("/projeto3/hibrido")
    def pagina_projeto3_hibrido():
        """Ranking Híbrido interativo e comparativo entre times para o mesmo alvo."""
        return render_template(
            "projeto3_hibrido.html",
            pagina_ativa="projeto3_hibrido",
            **_contexto_p3(),
        )

    @rotas.get("/projeto3/diagnostico")
    def pagina_projeto3_diagnostico():
        """Auditoria dos 12 problemas de Feature Selection e tratamento de variáveis."""
        return render_template(
            "projeto3_diagnostico.html",
            pagina_ativa="projeto3_diagnostico",
            **_contexto_p3(),
        )

    @rotas.get("/projeto3/relatorio")
    def pagina_projeto3_relatorio():
        """Relatório técnico, critérios matemáticos, Feature Selection vs. PCA e limitações."""
        return render_template(
            "projeto3_relatorio.html",
            pagina_ativa="projeto3_relatorio",
            relatorio=servico_p3.relatorio_tecnico(),
            **_contexto_p3(),
        )

    # API Endpoints do Projeto 3

    @rotas.get("/api/projeto3/analise")
    def api_projeto3_analise():
        time = request.args.get("time", "Dallas Mavericks", type=str).strip()
        alvo = request.args.get("alvo", "PTS", type=str).strip()
        modo = request.args.get("modo", sv_base.MODO_PADRAO, type=str).strip()
        return jsonify(
            servico_p3.analise_completa(time=time, alvo=alvo, modo_tratamento=modo)
        )

    @rotas.get("/api/projeto3/modulo/<modulo_id>")
    def api_projeto3_modulo(modulo_id: str):
        time = request.args.get("time", "Dallas Mavericks", type=str).strip()
        alvo = request.args.get("alvo", "PTS", type=str).strip()
        modo = request.args.get("modo", sv_base.MODO_PADRAO, type=str).strip()
        return jsonify(
            servico_p3.executar_modulo(
                modulo_id=modulo_id, time=time, alvo=alvo, modo_tratamento=modo
            )
        )

    @rotas.get("/api/projeto3/hibrido")
    def api_projeto3_hibrido():
        time = request.args.get("time", "Dallas Mavericks", type=str).strip()
        alvo = request.args.get("alvo", "PTS", type=str).strip()
        modo = request.args.get("modo", sv_base.MODO_PADRAO, type=str).strip()
        time_comp = request.args.get("time_comparacao", "", type=str).strip() or None
        metodos_raw = request.args.get("metodos", "", type=str).strip()
        metodos = [m.strip() for m in metodos_raw.split(",") if m.strip()] if metodos_raw else None
        return jsonify(
            servico_p3.ranking_hibrido(
                time=time,
                alvo=alvo,
                metodos=metodos,
                modo_tratamento=modo,
                time_comparacao=time_comp,
            )
        )

    @rotas.get("/api/projeto3/diagnostico")
    def api_projeto3_diagnostico():
        time = request.args.get("time", "Dallas Mavericks", type=str).strip()
        alvo = request.args.get("alvo", "PTS", type=str).strip()
        modo = request.args.get("modo", sv_base.MODO_PADRAO, type=str).strip()
        return jsonify(
            servico_p3.diagnostico(time=time, alvo=alvo, modo_tratamento=modo)
        )

    @rotas.get("/api/projeto3/relatorio")
    def api_projeto3_relatorio():
        return jsonify(servico_p3.relatorio_tecnico())

    return rotas
