"""Serviço de aplicação para os requisitos do Projeto 3 (Seleção de Variáveis)."""

from __future__ import annotations

from typing import Any

import pandas as pd

from analise import TIMES_ANALISADOS
from excecoes import ErroAplicacao
from infraestrutura.repositorio_dados import RepositorioDados
import selecao_variaveis
from selecao_variaveis import base as sv_base
from selecao_variaveis import diagnostico as sv_diag
from selecao_variaveis import hibrido as sv_hib


class ServicoProjeto3:
    """Orquestra a execução dos módulos independentes de Feature Selection com cache."""

    def __init__(self, repositorio: RepositorioDados) -> None:
        self._repositorio = repositorio
        self._cache_completo: dict[tuple[str, str, str], dict[str, Any]] = {}
        self._times_liga_cache: list[str] | None = None

    def listar_times(self) -> dict[str, list[str]]:
        """Retorna times do grupo em destaque e todos os 30 times da liga."""
        if self._times_liga_cache is None:
            fonte, _ = self._repositorio.obter_bases_brutas()
            self._times_liga_cache = sorted(fonte["TEAM_NAME"].dropna().astype(str).unique().tolist())
        outros = [t for t in self._times_liga_cache if t not in TIMES_ANALISADOS]
        return {
            "grupo": list(TIMES_ANALISADOS) + ["Ambos os Times"],
            "liga": outros,
            "todos_times": self._times_liga_cache,
        }

    def _obter_df_time(self, time: str) -> pd.DataFrame:
        if time == "Ambos os Times" or time == "Todos":
            return self._repositorio.obter_dados()
        if time in TIMES_ANALISADOS:
            df = self._repositorio.obter_dados()
            return df[df["TEAM_NAME"] == time].copy()

        fonte, _ = self._repositorio.obter_bases_brutas()
        if time == "Liga Completa":
            df = fonte.copy()
        else:
            times_validos = set(fonte["TEAM_NAME"].dropna().astype(str).unique())
            if time not in times_validos:
                raise ErroAplicacao(f"O time '{time}' não foi encontrado na base de dados.")
            df = fonte[fonte["TEAM_NAME"] == time].copy()

        if "GAME_DATE" in df.columns:
            df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"], errors="coerce")
            df = df.sort_values("GAME_DATE").reset_index(drop=True)
        if "Game_ID" in df.columns:
            df = df.drop_duplicates(subset=["TEAM_NAME", "Game_ID"])
        return df

    def _validar_alvo(self, alvo: str) -> None:
        if alvo not in sv_base.METADADOS_VARIAVEIS:
            permitidos = ", ".join(sv_base.ALVOS_DISPONIVEIS)
            raise ErroAplicacao(f"A variável alvo '{alvo}' não é válida. Opções: {permitidos}.")

    def _validar_modo(self, modo: str) -> str:
        if modo not in sv_base.MODOS_TRATAMENTO:
            raise ErroAplicacao(f"Modo de tratamento inválido: '{modo}'.")
        return modo

    def analise_completa(
        self,
        time: str = "Dallas Mavericks",
        alvo: str = "PTS",
        modo_tratamento: str = sv_base.MODO_PADRAO,
    ) -> dict[str, Any]:
        """Executa e armazena em cache todos os 8 módulos independentes + diagnóstico."""
        self._validar_alvo(alvo)
        modo = self._validar_modo(modo_tratamento)
        chave = (time, alvo, modo)
        if chave not in self._cache_completo:
            df = self._obter_df_time(time)
            res = selecao_variaveis.executar_todos_modulos(df, alvo=alvo, modo_tratamento=modo)
            res["time_selecionado"] = time
            self._cache_completo[chave] = res
        return self._cache_completo[chave]

    def executar_modulo(
        self,
        modulo_id: str,
        time: str = "Dallas Mavericks",
        alvo: str = "PTS",
        modo_tratamento: str = sv_base.MODO_PADRAO,
    ) -> dict[str, Any]:
        """Retorna o resultado isolado de um único módulo independente."""
        if modulo_id not in selecao_variaveis.MODULOS_INDEPENDENTES:
            permitidos = ", ".join(selecao_variaveis.ORDEM_MODULOS)
            raise ErroAplicacao(f"Módulo '{modulo_id}' inválido. Opções: {permitidos}.")
        completo = self.analise_completa(time=time, alvo=alvo, modo_tratamento=modo_tratamento)
        modulo = dict(completo["modulos"][modulo_id])
        modulo["time_selecionado"] = time
        modulo["n_observacoes"] = completo["n_observacoes"]
        modulo["modo_tratamento"] = completo["modo_tratamento"]
        return modulo

    def ranking_hibrido(
        self,
        time: str = "Dallas Mavericks",
        alvo: str = "PTS",
        metodos: list[str] | None = None,
        modo_tratamento: str = sv_base.MODO_PADRAO,
        time_comparacao: str | None = None,
    ) -> dict[str, Any]:
        """Gera o Ranking Híbrido para os métodos escolhidos e o comparativo entre dois times."""
        if metodos:
            invalidos = [m for m in metodos if m not in selecao_variaveis.MODULOS_INDEPENDENTES]
            if invalidos:
                raise ErroAplicacao(f"Método(s) inválido(s) no ranking híbrido: {', '.join(invalidos)}.")

        completo_a = self.analise_completa(time=time, alvo=alvo, modo_tratamento=modo_tratamento)
        hib_a = sv_hib.construir_ranking_hibrido(
            completo_a["modulos"],
            metodos_escolhidos=metodos,
            alvo=alvo,
        )

        # Definir time B para demonstrar OBS-2 (variáveis mudam entre times para o mesmo alvo)
        if not time_comparacao or time_comparacao == time:
            time_b = "Indiana Pacers" if time != "Indiana Pacers" else "Dallas Mavericks"
        else:
            time_b = time_comparacao

        completo_b = self.analise_completa(time=time_b, alvo=alvo, modo_tratamento=modo_tratamento)
        hib_b = sv_hib.construir_ranking_hibrido(
            completo_b["modulos"],
            metodos_escolhidos=hib_a["metodos_selecionados"],
            alvo=alvo,
        )
        comp_times = sv_hib.comparar_times_mesmo_alvo(
            nome_time_a=time,
            hibrido_a=hib_a,
            nome_time_b=time_b,
            hibrido_b=hib_b,
            alvo=alvo,
        )

        return {
            "time_selecionado": time,
            "alvo": alvo,
            "alvo_nome": completo_a["alvo_nome"],
            "alvo_unidade": completo_a["alvo_unidade"],
            "modo_tratamento": modo_tratamento,
            "n_observacoes": completo_a["n_observacoes"],
            "hibrido": hib_a,
            "comparativo_times": comp_times,
        }

    def diagnostico(
        self,
        time: str = "Dallas Mavericks",
        alvo: str = "PTS",
        modo_tratamento: str = sv_base.MODO_PADRAO,
    ) -> dict[str, Any]:
        """Retorna a auditoria completa dos 12 problemas e variáveis problemáticas."""
        completo = self.analise_completa(time=time, alvo=alvo, modo_tratamento=modo_tratamento)
        return {
            "time_selecionado": time,
            "alvo": alvo,
            "alvo_nome": completo["alvo_nome"],
            "modo_tratamento": completo["modo_tratamento"],
            "modos_disponiveis": completo["modos_disponiveis"],
            **completo["diagnostico"],
        }

    def relatorio_tecnico(self) -> dict[str, Any]:
        """Retorna critérios matemáticos, comparação Seleção vs. PCA e limitações."""
        return sv_diag.obter_relatorio_tecnico_p3()
