const cores = ["#55b6ff", "#ffad66"];
let graficos = {};

function formatar(valor, casas = 2) {
  if (valor === null || valor === undefined) return "—";
  return Number(valor).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });
}

function destruirGrafico(nome) {
  if (graficos[nome]) graficos[nome].destroy();
}

// Todo gráfico: título, eixos com unidade e legenda.
function opcoesPadrao({ titulo, eixoX, eixoY, xLinear = false, beginAtZero = false, tooltip }) {
  const cor = "#8998aa";
  const opcoes = {
    maintainAspectRatio: false,
    scales: {
      x: { ticks: { color: cor }, grid: xLinear ? { color: "#263546" } : { display: false }, title: { display: true, text: eixoX, color: cor } },
      y: { ticks: { color: cor }, grid: { color: "#263546" }, beginAtZero, title: { display: true, text: eixoY, color: cor } },
    },
    plugins: {
      title: { display: true, text: titulo, color: "#e6edf5", font: { size: 13, weight: "600" } },
      legend: { display: true, labels: { color: "#cbd6e1", usePointStyle: true } },
    },
  };
  if (xLinear) opcoes.scales.x.type = "linear";
  if (tooltip) opcoes.plugins.tooltip = tooltip;
  return opcoes;
}

function formatarModas(item) {
  if (item.amodal) return "amodal";
  return item.modas.map((valor) => formatar(valor)).join("; ");
}

function construirCartoes(dados, time) {
  const areaCartoes = document.getElementById("cartoes-resumo");
  if (!areaCartoes) {
    return;
  }
  const estatistica = dados.por_time[time];
  const itens = [
    ["Média", estatistica.media, "desempenho médio por jogo"],
    ["Mediana", estatistica.mediana, "metade dos jogos abaixo"],
    ["Desvio padrão", estatistica.desvio_padrao, "variabilidade amostral"],
    ["CV", `${formatar(estatistica.cv_percentual)}%`, "dispersão relativa"],
  ];
  areaCartoes.innerHTML = itens.map((item) =>
    `<div class="cartao"><div class="rotulo">${item[0]}</div><div class="valor">${typeof item[1] === "string" ? item[1] : formatar(item[1])}</div><div class="detalhe">${item[2]}</div></div>`
  ).join("");
}

function construirBarras(dados) {
  const elemento = document.getElementById("grafico-barras");
  if (!elemento || typeof Chart === "undefined") {
    return;
  }
  destruirGrafico("barras");
  graficos.barras = new Chart(elemento, {
    type: "bar",
    data: { labels: Object.keys(dados.comparativo), datasets: [
      { label: "Média", data: Object.values(dados.comparativo).map((item) => item.media), backgroundColor: cores[0], borderRadius: 4 },
      { label: "Mediana", data: Object.values(dados.comparativo).map((item) => item.mediana), backgroundColor: cores[1], borderRadius: 4 },
      { label: "Moda", data: Object.values(dados.comparativo).map((item) => item.moda), backgroundColor: "#8a7cff", borderRadius: 4 },
    ] },
    options: opcoesPadrao({
      titulo: `Média, mediana e moda de ${dados.variavel} por time`,
      eixoX: "Time",
      eixoY: `${dados.variavel} (${dados.unidade})`,
      beginAtZero: true,
      tooltip: { callbacks: { label: (ctx) => {
        const item = Object.values(dados.comparativo)[ctx.dataIndex];
        if (ctx.dataset.label === "Moda") return `Moda: ${formatarModas(item)} ${dados.unidade}`;
        const linha = `${ctx.dataset.label}: ${formatar(ctx.parsed.y)} ${dados.unidade}`;
        // z da média do time (mesma referência do gráfico padronizado).
        const perfil = window.perfilZ && window.perfilZ.variaveis.find((v) => v.variavel === dados.variavel);
        const time = Object.keys(dados.comparativo)[ctx.dataIndex];
        if (ctx.dataset.label === "Média" && perfil && perfil.times[time]) return [linha, `z da média = ${formatar(perfil.times[time].z)}`];
        return linha;
      } } },
    }),
  });
}

function construirBoxplot(dados) {
  const elemento = document.getElementById("grafico-boxplot");
  if (!elemento || typeof Chart === "undefined") {
    return;
  }
  destruirGrafico("boxplot");
  const time = document.getElementById("seletor-time").value;
  const selecionados = time === "Todos" ? dados.comparativo : dados.por_time;
  const nomes = Object.keys(selecionados);
  const itens = Object.values(selecionados);
  const unidade = dados.unidade;
  graficos.boxplot = new Chart(elemento, {
    type: "boxplot",
    data: { labels: nomes, datasets: [
      {
        label: "Caixa Q1–Q3, mediana, bigodes e outliers",
        backgroundColor: "#55b6ff55",
        borderColor: cores[0],
        outlierBackgroundColor: "#ff7d7d",
        outlierBorderColor: "#ff7d7d",
        outlierRadius: 3,
        meanRadius: 0, // a média é desenhada pelo conjunto "Média" abaixo, com legenda
        itemRadius: 0,
        data: itens.map((item) => ({
          min: item.minimo,
          q1: item.q1,
          median: item.mediana,
          q3: item.q3,
          max: item.maximo,
          // Bigodes: valor observado mais extremo dentro dos limites de Tukey.
          whiskerMin: item.bigode_inferior,
          whiskerMax: item.bigode_superior,
          mean: item.media,
          outliers: item.outliers,
        })),
      },
      {
        type: "line", label: "Média", showLine: false,
        pointStyle: "crossRot", pointRadius: 8, pointBorderWidth: 2, borderColor: "#ffd166", backgroundColor: "#ffd166",
        data: nomes.map((nome, i) => ({ x: nome, y: itens[i].media })),
      },
      {
        type: "line", label: "Moda", showLine: false,
        pointStyle: "rectRot", pointRadius: 6, borderColor: "#8a7cff", backgroundColor: "#8a7cff",
        data: nomes.flatMap((nome, i) => itens[i].modas.map((moda) => ({ x: nome, y: moda }))),
      },
    ] },
    options: opcoesPadrao({
      titulo: `Distribuição de ${dados.variavel} por jogo — boxplot de Tukey (1,5×IQR)`,
      eixoX: "Time",
      eixoY: `${dados.variavel} (${unidade})`,
      tooltip: { callbacks: { label: (ctx) => {
        const item = itens[nomes.indexOf(ctx.label)] || itens[ctx.dataIndex];
        if (ctx.dataset.label === "Média") return `Média: ${formatar(ctx.parsed.y)} ${unidade}`;
        if (ctx.dataset.label === "Moda") return `Moda: ${formatar(ctx.parsed.y)} ${unidade}`;
        return [
          `Bigodes: ${formatar(item.bigode_inferior)} a ${formatar(item.bigode_superior)}`,
          `Q1: ${formatar(item.q1)} · Mediana: ${formatar(item.mediana)} · Q3: ${formatar(item.q3)}`,
          `Limites de Tukey: ${formatar(item.limite_inferior)} a ${formatar(item.limite_superior)}`,
          `Média: ${formatar(item.media)} · Moda: ${formatarModas(item)}`,
          `Outliers: ${item.quantidade_outliers}${item.quantidade_outliers ? ` (${item.outliers.map((v) => formatar(v)).join("; ")})` : ""}`,
        ];
      } } },
    }),
  });
}

function construirHistograma(dados) {
  const elemento = document.getElementById("grafico-histograma");
  if (!elemento || typeof Chart === "undefined") {
    return;
  }
  destruirGrafico("histograma");
  // Faixas e KDE calculadas no servidor.
  const hist = dados.histograma;
  const time = document.getElementById("seletor-time").value;
  const nomesTimes = Object.keys(hist.times);
  const exibidos = time === "Todos" ? nomesTimes : [time];
  const datasets = [];
  exibidos.forEach((nome) => {
    const cor = cores[nomesTimes.indexOf(nome)];
    const item = hist.times[nome];
    datasets.push({
      type: "bar", label: `${nome} — jogos por faixa`,
      data: hist.centros.map((x, i) => ({ x, y: item.contagens[i] })),
      backgroundColor: `${cor}66`, borderColor: cor, borderWidth: 1,
      barPercentage: 1, categoryPercentage: 1, order: 2,
    });
    datasets.push({
      type: "line", label: `${nome} — KDE (banda ${formatar(item.banda_kde)})`,
      data: item.kde_x.map((x, i) => ({ x, y: item.kde_frequencia[i] })),
      borderColor: cor, borderWidth: 2, pointRadius: 0, fill: false, tension: 0.3, order: 1,
    });
  });
  const opcoes = opcoesPadrao({
    titulo: `Histograma de ${dados.variavel} com KDE — faixas de ${hist.largura} (Freedman–Diaconis)`,
    eixoX: `${dados.variavel} (${dados.unidade})`,
    eixoY: "Frequência (nº de jogos)",
    xLinear: true,
    beginAtZero: true,
    tooltip: { callbacks: { label: (ctx) => ctx.dataset.type === "bar"
      ? `${ctx.dataset.label}: ${ctx.parsed.y} jogos em [${formatar(ctx.parsed.x - hist.largura / 2, 1)}; ${formatar(ctx.parsed.x + hist.largura / 2, 1)})`
      : `${ctx.dataset.label}: ${formatar(ctx.parsed.y)} jogos (densidade × n × largura)` } },
  });
  opcoes.parsing = false;
  opcoes.scales.x.min = hist.bordas[0];
  opcoes.scales.x.max = hist.bordas[hist.bordas.length - 1];
  graficos.histograma = new Chart(elemento, { type: "bar", data: { datasets }, options: opcoes });
}

// Seções de texto do servidor: interpretação e, à parte, a metodologia.
function renderizarSecoes(secoes, numerar = true) {
  return secoes.map((secao, i) => {
    const titulo = `<h4>${numerar ? `${i + 1}. ` : ""}${escaparHtml(secao.titulo)}</h4>`;
    const paragrafos = (secao.paragrafos || []).map((p) => `<p>${escaparHtml(p)}</p>`).join("");
    const metodo = (secao.metodologia || []).map((m) => `<p class="nota-metodo"><span>Método</span> ${escaparHtml(m)}</p>`).join("");
    return `<div class="secao-texto">${titulo}${paragrafos}${metodo}</div>`;
  }).join("");
}

function construirInterpretacao(dados) {
  const area = document.getElementById("texto-interpretacao");
  if (!area) {
    return;
  }
  area.innerHTML = renderizarSecoes(dados.interpretacao || [], false);
}

async function atualizarPainel() {
  const seletorTime = document.getElementById("seletor-time");
  const seletorVariavel = document.getElementById("seletor-variavel");
  if (!seletorTime || !seletorVariavel) {
    return;
  }
  const time = seletorTime.value;
  const variavel = seletorVariavel.value;
  const resposta = await fetch(`/api/estatisticas?time=${encodeURIComponent(time)}&variavel=${encodeURIComponent(variavel)}`);
  const dados = await resposta.json();
  document.getElementById("titulo-metrica").textContent = variavel;
  construirCartoes(dados, time); construirBarras(dados); construirBoxplot(dados); construirHistograma(dados); construirInterpretacao(dados);
  destacarLinhasDescritivas(variavel);
}

function destacarLinhasDescritivas(variavel) {
  document.querySelectorAll("#corpo-tabela-descritiva tr[data-variavel]").forEach((linha) => {
    linha.classList.toggle("linha-destacada", linha.dataset.variavel === variavel);
  });
}

function descreverOutliers(item) {
  if (!item.quantidade_outliers) return "—";
  return item.outliers_detalhe.map((o) => {
    const jogo = [o.data, o.confronto].filter(Boolean).map(escaparHtml).join(" · ");
    return `<span class="outlier-item"><b>${formatar(o.valor)}</b>${jogo ? ` <small>(${jogo})</small>` : ""}</span>`;
  }).join("");
}

async function carregarTabelaDescritiva() {
  const corpo = document.getElementById("corpo-tabela-descritiva");
  if (!corpo) {
    return;
  }
  const resposta = await fetch("/api/descritivas");
  const dados = await resposta.json();
  const num = (valor) => `<td class="num">${formatar(valor)}</td>`;
  corpo.innerHTML = dados.variaveis.map((grupo) => dados.times.map((time, indice) => {
    const item = grupo.times[time];
    const celulaVariavel = indice === 0
      ? `<td rowspan="${dados.times.length}" class="celula-variavel"><strong>${escaparHtml(grupo.variavel)}</strong><small>${escaparHtml(grupo.unidade)}</small></td>`
      : "";
    return `<tr data-variavel="${escaparHtml(grupo.variavel)}" class="${indice === 0 ? "inicio-grupo" : ""}">${celulaVariavel}<td>${escaparHtml(time)}</td><td class="num">${item.n}</td>${num(item.media)}${num(item.mediana)}<td class="num">${formatarModas(item)}</td>${num(item.minimo)}${num(item.maximo)}${num(item.amplitude)}${num(item.desvio_padrao)}${num(item.variancia)}${num(item.q1)}${num(item.q3)}${num(item.iqr)}<td class="num">${formatar(item.limite_inferior)} a ${formatar(item.limite_superior)}</td><td class="num">${item.quantidade_outliers}</td><td class="outliers">${descreverOutliers(item)}</td></tr>`;
  }).join("")).join("");
  const seletorVariavel = document.getElementById("seletor-variavel");
  if (seletorVariavel) destacarLinhasDescritivas(seletorVariavel.value);
}

// ---------------------------------------------------------------------------
// Qualidade dos dados
// ---------------------------------------------------------------------------

const CORES_METODOS = { zscore: "#55b6ff", iqr: "#6fd3a5", grubbs: "#ffad66", ecod: "#c49bff" };
const ROTULOS_METODOS = { zscore: "Z-score", iqr: "IQR", grubbs: "Grubbs", ecod: "ECOD", knn: "K-NN", dbscan: "DBSCAN", lof: "LOF" };

// cabecalhos: [[rótulo, numérico?]]; linhas: [{celulas: [html], classe}]
function preencherTabela(id, cabecalhos, linhas) {
  const tabela = document.getElementById(id);
  if (!tabela) return;
  tabela.innerHTML = `<thead><tr>${cabecalhos.map(([r, num]) => `<th${num ? " class=\"num\"" : ""}>${r}</th>`).join("")}</tr></thead><tbody>`
    + linhas.map((linha) => `<tr class="${linha.classe || ""}">${linha.celulas.map((c, i) => `<td${cabecalhos[i][1] ? " class=\"num\"" : ""}>${c}</td>`).join("")}</tr>`).join("")
    + "</tbody>";
}

// Frase-resumo antes da tabela; sem ocorrências, a tabela completa fica recolhida em <details>.
function aplicarVerificacao(id, verificacao) {
  const tabela = document.getElementById(id);
  if (!tabela || !verificacao) return;
  const bloco = tabela.closest(".tabela-rolavel") || tabela;
  const anterior = bloco.closest("details.verificacoes");
  const alvo = anterior || bloco;
  if (alvo.previousElementSibling?.classList.contains("resumo-verificacao")) alvo.previousElementSibling.remove();
  if (anterior) anterior.replaceWith(bloco);
  const frase = document.createElement("p");
  frase.className = `resumo-verificacao ${verificacao.sem_ocorrencias ? "sem-ocorrencias" : "com-ocorrencias"}`;
  frase.textContent = verificacao.frase;
  bloco.before(frase);
  if (verificacao.sem_ocorrencias) {
    const detalhes = document.createElement("details");
    detalhes.className = "verificacoes";
    detalhes.innerHTML = "<summary>Ver todas as verificações</summary>";
    bloco.replaceWith(detalhes);
    detalhes.appendChild(bloco);
  }
}

function classes(...nomes) {
  return nomes.filter(Boolean).join(" ");
}

function inteiro(valor) {
  return valor === null || valor === undefined ? "—" : Number(valor).toLocaleString("pt-BR");
}

function listaValores(valores) {
  return valores.length ? `<small>${valores.map((v) => formatar(v)).join("; ")}</small>` : "";
}

function contagemComValores(item) {
  return `<strong>${item.quantidade}</strong>${item.quantidade ? " " + listaValores(item.valores) : ""}`;
}

function etiquetaSimNao(sim, textoSim, textoNao) {
  return `<span class="etiqueta-classe ${sim ? "classe-forte" : "classe-consistente"}">${sim ? textoSim : textoNao}</span>`;
}

function cartaoTexto(titulo, subtitulo, itens) {
  return `<div class="cartao-texto"><h4>${escaparHtml(titulo)}</h4>${subtitulo ? `<p class="cartao-sub">${escaparHtml(subtitulo)}</p>` : ""}<dl>${itens.filter(([, v]) => v).map(([r, v]) => `<dt>${r}</dt><dd>${escaparHtml(v)}</dd>`).join("")}</dl></div>`;
}

async function carregarQualidade() {
  if (!document.querySelector("[data-pagina-qualidade]")) {
    return;
  }
  const resposta = await fetch("/api/qualidade");
  const dados = await resposta.json();
  const times = dados.times;

  const totalAusentes = dados.ausentes.reduce((t, l) => t + (l.fonte || 0), 0);
  const dup = dados.duplicatas.fonte;
  const violacoes = dados.dominio.regras.reduce((t, r) => t + r.violacoes_fonte, 0);
  const cartoes = [
    ["Valores ausentes (fonte)", inteiro(totalAusentes), `em ${inteiro(dup.registros * dados.ausentes.length)} células`],
    ["Duplicatas (fonte bruta)", inteiro(dup.linha_inteira + dup.chave_time_jogo), `linha inteira ${dup.linha_inteira} · chave time+jogo ${dup.chave_time_jogo}`],
    ["Violações de domínio", inteiro(violacoes), `${dados.dominio.regras.length} regras verificadas na fonte`],
    ["Jogos com prorrogação", inteiro(dados.dominio.jogos_prorrogacao.length), "MIN 265 ou 290 no recorte — válidos"],
  ];
  document.getElementById("q-cartoes").innerHTML = cartoes.map(([r, v, d]) =>
    `<div class="cartao"><div class="rotulo">${r}</div><div class="valor">${v}</div><div class="detalhe">${escaparHtml(d)}</div></div>`).join("");

  // Ausentes por coluna
  const celulaAusente = (q, p) => (q === null ? "—" : `${inteiro(q)} <small>(${formatar(p)}%)</small>`);
  preencherTabela("q-ausentes",
    [["Coluna"], ["Descrição"], [`Fonte completa (n = ${inteiro(dup.registros)})`, true], [`Recorte bruto (n = ${inteiro(dados.duplicatas.recorte.registros)})`, true], [`Após tratamento (n = ${inteiro(dados.duplicatas.registros_tratados)})`, true]],
    dados.ausentes.map((l) => ({ classe: l.fonte || l.recorte || l.tratado ? "linha-ocorrencia" : "", celulas: [`<code>${escaparHtml(l.coluna)}</code>`, escaparHtml(l.nome), celulaAusente(l.fonte, l.fonte_pct), celulaAusente(l.recorte, l.recorte_pct), celulaAusente(l.tratado, l.tratado_pct)] })));
  aplicarVerificacao("q-ausentes", dados.verificacoes?.ausentes);

  // Mecanismos de ausência
  document.getElementById("q-mecanismos").innerHTML = dados.mecanismos.map((m) =>
    cartaoTexto(`${m.sigla} — ${m.nome}`, "", [["Definição", m.definicao], ["Exemplo na NBA", m.exemplo], ["Consequência", m.consequencia]])).join("");

  // Testes de mecanismo e exemplo didático
  const motivo = document.getElementById("q-motivo-testes");
  if (motivo) motivo.textContent = dados.motivo_testes;
  document.getElementById("q-testes").innerHTML = dados.testes_ausencia.map((t) =>
    `<div class="cartao-texto"><h4>${escaparHtml(t.nome)}</h4><p class="cartao-sub">${escaparHtml(t.referencia)}</p>${t.paragrafos.map((p) => `<p class="cartao-paragrafo">${escaparHtml(p)}</p>`).join("")}<dl>${[["Hipóteses", t.hipotese], ["Estatística", t.estatistica], ["Decisão", t.decisao], ["Limitações", t.limitacoes], ["Neste site", t.implementado ? "Implementado; usado apenas no exemplo didático abaixo." : "Apresentado em teoria (não implementado)."]].map(([r, v]) => `<dt>${r}</dt><dd>${escaparHtml(v)}</dd>`).join("")}</dl></div>`).join("");
  const demo = dados.demonstracao;
  document.getElementById("q-demo-nota").textContent =
    `Exemplo didático: cópias do recorte com ${demo.variavel_alvo} apagado de propósito (semente ${demo.semente}); variáveis: ${demo.variaveis.join(", ")}. Decisão com α = ${formatar(demo.alfa)}. A base real não é alterada e continua com 0 ausentes; os números abaixo só ilustram como os testes seriam lidos.`;
  preencherTabela("q-demo",
    [["Cenário"], ["Como a ausência foi gerada"], ["Ausentes", true], ["Little d²", true], ["gl", true], ["p-valor", true], ["Little"], ["Fairclough LR", true], ["gl", true], ["p-valor", true], ["Fairclough"]],
    demo.cenarios.map((c) => ({ celulas: [
      `<strong>${escaparHtml(c.nome)}</strong>`, `<small>${escaparHtml(c.descricao)}</small>`, `${c.ausentes} de ${c.n}`,
      formatar(c.little.estatistica), c.little.gl, formatar(c.little.p_valor, 4), etiquetaSimNao(c.little.rejeita_mcar, "rejeita MCAR", "não rejeita MCAR"),
      formatar(c.fairclough.estatistica), c.fairclough.gl, formatar(c.fairclough.p_valor, 4), etiquetaSimNao(c.fairclough.rejeita_mcar, "rejeita MCAR", "não rejeita MCAR"),
    ] })));
  const variaveisCoef = demo.cenarios[0].fairclough.coeficientes.map((c) => c.variavel);
  preencherTabela("q-demo-coef",
    [["Fairclough: preditor (padronizado)"], ...demo.cenarios.flatMap((c) => [[`${c.nome}: razão de chances`, true], ["p (Wald)", true]])],
    variaveisCoef.map((v, i) => ({ celulas: [v, ...demo.cenarios.flatMap((c) => [formatar(c.fairclough.coeficientes[i].razao_chances), formatar(c.fairclough.coeficientes[i].p_valor, 4)])] })));

  // Duplicatas
  const rec = dados.duplicatas.recorte;
  const ocorre = (...v) => (v.some((x) => x > 0) ? "linha-ocorrencia" : "");
  preencherTabela("q-duplicatas", [["Verificação"], ["Fonte completa", true], ["Recorte do grupo", true]], [
    { celulas: ["Registros", inteiro(dup.registros), inteiro(rec.registros)] },
    { classe: ocorre(dup.linha_inteira, rec.linha_inteira), celulas: ["Linhas inteiras repetidas", inteiro(dup.linha_inteira), inteiro(rec.linha_inteira)] },
    { classe: ocorre(dup.chave_time_jogo, rec.chave_time_jogo), celulas: ["Chave (TEAM_NAME, Game_ID) repetida", inteiro(dup.chave_time_jogo), inteiro(rec.chave_time_jogo)] },
    { celulas: ["Game_ID distintos", inteiro(dup.jogos_distintos), "—"] },
    { classe: ocorre(dup.jogos_fora_do_par), celulas: ["Game_ID fora do par (≠ 2 registros)", inteiro(dup.jogos_fora_do_par), "—"] },
    { classe: ocorre(dados.duplicatas.removidos_no_tratamento), celulas: ["Removidos pelo tratamento", "—", inteiro(dados.duplicatas.removidos_no_tratamento)] },
  ]);
  aplicarVerificacao("q-duplicatas", dados.verificacoes?.duplicatas);

  // Zeros e negativos
  const comOcorrencia = dados.zeros_negativos.filter((z) => z.zeros || z.negativos);
  preencherTabela("q-zeros", [["Coluna"], ["Zeros", true], ["Negativos", true], ["Significado"]],
    comOcorrencia.map((z) => ({ classe: "linha-ocorrencia", celulas: [`<code>${escaparHtml(z.coluna)}</code><small class="unidade">${escaparHtml(z.nome)}</small>`, inteiro(z.zeros), inteiro(z.negativos), `<small>${escaparHtml(z.significado)}</small>`] }))
      .concat([{ celulas: [`<small>Demais ${dados.zeros_negativos.length - comOcorrencia.length} colunas</small>`, "0", "0", "<small>sem zeros nem negativos.</small>"] }]));
  aplicarVerificacao("q-zeros", dados.verificacoes?.zeros);

  // Fora de domínio
  const regrasOrdenadas = [...dados.dominio.regras].sort((a, b) => a.coluna.localeCompare(b.coluna));
  preencherTabela("q-dominio", [["Coluna"], ["Regra"], ["Justificativa"], [`Fora do domínio — fonte (n = ${inteiro(dup.registros)})`, true], [`Fora do domínio — recorte bruto (n = ${inteiro(rec.registros)})`, true]],
    regrasOrdenadas.map((r, i) => ({
      classe: classes(i === 0 || regrasOrdenadas[i - 1].coluna !== r.coluna ? "inicio-grupo" : "", r.violacoes_fonte || r.violacoes_recorte ? "linha-ocorrencia" : ""),
      celulas: [i === 0 || regrasOrdenadas[i - 1].coluna !== r.coluna ? `<code>${escaparHtml(r.coluna)}</code>` : "", `<strong>${escaparHtml(r.regra)}</strong>`, `<small>${escaparHtml(r.descricao)}</small>`, inteiro(r.violacoes_fonte), inteiro(r.violacoes_recorte)],
    })));
  aplicarVerificacao("q-dominio", dados.verificacoes?.dominio);
  const fonteMin = Object.fromEntries(dados.dominio.minutos_fonte.map((m) => [m.minutos, m.registros]));
  preencherTabela("q-minutos", [["MIN", true], ["Prorrogações", true], ["Registros na fonte", true], ["Registros no recorte", true], ["Leitura"]],
    dados.dominio.minutos_recorte.map((m) => ({ celulas: [inteiro(m.minutos), m.prorrogacoes ?? "fora", inteiro(fonteMin[m.minutos]), inteiro(m.registros), `<small>${m.prorrogacoes === 0 ? "tempo normal: 48 min × 5 jogadores" : m.prorrogacoes ? `240 + ${m.prorrogacoes} × 25 (5 min × 5 jogadores)` : "fora do domínio 240 + 25k"}</small>`] })));
  preencherTabela("q-prorrogacao", [["Time"], ["Data"], ["Confronto"], ["MIN", true], ["Prorrogações", true], ["PTS", true]],
    dados.dominio.jogos_prorrogacao.map((j) => ({ celulas: [escaparHtml(j.time), j.data, escaparHtml(j.confronto), inteiro(j.minutos), j.prorrogacoes, inteiro(j.pontos)] })));
  aplicarVerificacao("q-prorrogacao", dados.verificacoes?.prorrogacao);

  // Outliers por variável (7 métodos) e concordância
  const par = dados.parametros;
  const pv = dados.outliers_por_variavel;
  document.getElementById("q-parametros").textContent =
    `Z-score |z| > ${formatar(par.limiar_zscore, 0)} · IQR 1,5×IQR (Tukey) · Grubbs bilateral iterativo, α = ${formatar(par.alfa_grubbs)} · ECOD, K-NN, DBSCAN e LOF com limiares calibrados para a taxa de referência de ${formatar(par.taxa_referencia * 100)}% (a da regra de Tukey numa normal). Parâmetros por tamanho de amostra: `
    + Object.values(pv.parametros_por_n).map((c) => `n = ${c.n}: k = ${c.knn_k}, corte K-NN ${formatar(c.knn_corte)} σ; DBSCAN ε = ${formatar(c.dbscan_eps)} σ, min_samples = ${c.dbscan_min_samples}; LOF > ${formatar(c.lof_corte)} (n_neighbors = ${c.lof_vizinhos})`).join(" · ");
  const marcaJogo = (j) => `<span class="outlier-item">${formatar(j.valor, 0)} <small>${j.data} vs ${escaparHtml(j.adversario || "?")}</small></span>`;
  preencherTabela("q-por-variavel",
    [["Variável (unidade)"], ["Time"], ...pv.metodos.map((m) => [ROTULOS_METODOS[m]])],
    pv.detalhes.map((d, i) => ({
      classe: i % times.length === 0 ? "inicio-grupo" : "",
      celulas: [
        i % times.length === 0 ? `<strong>${escaparHtml(d.variavel)}</strong><small class="unidade">${escaparHtml(d.unidade)}</small>` : "",
        escaparHtml(d.time),
        ...pv.metodos.map((m) => `<strong>${d.metodos[m].quantidade}</strong>${d.metodos[m].jogos.map(marcaJogo).join("")}`),
      ],
    })));
  const linhasConcordancia = pv.detalhes.flatMap((d) => d.concordancia.map((j) => ({
    classe: j.total >= 4 ? "linha-destacada" : "",
    celulas: [escaparHtml(d.variavel), escaparHtml(d.time), j.data, `${escaparHtml(j.adversario || "?")} <small>(${j.mando || "—"})</small>`, formatar(j.valor), formatar(j.z),
      ...pv.metodos.map((m) => (j.metodos[m] ? "<span class=\"marca-sim\">✓</span>" : "<span class=\"marca-nao\">·</span>")), `<strong>${j.total} de ${pv.metodos.length}</strong>`],
  })));
  preencherTabela("q-concordancia",
    [["Variável"], ["Time"], ["Data"], ["Adversário"], ["Valor", true], ["z", true], ...pv.metodos.map((m) => [ROTULOS_METODOS[m]]), ["Métodos"]],
    linhasConcordancia.length ? linhasConcordancia : [{ celulas: ["Nenhum jogo marcado."] }]);
  preencherTabela("q-matriz", [["Método"], ...pv.metodos.map((m) => [ROTULOS_METODOS[m], true])],
    pv.metodos.map((a) => ({ celulas: [`<strong>${ROTULOS_METODOS[a]}</strong>`, ...pv.metodos.map((b) => (a === b ? `<strong>${pv.matriz_concordancia[a][b]}</strong>` : pv.matriz_concordancia[a][b]))] })));

  // Resumo nas 18 colunas
  const metodos = ["zscore", "iqr", "grubbs", "ecod"];
  const linhasOutliers = [];
  dados.outliers_por_coluna.forEach((col) => {
    times.forEach((time, i) => {
      const r = col.times[time];
      linhasOutliers.push({
        classe: [i === 0 ? "inicio-grupo" : "", col.analisada ? "linha-destacada" : ""].join(" "),
        celulas: [
          i === 0 ? `<code>${escaparHtml(col.coluna)}</code><small class="unidade">${escaparHtml(col.nome)}${col.variavel ? " · analisada" : ""}</small>` : "",
          escaparHtml(time), r.n,
          `${contagemComValores(r.zscore)}<small class="unidade">máx. |z| = ${formatar(r.zscore.z_maximo)}</small>`,
          `${contagemComValores(r.iqr)}<small class="unidade">[${formatar(r.iqr.limite_inferior)}; ${formatar(r.iqr.limite_superior)}]</small>`,
          contagemComValores(r.grubbs),
          r.grubbs.shapiro_p === null ? "—" : `${formatar(r.grubbs.shapiro_p, 4)}${r.grubbs.shapiro_p < 0.05 ? " <span class=\"aviso\">não normal</span>" : ""}`,
          contagemComValores(r.ecod),
        ],
      });
    });
  });
  preencherTabela("q-outliers", [["Coluna"], ["Time"], ["n", true], ["Z-score"], ["IQR / Tukey"], ["Grubbs"], ["Shapiro-Wilk p", true], ["ECOD"]], linhasOutliers);

  const canvas = document.getElementById("grafico-outliers-coluna");
  if (canvas && typeof Chart !== "undefined") {
    const labels = dados.outliers_por_coluna.map((c) => c.coluna);
    const datasets = metodos.map((m) => ({
      label: ROTULOS_METODOS[m], backgroundColor: CORES_METODOS[m], borderRadius: 3,
      data: dados.outliers_por_coluna.map((c) => times.reduce((t, time) => t + c.times[time][m].quantidade, 0)),
    }));
    const opcoes = opcoesPadrao({ titulo: "Outliers por coluna e método (soma dos dois times)", eixoX: "Coluna de box-score", eixoY: "Valores marcados (nº de jogos)", beginAtZero: true });
    opcoes.scales.y.ticks.precision = 0;
    destruirGrafico("outliersColuna");
    graficos.outliersColuna = new Chart(canvas, { type: "bar", data: { labels, datasets }, options: opcoes });
  }

  // Grubbs passo a passo
  const linhasGrubbs = [];
  dados.outliers_por_coluna.filter((c) => c.analisada).forEach((col) => {
    times.forEach((time, i) => {
      col.times[time].grubbs.passos.forEach((p, k) => {
        linhasGrubbs.push({
          classe: classes(i === 0 && k === 0 ? "inicio-grupo" : "", p.significativo ? "linha-ocorrencia" : ""),
          celulas: [k === 0 ? `${escaparHtml(col.variavel)} <small class="unidade">${escaparHtml(col.coluna)}</small>` : "", k === 0 ? escaparHtml(time) : "", k + 1, p.n,
            formatar(p.media), formatar(p.desvio), formatar(p.valor), formatar(p.g, 4), formatar(p.g_critico, 4),
            etiquetaSimNao(p.significativo, "outlier — removido", "não significativo — para")],
        });
      });
    });
  });
  preencherTabela("q-grubbs", [["Variável"], ["Time"], ["Passo", true], ["n", true], ["Média", true], ["DP", true], ["Valor testado", true], ["G", true], ["G crítico", true], ["Decisão"]], linhasGrubbs);
  aplicarVerificacao("q-grubbs", dados.verificacoes?.grubbs);

  // Outliers multivariados
  const mv = dados.outliers_multivariados;
  document.getElementById("q-parametros-mv").textContent = "Variáveis em σ robusto ((x − mediana) ÷ (IQR/1,349)), por time. Cortes calibrados em normais de 7 dimensões: "
    + times.map((time) => { const c = mv.times[time].parametros; return `${time} (n = ${c.n}): K-NN k = ${c.knn_k}, corte ${formatar(c.knn_corte)}; DBSCAN ε = ${formatar(c.dbscan_eps)}, min_samples = ${c.dbscan_min_samples}; LOF > ${formatar(c.lof_corte)}; ECOD > ${formatar(c.ecod_corte)}`; }).join(" · ");
  const linhasMv = [];
  times.forEach((time) => {
    const info = mv.times[time];
    ["ecod", "knn", "dbscan", "lof"].forEach((m, k) => {
      const jogos = info.metodos[m].jogos;
      linhasMv.push({
        classe: classes(k === 0 ? "inicio-grupo" : "", info.metodos[m].quantidade ? "linha-ocorrencia" : ""),
        celulas: [k === 0 ? `${escaparHtml(time)}<small class="unidade">${info.n} jogos · ${info.em_todos} marcados pelos 4</small>` : "", ROTULOS_METODOS[m], `<strong>${info.metodos[m].quantidade}</strong>`,
          jogos.map((j) => `<span class="outlier-item">${j.data} ${escaparHtml(j.confronto)} <small>${mv.colunas.map((c) => `${c} ${formatar(j.valores[c], 0)}`).join(" · ")}</small></span>`).join("") || "<small>nenhum</small>"],
      });
    });
  });
  preencherTabela("q-multivariados", [["Time"], ["Método"], ["Jogos", true], ["Quais (data, confronto e valores)"]], linhasMv);
  aplicarVerificacao("q-multivariados", dados.verificacoes?.multivariados);

  // Teoria dos métodos
  document.getElementById("q-metodos").innerHTML = dados.metodos.map((m) =>
    `<div class="cartao-texto"><h4>${escaparHtml(m.nome)} <span class="etiqueta-classe">${escaparHtml(m.tipo)}</span></h4><div class="formula formula-secundaria">${escaparHtml(m.formula)}</div><dl><dt>Ideia</dt><dd>${escaparHtml(m.como)}</dd><dt>Premissas</dt><dd>${escaparHtml(m.premissas)}</dd><dt>Parâmetros</dt><dd>${escaparHtml(m.parametros)}</dd></dl></div>`).join("");

  document.getElementById("interpretacao-qualidade").innerHTML = renderizarSecoes(dados.secoes);
}

async function carregarDicionario() {
  if (!document.getElementById("tabela-dicionario")) {
    return;
  }
  const resposta = await fetch("/api/dicionario"); const dados = await resposta.json();
  window.camposDicionario = dados.campos;
  const resumo = document.getElementById("resumo-dicionario");
  if (resumo) {
    resumo.textContent = `${dados.linhas} registros analisados e ${dados.colunas} campos documentados. Abaixo, explore o tipo, o uso em modelos, o significado e o tratamento de cada campo.`;
  }
  const exemplos = {
    "numérica": "contagens e proporções do jogo",
    "categórica": "rótulos sem ordem nem aritmética",
    "texto": "texto livre",
    "data": "data convertida para datetime",
    "binária": "apenas 0 ou 1",
  };
  const cardsTipos = document.getElementById("cards-tipos");
  if (cardsTipos) {
    cardsTipos.innerHTML = Object.entries(dados.tipos).map(([tipo, quantidade]) => {
      const colunas = dados.campos.filter((c) => c.tipo === tipo).map((c) => c.coluna_original);
      return `<div class="card-categoria"><span>${escaparHtml(tipo)}</span><strong>${quantidade}</strong><small>${escaparHtml(exemplos[tipo] || "")}</small><small class="lista-colunas">${escaparHtml(colunas.length > 6 ? `${colunas.slice(0, 6).join(", ")}…` : colunas.join(", "))}</small></div>`;
    }).join("");
  }
  const resumoExclusoes = document.getElementById("resumo-exclusoes");
  if (resumoExclusoes) {
    resumoExclusoes.textContent = `${dados.exclusoes.length} colunas excluídas, WL como alvo e ${dados.features} colunas mantidas como variáveis explicativas`;
    preencherTabela("tabela-exclusoes", [["Coluna"], ["Tipo"], ["Por que é excluída"]],
      dados.exclusoes.map((e) => ({ celulas: [`<code>${escaparHtml(e.coluna)}</code>`, `<span class="etiqueta-tipo">${escaparHtml(e.tipo)}</span>`, escaparHtml(e.motivo)] })));
    const v = dados.vazamento;
    document.getElementById("texto-vazamento").innerHTML = [
      `<strong>Evidência do vazamento em W, L e W_PCT.</strong> Ordenando os jogos de cada time pela data, a variação de W de um jogo para o seguinte é igual ao resultado WL em <strong>${v.variacao_w_igual_wl} de ${v.jogos_com_anterior}</strong> jogos com jogo anterior, a variação de L é igual à derrota (1 − WL) em <strong>${v.variacao_l_igual_derrota} de ${v.jogos_com_anterior}</strong>, e W + L é exatamente o número do jogo em <strong>${v.w_mais_l_igual_numero_do_jogo} de ${v.jogos}</strong>. Ou seja, os acumulados são registrados depois do jogo e já contêm o resultado que se quer prever.`,
      `<strong>MATCHUP.</strong> A coluna bruta sai, mas o mando de quadra pode ser derivado dela: ${dados.mando.casa} jogos em casa ("vs.") e ${dados.mando.fora} fora ("@").`,
    ].map((p) => `<p>${p}</p>`).join("");
  }
  preencherFiltrosDicionario(dados.campos, Object.keys(dados.tipos));
  atualizarDicionario();
}

function escaparHtml(valor) {
  return String(valor).replace(/[&<>"']/g, (caractere) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  }[caractere]));
}

function preencherFiltrosDicionario(campos, ordemTipos) {
  const presentes = new Set(campos.map((item) => item.tipo));
  const tipos = (ordemTipos || [...presentes].sort()).filter((tipo) => presentes.has(tipo));
  const categorias = [...new Set(campos.map((item) => item.categoria))].sort();
  document.getElementById("filtro-tipo-dicionario").innerHTML += tipos.map((tipo) => `<option value="${escaparHtml(tipo)}">${escaparHtml(tipo)}</option>`).join("");
  document.getElementById("filtro-categoria-dicionario").innerHTML += categorias.map((categoria) => `<option value="${escaparHtml(categoria)}">${escaparHtml(categoria)}</option>`).join("");
}

function atualizarDicionario() {
  const campos = window.camposDicionario || [];
  const pesquisa = (document.getElementById("pesquisa-dicionario").value || "").toLowerCase().trim();
  const tipo = document.getElementById("filtro-tipo-dicionario").value;
  const categoria = document.getElementById("filtro-categoria-dicionario").value;
  const filtrados = campos.filter((item) => {
    const texto = [item.coluna_original, item.nome_apresentacao, item.descricao, item.explicacao, item.tratamento, item.subtipo, item.uso_ml].join(" ").toLowerCase();
    return texto.includes(pesquisa) && (!tipo || item.tipo === tipo) && (!categoria || item.categoria === categoria);
  });
  document.getElementById("contador-dicionario").textContent = `${filtrados.length} de ${campos.length} campos`;
  document.getElementById("estado-vazio-dicionario").style.display = filtrados.length ? "none" : "block";
  document.getElementById("cards-dicionario").innerHTML = criarCardsDicionario(filtrados);
  document.getElementById("tabela-dicionario").innerHTML = filtrados.map((item, indice) => `<tr class="linha-dicionario" data-indice="${indice}"><td><strong>${escaparHtml(item.coluna_original)}</strong></td><td>${escaparHtml(item.nome_apresentacao)}</td><td><span class="etiqueta-tipo">${escaparHtml(item.tipo)}</span><small class="unidade">${escaparHtml(item.subtipo)}</small></td><td><code>${escaparHtml(item.armazenamento)}</code></td><td><span class="etiqueta-classe ${item.uso_ml === "excluída" ? "classe-forte" : item.uso_ml === "alvo" ? "classe-moderada" : "classe-consistente"}">${escaparHtml(item.uso_ml)}</span></td><td><span class="etiqueta-categoria">${escaparHtml(item.categoria)}</span></td><td>${item.ausentes}</td><td><button class="botao-detalhes" type="button" aria-expanded="false">Ver explicação</button><div class="detalhe-campo"><strong>O que significa:</strong> ${escaparHtml(item.explicacao)}<br><strong>Tratamento:</strong> ${escaparHtml(item.tratamento)}<br><strong>Uso em ML:</strong> ${escaparHtml(item.justificativa_ml)}</div></td></tr>`).join("");
  document.querySelectorAll(".botao-detalhes").forEach((botao) => botao.addEventListener("click", () => {
    const linha = botao.closest(".linha-dicionario");
    const aberto = linha.classList.toggle("aberto");
    botao.setAttribute("aria-expanded", aberto);
    botao.textContent = aberto ? "Ocultar explicação" : "Ver explicação";
  }));
}

function criarCardsDicionario(campos) {
  const categorias = {};
  campos.forEach((item) => { categorias[item.categoria] = (categorias[item.categoria] || 0) + 1; });
  return Object.entries(categorias).map(([nome, quantidade]) => `<div class="card-categoria"><span>${escaparHtml(nome)}</span><strong>${quantidade}</strong><small>campos encontrados</small></div>`).join("");
}

["pesquisa-dicionario", "filtro-tipo-dicionario", "filtro-categoria-dicionario"].forEach((id) => {
  const elemento = document.getElementById(id);
  if (elemento) elemento.addEventListener(elemento.tagName === "INPUT" ? "input" : "change", atualizarDicionario);
});

const seletorTime = document.getElementById("seletor-time");
const seletorVariavel = document.getElementById("seletor-variavel");
if (seletorTime && seletorVariavel) {
  seletorTime.addEventListener("change", atualizarPainel);
  seletorVariavel.addEventListener("change", atualizarPainel);
}
atualizarPainel();
carregarQualidade();
carregarDicionario();
carregarTabelaDescritiva();

// ---------------------------------------------------------------------------
// Assimetria, CV e IQR
// ---------------------------------------------------------------------------

function pct(valor) {
  return valor === null || valor === undefined ? "—" : `${formatar(valor)}%`;
}

function linhaReferencia(rotulo, valor, labels, cor) {
  return {
    type: "line", label: rotulo, data: labels.map(() => valor),
    borderColor: cor, borderDash: [6, 4], borderWidth: 1.5, pointRadius: 0, fill: false,
  };
}

function barrasPorTime(dados, valorDe) {
  return dados.times.map((time, i) => ({
    type: "bar", label: time, backgroundColor: cores[i], borderRadius: 3,
    data: dados.quadro.map((q) => valorDe(q, time)),
  }));
}

const CONFIG_MEDIDAS = {
  assimetria: {
    quadro: (v) => formatar(v),
    cabecalhoQuadro: "Variável",
    detalhe: [
      ["Variável", (l) => escaparHtml(l.variavel)],
      ["Time", (l) => escaparHtml(l.time)],
      ["n", (l) => l.n, true],
      ["G1", (l) => formatar(l.g1), true],
      ["Direção", (l) => escaparHtml(l.direcao)],
      ["Intensidade", (l) => `<span class="etiqueta-classe classe-${l.intensidade.split(" ")[0]}">${escaparHtml(l.intensidade)}</span>`],
      ["Bowley", (l) => formatar(l.bowley), true],
      ["Média − mediana", (l) => formatar(l.media_menos_mediana), true],
      ["G1 sem outliers", (l) => formatar(l.g1_sem_outliers), true],
      ["Outliers", (l) => l.quantidade_outliers, true],
    ],
    grafico: (dados, labels) => ({
      datasets: [
        ...barrasPorTime(dados, (q, time) => q.valores[time]),
        linhaReferencia("Limite moderada (±0,5)", 0.5, labels, "#ffd166"),
        { ...linhaReferencia("", -0.5, labels, "#ffd166") },
        linhaReferencia("Limite forte (±1)", 1, labels, "#ff7d7d"),
        { ...linhaReferencia("", -1, labels, "#ff7d7d") },
      ],
      opcoes: opcoesPadrao({
        titulo: "Coeficiente de assimetria G1 por variável e time",
        eixoX: "Variável", eixoY: "G1 (adimensional)",
      }),
    }),
  },
  cv: {
    quadro: (v) => pct(v),
    cabecalhoQuadro: "Variável",
    detalhe: [
      ["Variável", (l) => escaparHtml(l.variavel)],
      ["Time", (l) => escaparHtml(l.time)],
      ["Média", (l) => formatar(l.media), true],
      ["DP (n − 1)", (l) => formatar(l.desvio_padrao), true],
      ["CV", (l) => pct(l.cv_percentual), true],
      ["Leitura", (l) => `<span class="etiqueta-classe classe-${l.classe.split(" ")[0]}">${escaparHtml(l.classe)}</span>`],
      ["Validade", (l, d) => (l.cautela ? `<span class="aviso">cautela: média &lt; ${formatar(d.media_minima, 0)}</span>` : "adequado")],
      ["Piso Poisson", (l) => pct(l.cv_poisson_ref), true],
      ["CV IQR/Mediana", (l) => pct(l.cv_robusto_iqr), true],
      ["G1", (l) => formatar(l.g1), true],
    ],
    grafico: (dados, labels) => ({
      datasets: [
        ...barrasPorTime(dados, (q, time) => q.valores[time]),
        {
          type: "line", label: "Piso Poisson 100/√média (média dos times)", showLine: false,
          pointStyle: "line", pointRadius: 14, pointBorderWidth: 3, borderColor: "#ffd166", backgroundColor: "#ffd166",
          data: labels.map((rotulo) => {
            const linhas = dados.linhas.filter((l) => l.variavel === rotulo);
            return linhas.reduce((soma, l) => soma + l.cv_poisson_ref, 0) / linhas.length;
          }),
        },
        linhaReferencia(`Até ${dados.faixas[0]}%: consistente`, dados.faixas[0], labels, "#6fd3a5"),
        linhaReferencia(`Acima de ${dados.faixas[1]}%: irregular`, dados.faixas[1], labels, "#ff7d7d"),
      ],
      opcoes: opcoesPadrao({
        titulo: "Coeficiente de variação por variável e time",
        eixoX: "Variável", eixoY: "CV (%)", beginAtZero: true,
      }),
    }),
  },
  iqr: {
    quadro: (v) => formatar(v),
    cabecalhoQuadro: "Variável (unidade)",
    detalhe: [
      ["Variável", (l) => `${escaparHtml(l.variavel)}<small class="unidade">${escaparHtml(l.unidade)}</small>`],
      ["Time", (l) => escaparHtml(l.time)],
      ["Q1", (l) => formatar(l.q1), true],
      ["Q3", (l) => formatar(l.q3), true],
      ["IQR", (l) => `<strong>${formatar(l.iqr)}</strong>`, true],
      ["Amplitude", (l) => formatar(l.amplitude), true],
      ["Amp. ÷ IQR", (l) => formatar(l.razao_amplitude_iqr), true],
      ["DP", (l) => formatar(l.desvio_padrao), true],
      ["σ robusto", (l) => formatar(l.sigma_robusto), true],
      ["DP sem outliers", (l) => formatar(l.desvio_sem_outliers), true],
      ["IQR sem outliers", (l) => formatar(l.iqr_sem_outliers), true],
      ["Limites (1,5×IQR)", (l) => `${formatar(l.limite_inferior)} a ${formatar(l.limite_superior)}`, true],
      ["Outliers 1,5×", (l) => (l.quantidade_outliers ? `${l.quantidade_outliers} (${l.outliers.map((v) => formatar(v)).join("; ")})` : "0"), true],
      ["Outliers 3×", (l) => l.quantidade_outliers_3iqr, true],
    ],
    grafico: (dados, labels) => ({
      datasets: [
        ...barrasPorTime(dados, (q, time) => dados.linhas.find((l) => l.variavel === q.variavel && l.time === time).razao_amplitude_iqr),
        linhaReferencia("Referência normal (≈ 4)", 4, labels, "#ffd166"),
      ],
      opcoes: opcoesPadrao({
        titulo: "Amplitude dividida pelo IQR, por variável e time",
        eixoX: "Variável", eixoY: "Amplitude ÷ IQR (adimensional)", beginAtZero: true,
      }),
    }),
  },
};

async function carregarMedida() {
  const bloco = document.querySelector("[data-pagina-medida]");
  if (!bloco) {
    return;
  }
  const medida = bloco.dataset.paginaMedida;
  const config = CONFIG_MEDIDAS[medida];
  const resposta = await fetch(`/api/${medida}`);
  const dados = await resposta.json();

  document.getElementById("quadro-medida").innerHTML =
    `<thead><tr><th>${config.cabecalhoQuadro}</th>${dados.times.map((t) => `<th class="num">${escaparHtml(t)}</th>`).join("")}</tr></thead><tbody>`
    + dados.quadro.map((q) => `<tr><td><strong>${escaparHtml(q.variavel)}</strong><small class="unidade">${escaparHtml(q.unidade)}</small></td>${dados.times.map((t) => `<td class="num">${config.quadro(q.valores[t])}</td>`).join("")}</tr>`).join("")
    + "</tbody>";

  document.getElementById("detalhe-medida").innerHTML =
    `<thead><tr>${config.detalhe.map(([rotulo, , num]) => `<th${num ? " class=\"num\"" : ""}>${rotulo}</th>`).join("")}</tr></thead><tbody>`
    + dados.linhas.map((linha, indice) => `<tr class="${indice % dados.times.length === 0 ? "inicio-grupo" : ""}">${config.detalhe.map(([, valor, num]) => `<td${num ? " class=\"num\"" : ""}>${valor(linha, dados)}</td>`).join("")}</tr>`).join("")
    + "</tbody>";

  document.getElementById("interpretacao-medida").innerHTML = renderizarSecoes(dados.secoes);

  const canvas = document.getElementById("grafico-medida");
  if (canvas && typeof Chart !== "undefined") {
    const labels = dados.quadro.map((q) => q.variavel);
    const { datasets, opcoes } = config.grafico(dados, labels);
    // Linhas de referência do lado negativo (rótulo vazio) ficam fora da legenda.
    opcoes.plugins.legend.labels.filter = (item) => item.text !== "";
    destruirGrafico("medida");
    graficos.medida = new Chart(canvas, { type: "bar", data: { labels, datasets }, options: opcoes });
  }
}

carregarMedida();

// ---------------------------------------------------------------------------
// Comparativo: gráfico em z-score
// ---------------------------------------------------------------------------

async function carregarPerfilZ() {
  const canvas = document.getElementById("grafico-zscore");
  if (!canvas) {
    return;
  }
  const resposta = await fetch("/api/perfil-z");
  const dados = await resposta.json();
  window.perfilZ = dados;
  const labels = dados.variaveis.map((v) => v.variavel);
  const datasets = dados.times.map((time, i) => ({
    type: "bar", label: time, backgroundColor: cores[i], borderRadius: 3,
    data: dados.variaveis.map((v) => v.times[time].z),
  }));
  datasets.push(linhaReferencia("Média dos 149 jogos (z = 0)", 0, labels, "#8998aa"));
  const opcoes = opcoesPadrao({
    titulo: "Médias dos times em z-score (referência: 149 jogos dos dois times)",
    eixoX: "Variável",
    eixoY: "z (desvios padrão em relação à média conjunta)",
    tooltip: { callbacks: { label: (ctx) => {
      const v = dados.variaveis[ctx.dataIndex];
      if (ctx.dataset.type === "line") return `Média conjunta: ${formatar(v.media_referencia)} ${v.unidade} (DP ${formatar(v.desvio_referencia)})`;
      const t = v.times[ctx.dataset.label];
      return `${ctx.dataset.label}: z = ${formatar(t.z)} (média ${formatar(t.media)} ${v.unidade})`;
    } } },
  });
  destruirGrafico("zscore");
  graficos.zscore = new Chart(canvas, { type: "bar", data: { labels, datasets }, options: opcoes });
  document.getElementById("texto-zscore").innerHTML = dados.paragrafos.map((p) => `<p>${escaparHtml(p)}</p>`).join("")
    + dados.metodologia.map((m) => `<p class="nota-metodo"><span>Método</span> ${escaparHtml(m)}</p>`).join("");
}

// ---------------------------------------------------------------------------
// Síntese
// ---------------------------------------------------------------------------

async function carregarSintese() {
  if (!document.querySelector("[data-pagina-sintese]")) {
    return;
  }
  const resposta = await fetch("/api/sintese");
  const dados = await resposta.json();
  preencherTabela("s-quadro",
    [["Variável (unidade)"], ["Time"], ["Média", true], ["Mediana", true], ["DP", true], ["CV (%)", true], ["G1", true], ["Forma"], ["IQR", true], ["Outliers", true], ["z", true]],
    dados.quadro.map((l, i) => ({
      classe: i % dados.times.length === 0 ? "inicio-grupo" : "",
      celulas: [
        i % dados.times.length === 0 ? `<strong>${escaparHtml(l.variavel)}</strong><small class="unidade">${escaparHtml(l.unidade)}</small>` : "",
        escaparHtml(l.time), formatar(l.media), formatar(l.mediana), formatar(l.desvio_padrao),
        `${formatar(l.cv_percentual)} <span class="etiqueta-classe classe-${l.classe_cv.split(" ")[0]}">${escaparHtml(l.classe_cv)}</span>`,
        formatar(l.assimetria), `<span class="etiqueta-classe classe-${l.intensidade_assimetria.split(" ")[0]}">${escaparHtml(l.intensidade_assimetria)}</span>`,
        formatar(l.iqr), l.quantidade_outliers, formatar(l.z),
      ],
    })));
  document.getElementById("interpretacao-sintese").innerHTML = renderizarSecoes(dados.secoes);
}

carregarPerfilZ();
carregarSintese();

// ===========================================================================
// PROJETO 2: NAVEGAÇÃO SEGREGADA E MÓDULOS DE CLUSTERING (PARTES 1, 2 E 3)
// ===========================================================================

function configurarFiltroMenuProjetos() {
  const botoes = document.querySelectorAll(".btn-filtro-proj");
  const menuP1 = document.getElementById("menu-projeto-1");
  const menuP2 = document.getElementById("menu-projeto-2");
  const menuP3 = document.getElementById("menu-projeto-3");
  if (!botoes.length || !menuP1 || !menuP2) return;

  function aplicarFiltro(alvo, salvar = true) {
    botoes.forEach((btn) => {
      btn.classList.toggle("ativo", btn.getAttribute("data-alvo") === alvo);
    });

    const mostrar = (el, visivel) => {
      if (!el) return;
      el.classList.toggle("ocultar-bloco-menu", !visivel);
    };

    if (alvo === "p1") {
      mostrar(menuP1, true);
      mostrar(menuP2, false);
      mostrar(menuP3, false);
    } else if (alvo === "p2") {
      mostrar(menuP1, false);
      mostrar(menuP2, true);
      mostrar(menuP3, false);
    } else if (alvo === "p3") {
      mostrar(menuP1, false);
      mostrar(menuP2, false);
      mostrar(menuP3, true);
    } else {
      mostrar(menuP1, true);
      mostrar(menuP2, true);
      mostrar(menuP3, true);
    }

    if (salvar) {
      try { localStorage.setItem("quadra_filtro_projeto", alvo); } catch (e) {}
    }
  }

  botoes.forEach((btn) => {
    btn.addEventListener("click", () => {
      aplicarFiltro(btn.getAttribute("data-alvo"));
    });
  });

  let salvo = null;
  try { salvo = localStorage.getItem("quadra_filtro_projeto"); } catch (e) {}

  if (window.location.pathname.startsWith("/projeto3")) {
    aplicarFiltro(salvo === "todos" ? "todos" : "p3", false);
  } else if (window.location.pathname.startsWith("/projeto2")) {
    aplicarFiltro(salvo === "todos" ? "todos" : "p2", false);
  } else if (salvo) {
    aplicarFiltro(salvo, false);
  }
}

// ---------------------------------------------------------------------------
// Helpers reutilizáveis de renderização do Projeto 2 (Partes 1, 2 e 3)
// ---------------------------------------------------------------------------

function renderizarCardsClustersP2(containerId, clusters, modo = "partidas") {
  const el = document.getElementById(containerId);
  if (!el || !clusters) return;
  const unidadeQtd = modo === "times" ? "times" : "jogos";
  el.innerHTML = clusters.map((c) => {
    const chipsHtml = (c.times && c.times.length)
      ? `<div class="chips-times">${c.times.map((t) => `<span class="chip-time">${escaparHtml(t)}</span>`).join("")}</div>`
      : "";
    return `
      <article class="card-cluster-perfil" data-cor-borda="${c.cor}">
        <div class="card-cluster-topo">
          <h4><span data-cor-texto="${c.cor}">${escaparHtml(c.nome)}</span> — ${escaparHtml(c.rotulo)}</h4>
          <span class="card-cluster-badge">${c.contagem} ${unidadeQtd} (${formatar(c.proporcao, 1)}%)</span>
        </div>
        <p>${escaparHtml(c.descricao)}</p>
        ${chipsHtml}
      </article>
    `;
  }).join("");
}

function renderizarDestaquesP2(containerId, d) {
  const el = document.getElementById(containerId);
  if (!el || !d) return;
  const itens = [
    ["Maior Pontuação", d.maior_pontuacao.cluster, `${formatar(d.maior_pontuacao.valor)} ${d.maior_pontuacao.unidade || "pts/jogo"}`, d.maior_pontuacao.descricao],
    ["Maior Assistências", d.maior_assistencias.cluster, `${formatar(d.maior_assistencias.valor)} ${d.maior_assistencias.unidade || "ast/jogo"}`, d.maior_assistencias.descricao],
    ["Maior Rebotes", d.maior_rebotes.cluster, `${formatar(d.maior_rebotes.valor)} ${d.maior_rebotes.unidade || "reb/jogo"}`, d.maior_rebotes.descricao],
    ["Mais Cestas de 3P", d.maior_tres_pontos.cluster, `${formatar(d.maior_tres_pontos.valor)} ${d.maior_tres_pontos.unidade || "3P/jogo"}`, d.maior_tres_pontos.descricao],
    ["Mais Faltas", d.maior_faltas.cluster, `${formatar(d.maior_faltas.valor)} ${d.maior_faltas.unidade || "faltas/jogo"}`, d.maior_faltas.descricao],
    ["Características Equilibradas", d.equilibrado.cluster, `${formatar(d.equilibrado.valor)} ${d.equilibrado.unidade || "pts/jogo"}`, d.equilibrado.descricao],
  ];
  el.innerHTML = itens.map((c) => `
    <article class="destaque-tatico-item">
      <div class="rotulo-item">${escaparHtml(c[0])}</div>
      <div class="cluster-nome">${escaparHtml(c[1])}</div>
      <div class="cluster-val">${escaparHtml(c[2])}</div>
      <p class="cluster-desc">${escaparHtml(c[3])}</p>
    </article>
  `).join("");
}

function renderizarScatterP2(canvasId, chave, dados, modoEixos = "PCA") {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !dados || !dados.clusters) return;
  destruirGrafico(chave);

  const usarPca = !modoEixos || modoEixos === "PCA";
  let varX = null;
  let varY = null;
  if (!usarPca) {
    [varX, varY] = modoEixos.split(",");
  }

  const unidades = dados.unidades || {};
  const rotulos = dados.rotulos_variaveis || {};
  const datasets = [];

  dados.clusters.forEach((c) => {
    const pts = dados.pontos_scatter.filter((p) => p.cluster === c.id);
    datasets.push({
      label: `${c.nome}: ${c.destaque}`,
      data: pts.map((p) => ({
        x: usarPca ? p.x : p[varX],
        y: usarPca ? p.y : p[varY],
        pts: p.pts,
        ast: p.ast,
        reb: p.reb,
        time: p.time,
        data: p.data,
        vx: usarPca ? p.x : p[varX],
        vy: usarPca ? p.y : p[varY],
      })),
      backgroundColor: c.cor,
      pointRadius: c.eh_ruido ? 6 : (dados.modo === "times" ? 6 : 5),
      pointHoverRadius: 9,
      pointStyle: c.eh_ruido ? "triangle" : "circle",
    });
  });

  if (dados.centroides_scatter && dados.centroides_scatter.length > 0) {
    datasets.push({
      label: "Centroides / Médias dos Clusters",
      data: dados.centroides_scatter.map((ct) => ({
        x: usarPca ? ct.x : ct[varX],
        y: usarPca ? ct.y : ct[varY],
        centroideNome: ct.cluster_nome || `Cluster ${ct.cluster + 1}`,
      })),
      backgroundColor: "#ffffff",
      borderColor: "#ffd166",
      borderWidth: 2,
      pointStyle: "crossRot",
      pointRadius: 10,
      pointHoverRadius: 13,
    });
  }

  const titulo = usarPca
    ? `Scatter Plot (${dados.algoritmo}) — PCA 2D (${dados.pca_variancia_explicada[0]}% e ${dados.pca_variancia_explicada[1]}% da variância)`
    : `Scatter Plot (${dados.algoritmo}) — ${rotulos[varX] || varX} vs. ${rotulos[varY] || varY}`;
  const eixoX = usarPca
    ? `Componente Principal 1 (${dados.pca_variancia_explicada[0]}% var. — escore padronizado)`
    : `${varX} — ${rotulos[varX] || varX} (${unidades[varX] || "unid./jogo"})`;
  const eixoY = usarPca
    ? `Componente Principal 2 (${dados.pca_variancia_explicada[1]}% var. — escore padronizado)`
    : `${varY} — ${rotulos[varY] || varY} (${unidades[varY] || "unid./jogo"})`;

  graficos[chave] = new Chart(el, {
    type: "scatter",
    data: { datasets },
    options: opcoesPadrao({
      titulo,
      eixoX,
      eixoY,
      xLinear: true,
      tooltip: {
        callbacks: {
          label: (ctx) => {
            const p = ctx.raw;
            if (p.centroideNome) {
              return `Centroide (${p.centroideNome}): X=${formatar(p.x)}, Y=${formatar(p.y)}`;
            }
            const dataStr = p.data ? ` (${p.data})` : "";
            return `${p.time}${dataStr}: ${formatar(p.pts)} PTS, ${formatar(p.ast)} AST, ${formatar(p.reb)} REB`;
          },
        },
      },
    }),
  });
}

function renderizarRadarP2(canvasId, chave, dados) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !dados || !dados.radar) return;
  destruirGrafico(chave);
  graficos[chave] = new Chart(el, {
    type: "radar",
    data: dados.radar,
    options: {
      maintainAspectRatio: false,
      elements: { line: { borderWidth: 2 } },
      scales: {
        r: {
          angleLines: { color: "#263546" },
          grid: { color: "#263546" },
          pointLabels: { color: "#cbd6e1", font: { size: 11, weight: "600" } },
          ticks: { color: "#8998aa", backdropColor: "transparent", stepSize: 1 },
        },
      },
      plugins: {
        title: {
          display: true,
          text: `Perfil Estatístico Normalizado (${dados.algoritmo} · unidade: z-score / desvios-padrão)`,
          color: "#e6edf5",
          font: { size: 13, weight: "600" },
        },
        legend: { display: true, labels: { color: "#cbd6e1", usePointStyle: true } },
      },
    },
  });
}

function renderizarBoxplotP2(canvasId, tbodyId, chave, dados, varAtiva) {
  const el = document.getElementById(canvasId);
  const boxData = dados && dados.boxplots ? dados.boxplots[varAtiva] : null;
  if (!boxData) return;

  const unidade = (dados.unidades && dados.unidades[varAtiva]) || "unid./jogo";
  const rotulo = (dados.rotulos_variaveis && dados.rotulos_variaveis[varAtiva]) || varAtiva;

  if (el && typeof Chart !== "undefined") {
    destruirGrafico(chave);
    graficos[chave] = new Chart(el, {
      type: "boxplot",
      data: {
        labels: boxData.map((b) => b.cluster_nome),
        datasets: [{
          label: `${varAtiva} (${unidade})`,
          data: boxData.map((b) => ({
            min: b.min,
            q1: b.q1,
            median: b.mediana,
            q3: b.q3,
            max: b.max,
            outliers: b.outliers,
          })),
          backgroundColor: boxData.map((b) => b.cor + "40"),
          borderColor: boxData.map((b) => b.cor),
          borderWidth: 1.5,
          itemRadius: 3,
        }],
      },
      options: opcoesPadrao({
        titulo: `BoxPlot de ${rotulo} por Cluster (${dados.algoritmo})`,
        eixoX: dados.modo === "times" ? "Grupo de Equipes" : "Cluster",
        eixoY: `${varAtiva} (${unidade})`,
      }),
    });
  }

  const tbody = document.getElementById(tbodyId);
  if (tbody) {
    tbody.innerHTML = boxData.map((b) => `
      <tr>
        <td><strong data-cor-texto="${b.cor}">${escaparHtml(b.cluster_nome)}</strong></td>
        <td class="num">${b.n}</td>
        <td class="num">${formatar(b.media)}</td>
        <td class="num">${formatar(b.mediana)}</td>
        <td class="num">${formatar(b.desvio_padrao)}</td>
        <td class="num">${formatar(b.q1)}</td>
        <td class="num">${formatar(b.q3)}</td>
        <td class="num">${formatar(b.iqr)}</td>
        <td class="num">${b.qtd_outliers}</td>
      </tr>
    `).join("");
  }
}

function renderizarHistogramaP2(canvasId, chave, dados, varAtiva) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !dados || !dados.histogramas[varAtiva]) return;
  destruirGrafico(chave);
  const hData = dados.histogramas[varAtiva];
  const rotulo = (dados.rotulos_variaveis && dados.rotulos_variaveis[varAtiva]) || varAtiva;
  const eixoY = dados.modo === "times" ? "Número de Equipes (franquias)" : "Número de Partidas (jogos)";

  graficos[chave] = new Chart(el, {
    type: "bar",
    data: { labels: hData.bins, datasets: hData.datasets },
    options: opcoesPadrao({
      titulo: `Histograma de ${rotulo} por Cluster (${dados.algoritmo})`,
      eixoX: `Faixas de ${varAtiva} (${hData.unidade})`,
      eixoY,
      beginAtZero: true,
    }),
  });
}

function renderizarLinhaTemporalP2(canvasId, chave, dados) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !dados || !dados.evolucao_temporal) return;
  destruirGrafico(chave);
  const ev = dados.evolucao_temporal;

  if (ev.tipo === "mensal_grupos") {
    graficos[chave] = new Chart(el, {
      type: "line",
      data: {
        labels: ev.rotulos,
        datasets: ev.series.map((s) => ({
          label: s.label,
          data: s.data,
          borderColor: s.cor,
          backgroundColor: s.cor + "26",
          tension: 0.25,
          spanGaps: true,
          pointRadius: 4,
        })),
      },
      options: opcoesPadrao({
        titulo: `Evolução Mensal dos Grupos na Temporada (${dados.algoritmo})`,
        eixoX: "Mês da Temporada Regular (AAAA-MM)",
        eixoY: `Pontuação Média (${ev.unidade || "pontos/jogo"})`,
      }),
    });
    return;
  }

  const maxIdx = Math.max(1, ...ev.clusters_atribuidos);
  const minIdx = ev.tem_ruido ? 0 : 1;

  graficos[chave] = new Chart(el, {
    type: "line",
    data: {
      labels: ev.rotulos,
      datasets: [
        {
          label: ev.tem_ruido ? "Cluster Atribuído (0 = Ruído, 1..K = Cluster)" : "Cluster Atribuído (1 a K)",
          data: ev.clusters_atribuidos,
          borderColor: "#55b6ff",
          backgroundColor: "#55b6ff20",
          stepped: true,
          yAxisID: "yCluster",
        },
        {
          label: "Pontos (pontos/jogo)",
          data: ev.pts,
          borderColor: "#ffad66",
          backgroundColor: "transparent",
          borderDash: [4, 4],
          yAxisID: "yPts",
        },
      ],
    },
    options: {
      maintainAspectRatio: false,
      scales: {
        x: {
          ticks: { color: "#8998aa", maxTicksLimit: 12 },
          grid: { display: false },
          title: { display: true, text: "Data da Partida (Temporada Regular)", color: "#8998aa" },
        },
        yCluster: {
          type: "linear",
          position: "left",
          min: minIdx,
          max: maxIdx,
          ticks: { color: "#55b6ff", stepSize: 1 },
          title: { display: true, text: ev.tem_ruido ? "Índice do Cluster (0 = Ruído)" : "Cluster (1 a K)", color: "#55b6ff" },
        },
        yPts: {
          type: "linear",
          position: "right",
          ticks: { color: "#ffad66" },
          grid: { color: "#263546" },
          title: { display: true, text: "PTS (pontos/jogo)", color: "#ffad66" },
        },
      },
      plugins: {
        title: {
          display: true,
          text: `Evolução Temporal dos Clusters na Temporada (${dados.algoritmo})`,
          color: "#e6edf5",
          font: { size: 13, weight: "600" },
        },
        legend: { display: true, labels: { color: "#cbd6e1" } },
      },
    },
  });
}

function renderizarBarrasQuantidadeP2(canvasId, chave, dados) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !dados || !dados.barras_quantidade) return;
  destruirGrafico(chave);
  const bData = dados.barras_quantidade;
  const ehTimes = dados.modo === "times";

  graficos[chave] = new Chart(el, {
    type: "bar",
    data: {
      labels: bData.labels,
      datasets: [{
        label: ehTimes ? "Quantidade de Equipes (franquias)" : "Quantidade de Jogos (partidas)",
        data: bData.contagens,
        backgroundColor: bData.cores,
        borderRadius: 6,
      }],
    },
    options: opcoesPadrao({
      titulo: ehTimes ? `Quantidade de Equipes por Grupo (${dados.algoritmo})` : `Quantidade de Jogos por Cluster (${dados.algoritmo})`,
      eixoX: ehTimes ? "Grupo de Equipes" : "Cluster",
      eixoY: ehTimes ? "Equipes (n)" : "Jogos Observados (n)",
      beginAtZero: true,
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.parsed.y} ${ehTimes ? "equipes" : "partidas"} (${formatar(bData.proporcoes[ctx.dataIndex], 1)}% do total)`,
        },
      },
    }),
  });
}

function renderizarComparacaoKP2(canvasId, tbodyId, textoId, chave, compK) {
  if (!compK || !compK.grafico_comparacao) return;
  const el = document.getElementById(canvasId);
  const gK = compK.grafico_comparacao;

  if (el && typeof Chart !== "undefined") {
    destruirGrafico(chave);
    graficos[chave] = new Chart(el, {
      type: "bar",
      data: {
        labels: gK.labels,
        datasets: [
          {
            type: "bar",
            label: "Silhouette Score (adimensional)",
            data: gK.silhuetas,
            backgroundColor: "#55b6ff",
            yAxisID: "ySil",
            borderRadius: 4,
          },
          {
            type: "line",
            label: "Inércia WCSS (escala padronizada)",
            data: gK.inercias,
            borderColor: "#ffad66",
            backgroundColor: "#ffad66",
            yAxisID: "yIne",
            tension: 0.2,
          },
        ],
      },
      options: {
        maintainAspectRatio: false,
        scales: {
          x: {
            ticks: { color: "#8998aa" },
            grid: { display: false },
            title: {
              display: true,
              text: compK.algoritmo === "DBSCAN" ? "Regime de Densidade (ε, MinPts)" : "Configuração de Clusters (K)",
              color: "#8998aa",
            },
          },
          ySil: {
            type: "linear",
            position: "left",
            ticks: { color: "#55b6ff" },
            title: { display: true, text: "Silhouette Score (−1 a +1)", color: "#55b6ff" },
          },
          yIne: {
            type: "linear",
            position: "right",
            ticks: { color: "#ffad66" },
            grid: { color: "#263546" },
            title: { display: true, text: "Inércia WCSS (unidades z²)", color: "#ffad66" },
          },
        },
        plugins: {
          title: {
            display: true,
            text: `Comparação de Configurações (${compK.algoritmo}) — Silhouette e WCSS`,
            color: "#e6edf5",
            font: { size: 13, weight: "600" },
          },
          legend: { display: true, labels: { color: "#cbd6e1" } },
        },
      },
    });
  }

  const tbody = document.getElementById(tbodyId);
  if (tbody && compK.comparativo) {
    tbody.innerHTML = compK.comparativo.map((r) => `
      <tr class="${r.k === compK.k_recomendado ? "linha-destacada" : ""}">
        <td><strong>${escaparHtml(r.rotulo_config || `K = ${r.k}`)}</strong>${r.k === compK.k_recomendado ? ' <span class="status-badge ok">Recomendado</span>' : ""}</td>
        <td class="num"><strong>${formatar(r.silhueta, 4)}</strong></td>
        <td class="num">${formatar(r.inercia, 2)}</td>
        <td class="num">${formatar(r.davies_bouldin, 4)}</td>
        <td class="num">${formatar(r.calinski_harabasz, 2)}</td>
        <td>${escaparHtml(r.interpretacao)}</td>
      </tr>
    `).join("");
  }

  const elJust = document.getElementById(textoId);
  if (elJust && compK.justificativa_escolha) {
    const labelRec = compK.algoritmo === "DBSCAN"
      ? (compK.comparativo.find((r) => r.k === compK.k_recomendado)?.rotulo_config || "Regime Ótimo")
      : `K = ${compK.k_recomendado}`;
    elJust.innerHTML = `
      <p><strong>Configuração Recomendada: ${escaparHtml(labelRec)}</strong></p>
      <p>${escaparHtml(compK.justificativa_escolha)}</p>
    `;
  }
}

function renderizarTabelaMediasP2(tbodyId, clusters) {
  const tbody = document.getElementById(tbodyId);
  if (!tbody || !clusters) return;
  tbody.innerHTML = clusters.map((c) => `
    <tr>
      <td><strong data-cor-texto="${c.cor}">${escaparHtml(c.nome)}</strong></td>
      <td>${escaparHtml(c.destaque)}</td>
      <td class="num">${c.contagem} (${formatar(c.proporcao, 1)}%)</td>
      <td class="num">${formatar(c.medias.PTS)}</td>
      <td class="num">${formatar(c.medias.REB)}</td>
      <td class="num">${formatar(c.medias.AST)}</td>
      <td class="num">${formatar(c.medias.STL)}</td>
      <td class="num">${formatar(c.medias.BLK)}</td>
      <td class="num">${formatar(c.medias.PF)}</td>
      <td class="num">${formatar(c.medias.FG3M)}</td>
    </tr>
  `).join("");
}

function renderizarHiperparametrosP2(containerId, listaParams) {
  const el = document.getElementById(containerId);
  if (!el || !listaParams) return;
  el.innerHTML = listaParams.map((p) => `
    <article class="cartao-texto">
      <h4>${escaparHtml(p.nome)}</h4>
      <p class="cartao-sub">Configuração adotada: <strong>${escaparHtml(p.valor)}</strong></p>
      <p class="cartao-paragrafo">${escaparHtml(p.justificativa)}</p>
    </article>
  `).join("");
}

function renderizarBarrasBenchmarkingP2(canvasId, chave, comparativo, titulo) {
  const el = document.getElementById(canvasId);
  if (!el || typeof Chart === "undefined" || !comparativo) return;
  destruirGrafico(chave);
  graficos[chave] = new Chart(el, {
    type: "bar",
    data: {
      labels: comparativo.map((c) => c.algoritmo),
      datasets: [{
        label: "Silhouette Score (adimensional, maior é melhor)",
        data: comparativo.map((c) => c.silhouette),
        backgroundColor: ["#55b6ff", "#64d9a0", "#ffad66", "#b388ff", "#ffd166"],
        borderRadius: 5,
      }],
    },
    options: opcoesPadrao({
      titulo,
      eixoX: "Algoritmo de Clustering",
      eixoY: "Silhouette Score (−1 a +1)",
      beginAtZero: true,
    }),
  });
}

// ---------------------------------------------------------------------------
// Projeto 2 - Parte 1: K-Means Interativo
// ---------------------------------------------------------------------------

async function carregarProjeto2Parte1() {
  const seletorTime = document.getElementById("seletor-p1-time");
  const seletorK = document.getElementById("seletor-p1-k");
  const seletorVar = document.getElementById("seletor-p1-var");
  const seletorEixos = document.getElementById("seletor-p1-eixos");
  if (!seletorTime || !seletorK) return;

  async function atualizar() {
    const time = seletorTime.value;
    const k = seletorK.value;
    const varAtiva = seletorVar ? seletorVar.value : "PTS";
    const modoEixos = seletorEixos ? seletorEixos.value : "PCA";

    document.querySelectorAll(".rotulo-var-ativa").forEach((el) => { el.textContent = varAtiva; });

    const resP1 = await fetch(`/api/projeto2/parte1?time=${encodeURIComponent(time)}&k=${k}`).then((r) => r.json());

    const elSil = document.getElementById("val-silhueta");
    if (elSil) elSil.textContent = formatar(resP1.score_silhueta, 4);
    const elIne = document.getElementById("val-inercia");
    if (elIne) elIne.textContent = formatar(resP1.inercia, 2);
    const elDb = document.getElementById("val-db");
    if (elDb) elDb.textContent = formatar(resP1.davies_bouldin, 4);
    const elCh = document.getElementById("val-ch");
    if (elCh) elCh.textContent = formatar(resP1.calinski_harabasz, 2);

    const elInterp = document.getElementById("texto-interpretacao-p1");
    if (elInterp) elInterp.textContent = resP1.interpretacao_textual || "";

    renderizarCardsClustersP2("container-cards-clusters-p1", resP1.clusters, "partidas");
    renderizarDestaquesP2("container-destaques-enunciado", resP1.destaques_enunciado);
    renderizarScatterP2("grafico-p1-scatter", "p1_scatter", resP1, modoEixos);
    renderizarRadarP2("grafico-p1-radar", "p1_radar", resP1);
    renderizarBoxplotP2("grafico-p1-boxplot", "corpo-descritiva-boxplot-p1", "p1_boxplot", resP1, varAtiva);
    renderizarHistogramaP2("grafico-p1-histograma", "p1_hist", resP1, varAtiva);
    renderizarLinhaTemporalP2("grafico-p1-linha", "p1_linha", resP1);
    renderizarBarrasQuantidadeP2("grafico-p1-barras", "p1_barras", resP1);
    renderizarComparacaoKP2("grafico-p1-comparacao-k", "corpo-tabela-comp-k-p1", "texto-justificativa-k", "p1_comp_k", resP1.comparacao_k);
    renderizarTabelaMediasP2("corpo-tabela-medias-clusters", resP1.clusters);
    renderizarHiperparametrosP2("container-hiperparametros-p1", resP1.justificativa_parametros);
  }

  seletorTime.addEventListener("change", atualizar);
  seletorK.addEventListener("change", atualizar);
  if (seletorVar) seletorVar.addEventListener("change", atualizar);
  if (seletorEixos) seletorEixos.addEventListener("change", atualizar);
  atualizar();
}

// ---------------------------------------------------------------------------
// Projeto 2 - Parte 2: Múltiplos Algoritmos (Replicação Integral da Parte 1)
// ---------------------------------------------------------------------------

async function carregarProjeto2Parte2() {
  const seletorAlgo = document.getElementById("seletor-p2-algoritmo");
  const seletorTime = document.getElementById("seletor-p2-time");
  const seletorK = document.getElementById("seletor-p2-k");
  const seletorVar = document.getElementById("seletor-p2-var");
  const seletorEixos = document.getElementById("seletor-p2-eixos");
  if (!seletorAlgo || !seletorK) return;

  async function atualizar() {
    const algo = seletorAlgo.value;
    const time = seletorTime ? seletorTime.value : "Todos";
    const k = seletorK.value;
    const varAtiva = seletorVar ? seletorVar.value : "PTS";
    const modoEixos = seletorEixos ? seletorEixos.value : "PCA";

    document.querySelectorAll(".p2-rotulo-var-ativa").forEach((el) => { el.textContent = varAtiva; });
    const elTitAlgo = document.getElementById("titulo-algoritmo-ativo");
    if (elTitAlgo) elTitAlgo.textContent = algo;

    const url = `/api/projeto2/parte2?time=${encodeURIComponent(time)}&k=${k}&algoritmo=${encodeURIComponent(algo)}`;
    const res = await fetch(url).then((r) => r.json());
    const det = res.analise_detalhada;

    // Seção A: Benchmarking dos 5 algoritmos
    const corpoTabela = document.getElementById("corpo-tabela-algoritmos");
    if (corpoTabela && res.comparativo) {
      corpoTabela.innerHTML = res.comparativo.map((item) => `
        <tr class="${item.algoritmo === algo ? "linha-destacada" : ""}">
          <td><strong>${escaparHtml(item.algoritmo)}</strong></td>
          <td>${escaparHtml(item.paradigma)}</td>
          <td class="num">${item.clusters_identificados}</td>
          <td class="num">${item.ruido_outliers > 0 ? `<span class="destaque-laranja">${item.ruido_outliers}</span>` : "0"}</td>
          <td class="num"><strong>${formatar(item.silhouette, 4)}</strong></td>
          <td class="num">${formatar(item.davies_bouldin, 4)}</td>
          <td class="num">${formatar(item.calinski_harabasz, 2)}</td>
          <td class="num">${formatar(item.inercia, 2)}</td>
          <td>${escaparHtml(item.geometria)}</td>
          <td><code>${escaparHtml(item.complexidade)}</code></td>
        </tr>
      `).join("");
    }

    renderizarBarrasBenchmarkingP2(
      "grafico-p2-barras-silhueta",
      "p2_barras_sil",
      res.comparativo,
      `Silhouette Score Comparativo dos 5 Algoritmos (${time}, K=${k})`,
    );

    const elSintese = document.getElementById("texto-sintese-decisao-p2");
    if (elSintese) elSintese.innerHTML = `<p>${escaparHtml(res.sintese_decisao)}</p>`;

    // Seção B: Replicação completa da Parte 1 para o algoritmo selecionado
    if (det) {
      const setTxt = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
      setTxt("p2-val-silhueta", formatar(det.score_silhueta, 4));
      setTxt("p2-val-inercia", formatar(det.inercia, 2));
      setTxt("p2-val-db", formatar(det.davies_bouldin, 4));
      setTxt("p2-val-grupos", `${det.n_clusters_formados} / ${det.n_ruidos}`);
      setTxt("p2-texto-interpretacao", det.interpretacao_textual || "");
      setTxt("titulo-scatter-algoritmo", `Dispersão (Scatter Plot) — ${algo}`);

      renderizarCardsClustersP2("p2-cards-clusters", det.clusters, "partidas");
      renderizarDestaquesP2("p2-destaques-enunciado", det.destaques_enunciado);
      renderizarScatterP2("grafico-p2-scatter", "p2_scatter", det, modoEixos);
      renderizarRadarP2("grafico-p2-radar", "p2_radar", det);
      renderizarBoxplotP2("grafico-p2-boxplot", "p2-corpo-descritiva-boxplot", "p2_boxplot", det, varAtiva);
      renderizarHistogramaP2("grafico-p2-histograma", "p2_hist", det, varAtiva);
      renderizarLinhaTemporalP2("grafico-p2-linha", "p2_linha", det);
      renderizarBarrasQuantidadeP2("grafico-p2-barras", "p2_barras", det);
      renderizarComparacaoKP2("grafico-p2-comparacao-k", "p2-corpo-tabela-comp-k", "p2-texto-justificativa-k", "p2_comp_k", det.comparacao_k);
      renderizarTabelaMediasP2("p2-corpo-tabela-medias", det.clusters);
      renderizarHiperparametrosP2("p2-container-hiperparametros", det.justificativa_parametros);
    }
  }

  seletorAlgo.addEventListener("change", atualizar);
  seletorK.addEventListener("change", atualizar);
  if (seletorTime) seletorTime.addEventListener("change", atualizar);
  if (seletorVar) seletorVar.addEventListener("change", atualizar);
  if (seletorEixos) seletorEixos.addEventListener("change", atualizar);
  atualizar();
}

// ---------------------------------------------------------------------------
// Projeto 2 - Parte 3: Análise Global da Liga NBA (30 Times)
// ---------------------------------------------------------------------------

async function carregarProjeto2Parte3() {
  const seletorAlgo = document.getElementById("seletor-p3-algoritmo");
  const seletorK = document.getElementById("seletor-p3-k");
  const seletorVar = document.getElementById("seletor-p3-var");
  const seletorEixos = document.getElementById("seletor-p3-eixos");
  if (!seletorK) return;

  async function atualizar() {
    const algo = seletorAlgo ? seletorAlgo.value : "K-Means";
    const k = seletorK.value;
    const varAtiva = seletorVar ? seletorVar.value : "PTS";
    const modoEixos = seletorEixos ? seletorEixos.value : "PCA";

    document.querySelectorAll(".p3-rotulo-var-ativa").forEach((el) => { el.textContent = varAtiva; });

    const res = await fetch(`/api/projeto2/parte3?k=${k}&algoritmo=${encodeURIComponent(algo)}`).then((r) => r.json());
    const det = res.analise_detalhada;
    const bench = res.benchmarking;

    // Mudança de estratégia
    const elEstrat = document.getElementById("p3-texto-estrategia");
    if (elEstrat) elEstrat.textContent = res.mudanca_estrategia || "";

    // 6 Perguntas fundamentais do professor
    const containerRespostas = document.getElementById("container-respostas-p3");
    if (containerRespostas && res.perguntas_respostas) {
      containerRespostas.innerHTML = res.perguntas_respostas.map((p) => `
        <article class="cartao-texto">
          <h4>Pergunta ${p.id}: ${escaparHtml(p.pergunta)}</h4>
          <p class="cartao-paragrafo">${escaparHtml(p.resposta)}</p>
          ${p.detalhes && p.detalhes.length > 0 ? `
            <ul class="lista-compacta">
              ${p.detalhes.map((d) => `<li>${escaparHtml(d)}</li>`).join("")}
            </ul>
          ` : ""}
        </article>
      `).join("");
    }

    // Benchmarking dos 5 algoritmos nos 30 times
    const tbodyBench = document.getElementById("p3-corpo-benchmarking");
    if (tbodyBench && bench && bench.comparativo) {
      tbodyBench.innerHTML = bench.comparativo.map((item) => `
        <tr class="${item.algoritmo === algo ? "linha-destacada" : ""}">
          <td><strong>${escaparHtml(item.algoritmo)}</strong></td>
          <td>${escaparHtml(item.paradigma)}</td>
          <td class="num">${item.clusters_identificados}</td>
          <td class="num">${item.ruido_outliers > 0 ? `<span class="destaque-laranja">${item.ruido_outliers}</span>` : "0"}</td>
          <td class="num"><strong>${formatar(item.silhouette, 4)}</strong></td>
          <td class="num">${formatar(item.davies_bouldin, 4)}</td>
          <td class="num">${formatar(item.calinski_harabasz, 2)}</td>
          <td class="num">${formatar(item.inercia, 2)}</td>
        </tr>
      `).join("");
    }
    if (bench) {
      renderizarBarrasBenchmarkingP2(
        "grafico-p3-bench-sil",
        "p3_bench_sil",
        bench.comparativo,
        `Silhouette Score dos 5 Algoritmos na Liga NBA (30 Times, K=${k})`,
      );
      const elSint = document.getElementById("p3-sintese-benchmarking");
      if (elSint) elSint.innerHTML = `<p>${escaparHtml(bench.sintese_decisao)}</p>`;
    }

    // Cards dos grupos de equipes + 6 Destaques + Todos os 7 gráficos na liga
    if (det) {
      renderizarCardsClustersP2("p3-cards-clusters", det.clusters, "times");
      renderizarDestaquesP2("p3-destaques-enunciado", det.destaques_enunciado);
      renderizarScatterP2("grafico-p3-scatter-times", "p3_scatter", det, modoEixos);
      renderizarRadarP2("grafico-p3-radar", "p3_radar", det);
      renderizarBoxplotP2("grafico-p3-boxplot", "p3-corpo-descritiva-boxplot", "p3_boxplot", det, varAtiva);
      renderizarHistogramaP2("grafico-p3-histograma", "p3_hist", det, varAtiva);
      renderizarLinhaTemporalP2("grafico-p3-linha", "p3_linha", det);
      renderizarBarrasQuantidadeP2("grafico-p3-barras", "p3_barras", det);
      renderizarComparacaoKP2("grafico-p3-comparacao-k", "p3-corpo-tabela-comp-k", "p3-texto-justificativa-k", "p3_comp_k", det.comparacao_k);
    }

    // Gráfico dedicado PTS vs AST com coeficiente r dinâmico
    const elTitPtsAst = document.getElementById("titulo-p3-pts-ast");
    const rFormatado = formatar(res.correlacao_pts_ast, 2);
    if (elTitPtsAst) elTitPtsAst.textContent = `Pontos vs. Assistências (r = ${rFormatado})`;

    const elPtsAst = document.getElementById("grafico-p3-pts-ast");
    if (elPtsAst && typeof Chart !== "undefined" && det && det.clusters) {
      destruirGrafico("p3_pts_ast");
      const datasetsPtsAst = det.clusters.map((c) => {
        const sub = det.pontos_scatter.filter((p) => p.cluster === c.id);
        return {
          label: c.nome,
          data: sub.map((t) => ({ x: t.ast, y: t.pts, time: t.time })),
          backgroundColor: c.cor,
          pointRadius: 6,
          pointHoverRadius: 9,
          pointStyle: c.eh_ruido ? "triangle" : "circle",
        };
      });
      graficos.p3_pts_ast = new Chart(elPtsAst, {
        type: "scatter",
        data: { datasets: datasetsPtsAst },
        options: opcoesPadrao({
          titulo: `Relação Linear: Assistências vs. Pontos — 30 Times (r = ${rFormatado})`,
          eixoX: "Assistências Médias por Jogo (assistências/jogo)",
          eixoY: "Pontos Médios por Jogo (pontos/jogo)",
          xLinear: true,
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.raw.time}: ${formatar(ctx.raw.x)} AST, ${formatar(ctx.raw.y)} PTS`,
            },
          },
        }),
      });
    }

    // Tabela completa das 30 equipes
    const corpoTabela = document.getElementById("corpo-tabela-p3-times");
    if (corpoTabela && res.tabela_times) {
      corpoTabela.innerHTML = res.tabela_times.map((t) => `
        <tr>
          <td><strong>${escaparHtml(t.time)}</strong></td>
          <td><span class="etiqueta-categoria">${escaparHtml(t.cluster_nome)}</span></td>
          <td class="num">${formatar(t.pts)}</td>
          <td class="num">${formatar(t.reb)}</td>
          <td class="num">${formatar(t.ast)}</td>
          <td class="num">${formatar(t.stl)}</td>
          <td class="num">${formatar(t.blk)}</td>
          <td class="num">${formatar(t.pf)}</td>
          <td class="num">${formatar(t.fg3m)}</td>
        </tr>
      `).join("");
    }
  }

  seletorK.addEventListener("change", atualizar);
  if (seletorAlgo) seletorAlgo.addEventListener("change", atualizar);
  if (seletorVar) seletorVar.addEventListener("change", atualizar);
  if (seletorEixos) seletorEixos.addEventListener("change", atualizar);
  atualizar();
}

// Inicializações dos Projetos 2 e 3
configurarFiltroMenuProjetos();
carregarProjeto2Parte1();
carregarProjeto2Parte2();
carregarProjeto2Parte3();

// ===========================================================================
// PROJETO 3: SELEÇÃO DE VARIÁVEIS INDEPENDENTES (FEATURE SELECTION)
// ===========================================================================

function badgeFaixaTopP3(faixa) {
  if (faixa === "Top 3") return '<span class="status-badge badge-top3">Top 3</span>';
  if (faixa === "Top 5") return '<span class="status-badge badge-top5">Top 5</span>';
  if (faixa === "Top 10") return '<span class="status-badge badge-top10">Top 10</span>';
  return '<span class="status-badge badge-fora">Fora Top 10</span>';
}

function corFaixaTopP3(faixa) {
  if (faixa === "Top 3") return "#64d9a0";
  if (faixa === "Top 5") return "#55b6ff";
  if (faixa === "Top 10") return "#ffad66";
  return "#5c6f84";
}

function badgeStatusDiagnosticoP3(status) {
  const s = (status || "").toLowerCase();
  if (s === "controlado" || s === "tratado" || s === "mitigado") {
    return `<span class="status-badge ok">${escaparHtml(status)}</span>`;
  }
  return `<span class="status-badge alerta">${escaparHtml(status)}</span>`;
}

// ---------------------------------------------------------------------------
// Projeto 3 — Módulos Individuais (/projeto3/metodos)
// ---------------------------------------------------------------------------

async function carregarProjeto3Metodos() {
  const selTime = document.getElementById("seletor-p3m-time");
  const selAlvo = document.getElementById("seletor-p3m-alvo");
  const selMod = document.getElementById("seletor-p3m-modulo");
  const selTop = document.getElementById("seletor-p3m-top");
  const selModo = document.getElementById("seletor-p3m-modo");
  if (!selTime || !selAlvo || !selMod) return;

  let cacheChave = null;
  let cacheDados = null;

  function renderizarModuloAtivo() {
    if (!cacheDados) return;
    const modId = selMod.value;
    const limite = parseInt(selTop ? selTop.value : "10", 10) || 10;
    const mod = cacheDados.modulos[modId];
    if (!mod) return;

    document.querySelectorAll(".p3m-nome-curto").forEach((el) => { el.textContent = mod.nome; });
    const setTxt = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    setTxt("p3m-top3", mod.top_3.join(" · "));
    setTxt("p3m-top5", mod.top_5.join(" · "));
    setTxt("p3m-top10", mod.top_10.join(" · "));
    setTxt("p3m-detalhe-amostra", `${cacheDados.time_selecionado} · Alvo ${cacheDados.alvo} · n = ${cacheDados.n_observacoes} jogos · ${cacheDados.n_variaveis_independentes} preditoras`);
    setTxt("p3m-categoria-modulo", mod.categoria.toUpperCase());
    setTxt("p3m-titulo-modulo", `${mod.nome} — Alvo ${cacheDados.alvo} (${cacheDados.time_selecionado})`);
    setTxt("p3m-subtitulo-modulo", `Métrica: ${mod.metrica_nome} (${mod.metrica_unidade}) · Critério: ${mod.direcao_melhor}`);
    setTxt("p3m-interpretacao", mod.interpretacao);

    const notaEl = document.getElementById("p3m-nota-tratamento");
    if (notaEl) {
      const rem = cacheDados.removidas_neste_modo || [];
      notaEl.innerHTML = `<span>PRÉ-SELEÇÃO:</span> Modo <strong>${escaparHtml(cacheDados.modo_tratamento)}</strong> — ${
        rem.length > 0
          ? `variáveis removidas antes do cálculo: ${rem.map((r) => escaparHtml(r.variavel)).join(", ")}.`
          : "todas as estatísticas de jogo disponíveis mantidas (IDs e W/L/WL sempre excluídos)."
      }`;
    }

    const itensVisiveis = mod.ranking.slice(0, limite);

    // Gráfico horizontal padronizado do módulo
    const elCanvas = document.getElementById("grafico-p3m-modulo");
    if (elCanvas && typeof Chart !== "undefined") {
      destruirGrafico("p3m_modulo");
      const usarValorBruto = modId === "pearson" || modId === "spearman" || modId === "lasso" || modId === "permutation" || modId === "vif";
      const dadosBarra = itensVisiveis.map((r) => {
        if (modId === "vif") return Math.min(r.valor_metrica, 100);
        if (modId === "pvalue") return r.score;
        return usarValorBruto ? r.valor_metrica : r.score;
      });
      const coresBarra = itensVisiveis.map((r) => {
        if (modId === "vif") {
          if (r.valor_metrica >= 10) return "#ff6b6b";
          if (r.valor_metrica >= 5) return "#ffad66";
          return "#64d9a0";
        }
        return corFaixaTopP3(r.faixa_top);
      });

      graficos.p3m_modulo = new Chart(elCanvas, {
        type: "bar",
        data: {
          labels: itensVisiveis.map((r) => `${r.posicao}º ${r.variavel}`),
          datasets: [{
            label: `${mod.metrica_nome} (${mod.metrica_unidade})`,
            data: dadosBarra,
            backgroundColor: coresBarra,
            borderRadius: 5,
          }],
        },
        options: {
          indexAxis: "y",
          maintainAspectRatio: false,
          scales: {
            x: {
              ticks: { color: "#8998aa" },
              grid: { color: "#263546" },
              title: { display: true, text: `${mod.metrica_nome} (${mod.metrica_unidade})`, color: "#8998aa" },
            },
            y: {
              ticks: { color: "#cbd6e1" },
              grid: { display: false },
              title: { display: true, text: "Variáveis Independentes (Posição no Ranking)", color: "#8998aa" },
            },
          },
          plugins: {
            title: {
              display: true,
              text: `${mod.nome} — ${cacheDados.time_selecionado} (Alvo: ${cacheDados.alvo})`,
              color: "#e6edf5",
              font: { size: 13, weight: "600" },
            },
            legend: { display: true, labels: { color: "#cbd6e1" } },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const item = itensVisiveis[ctx.dataIndex];
                  return `${item.variavel} (${item.nome}): ${formatar(item.valor_metrica, 4)} · ${item.classificacao}`;
                },
              },
            },
          },
        },
      });
    }

    // Tabela padronizada do ranking individual
    const thead = document.getElementById("p3m-thead-ranking");
    const tbody = document.getElementById("p3m-tbody-ranking");
    if (thead && tbody) {
      let cabAux = "";
      if (modId === "pearson") cabAux = '<th class="num">R²</th><th class="num">p-value</th>';
      else if (modId === "spearman") cabAux = '<th class="num">p-value</th><th class="num">|ρ − r|</th>';
      else if (modId === "pvalue") cabAux = '<th class="num">Estatística t</th><th class="num">β Padronizado</th>';
      else if (modId === "vif") cabAux = '<th class="num">R² Auxiliar</th><th class="num">Tolerância (1/VIF)</th>';
      else if (modId === "mutual_information") cabAux = '<th class="num">Participação (%)</th><th class="num">Pearson (ref.)</th>';
      else if (modId === "random_forest") cabAux = '<th class="num">Importância (%)</th>';
      else if (modId === "lasso") cabAux = '<th class="num">|β|</th>';
      else if (modId === "permutation") cabAux = '<th class="num">± DP (15 rep.)</th>';

      const tituloColPrincipal = modId === "pvalue" ? "p-value (OLS)" : mod.metrica_nome;
      thead.innerHTML = `<tr>
        <th class="num">Pos.</th><th>Variável</th><th>Corte</th>
        <th class="num">${escaparHtml(tituloColPrincipal)}</th>${cabAux}<th>Classificação</th>
      </tr>`;

      tbody.innerHTML = itensVisiveis.map((r) => {
        let celAux = "";
        if (modId === "pearson") celAux = `<td class="num">${formatar(r.r_quadrado, 4)}</td><td class="num">${formatar(r.p_value, 4)}</td>`;
        else if (modId === "spearman") celAux = `<td class="num">${formatar(r.p_value, 4)}</td><td class="num">${formatar(r.diferenca_pearson, 4)}</td>`;
        else if (modId === "pvalue") celAux = `<td class="num">${formatar(r.t_stat, 4)}</td><td class="num">${formatar(r.beta_padronizado, 4)}</td>`;
        else if (modId === "vif") celAux = `<td class="num">${formatar(r.r2_auxiliar, 4)}</td><td class="num">${formatar(r.tolerancia, 4)}</td>`;
        else if (modId === "mutual_information") celAux = `<td class="num">${formatar(r.participacao_pct, 2)}%</td><td class="num">${formatar(r.pearson_ref, 4)}</td>`;
        else if (modId === "random_forest") celAux = `<td class="num">${formatar(r.importancia_pct, 2)}%</td>`;
        else if (modId === "lasso") celAux = `<td class="num">${formatar(r.score, 4)}</td>`;
        else if (modId === "permutation") celAux = `<td class="num">${formatar(r.desvio_padrao, 4)}</td>`;

        const casasPrincipal = modId === "vif" ? 2 : 4;
        return `<tr>
          <td class="num"><strong>${r.posicao}º</strong></td>
          <td><strong>${escaparHtml(r.variavel)}</strong> <small class="unidade">${escaparHtml(r.nome)} (${escaparHtml(r.unidade)})</small></td>
          <td>${badgeFaixaTopP3(r.faixa_top)}</td>
          <td class="num"><strong>${formatar(r.valor_metrica, casasPrincipal)}</strong></td>
          ${celAux}
          <td>${escaparHtml(r.classificacao)}</td>
        </tr>`;
      }).join("");
    }

    // Tabela de critérios internos da técnica (exigência pág. 5)
    const tbodyCrit = document.getElementById("p3m-tbody-criterios");
    if (tbodyCrit && mod.criterios) {
      tbodyCrit.innerHTML = mod.criterios.map((c) => `
        <tr>
          <td><strong>${escaparHtml(c.faixa)}</strong></td>
          <td><code>${escaparHtml(c.criterio)}</code></td>
          <td>${escaparHtml(c.significado)}</td>
        </tr>
      `).join("");
    }

    // Tabela consolidada dos 8 módulos (Top 3, Top 5, Top 10)
    const tbodyTodos = document.getElementById("p3m-tbody-todos-modulos");
    if (tbodyTodos) {
      tbodyTodos.innerHTML = cacheDados.ordem_modulos.map((id) => {
        const m = cacheDados.modulos[id];
        return `
          <tr class="${id === modId ? "linha-destacada" : ""}">
            <td><strong>${escaparHtml(m.nome)}</strong></td>
            <td><span class="status-badge badge-top3">${escaparHtml(m.top_3.join(", "))}</span></td>
            <td>${escaparHtml(m.top_5.join(", "))}</td>
            <td class="celula-top10">${escaparHtml(m.top_10.join(", "))}</td>
            <td><button type="button" class="link-acao btn-selecionar-mod-p3" data-mod="${escaparHtml(id)}">Auditar</button></td>
          </tr>
        `;
      }).join("");
      tbodyTodos.querySelectorAll(".btn-selecionar-mod-p3").forEach((btn) => {
        btn.addEventListener("click", () => {
          selMod.value = btn.getAttribute("data-mod");
          renderizarModuloAtivo();
          window.scrollTo({ top: 180, behavior: "smooth" });
        });
      });
    }
  }

  async function atualizar() {
    const time = selTime.value;
    const alvo = selAlvo.value;
    const modo = selModo ? selModo.value : "sem_leakage_estrito";
    const chave = `${time}|${alvo}|${modo}`;
    if (chave !== cacheChave) {
      cacheDados = await buscarJsonP3(
        `/api/projeto3/analise?time=${encodeURIComponent(time)}&alvo=${encodeURIComponent(alvo)}&modo=${encodeURIComponent(modo)}`
      );
      cacheChave = chave;
    }
    renderizarModuloAtivo();
  }

  selTime.addEventListener("change", atualizar);
  selAlvo.addEventListener("change", atualizar);
  selMod.addEventListener("change", renderizarModuloAtivo);
  if (selTop) selTop.addEventListener("change", renderizarModuloAtivo);
  if (selModo) selModo.addEventListener("change", atualizar);
  atualizar();
}

// ---------------------------------------------------------------------------
// Projeto 3 — Ranking Híbrido & Comparação entre Times (/projeto3/hibrido)
// ---------------------------------------------------------------------------

// Busca da API do Projeto 3 com aviso visível enquanto os 8 módulos são calculados
// (a primeira combinação de time/alvo pode levar alguns segundos no Render).
let requisicoesP3Pendentes = 0;
async function buscarJsonP3(url) {
  let aviso = document.getElementById("aviso-carregando-p3");
  if (!aviso) {
    aviso = document.createElement("div");
    aviso.id = "aviso-carregando-p3";
    aviso.className = "aviso-carregando";
    aviso.setAttribute("role", "status");
    aviso.textContent = "Calculando os métodos para o time e o alvo escolhidos…";
    document.body.appendChild(aviso);
  }
  requisicoesP3Pendentes += 1;
  aviso.classList.add("visivel");
  try {
    const resposta = await fetch(url);
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || dados.mensagem || `Erro ${resposta.status}`);
    return dados;
  } finally {
    requisicoesP3Pendentes -= 1;
    if (requisicoesP3Pendentes === 0) aviso.classList.remove("visivel");
  }
}

async function carregarProjeto3Hibrido() {
  const selTime = document.getElementById("seletor-p3h-time");
  const selTimeB = document.getElementById("seletor-p3h-time-b");
  const selAlvo = document.getElementById("seletor-p3h-alvo");
  const selTop = document.getElementById("seletor-p3h-top");
  const selModo = document.getElementById("seletor-p3h-modo");
  const containerCb = document.getElementById("container-checkboxes-hibrido");
  if (!selTime || !selAlvo || !containerCb) return;

  function obterMetodosMarcados() {
    const checks = Array.from(containerCb.querySelectorAll('input[name="metodo-hibrido"]:checked'));
    return checks.map((c) => c.value);
  }

  async function atualizar() {
    let metodos = obterMetodosMarcados();
    if (metodos.length === 0) {
      const primeiro = containerCb.querySelector('input[name="metodo-hibrido"]');
      if (primeiro) {
        primeiro.checked = true;
        metodos = [primeiro.value];
      }
    }

    const time = selTime.value;
    const timeB = selTimeB ? selTimeB.value : "";
    const alvo = selAlvo.value;
    const modo = selModo ? selModo.value : "sem_leakage_estrito";
    const limite = parseInt(selTop ? selTop.value : "10", 10) || 10;

    const url = `/api/projeto3/hibrido?time=${encodeURIComponent(time)}&alvo=${encodeURIComponent(alvo)}&modo=${encodeURIComponent(modo)}&metodos=${encodeURIComponent(metodos.join(","))}&time_comparacao=${encodeURIComponent(timeB)}`;
    const res = await buscarJsonP3(url);
    const hib = res.hibrido;
    const comp = res.comparativo_times;

    const setTxt = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    setTxt("p3h-top3", hib.top_3.join(" · "));
    setTxt("p3h-top5", hib.top_5.join(" · "));
    setTxt("p3h-top10", hib.top_10.join(" · "));
    setTxt("p3h-detalhe-metodos", `${hib.metodos_selecionados.length} método(s) combinados · ${time} · Alvo ${alvo}`);
    setTxt("p3h-interpretacao", hib.interpretacao);

    const visiveis = hib.ranking.slice(0, limite);

    // Tabela de posições por método (modelo da pág. 5)
    const thead = document.getElementById("p3h-thead-matriz");
    const tbody = document.getElementById("p3h-tbody-matriz");
    if (thead && tbody) {
      const colsMetodos = hib.metodos_selecionados.map((m) => `<th class="num">${escaparHtml(hib.nomes_metodos[m])}</th>`).join("");
      thead.innerHTML = `<tr>
        <th class="num">Rank Híbrido</th><th>Variável</th><th>Corte</th>
        ${colsMetodos}
        <th class="num">Média Ranks</th><th class="num">Score Borda (0–100)</th><th>Consenso</th>
      </tr>`;

      tbody.innerHTML = visiveis.map((r) => {
        const celsPos = hib.metodos_selecionados.map((m) => {
          const p = r.posicoes_por_metodo[m];
          const destaque = p <= 3 ? " destaque-verde" : "";
          return `<td class="num${destaque}">${p}º</td>`;
        }).join("");
        return `<tr>
          <td class="num"><strong>${r.posicao}º</strong></td>
          <td><strong>${escaparHtml(r.variavel)}</strong> <small class="unidade">${escaparHtml(r.nome)}</small></td>
          <td>${badgeFaixaTopP3(r.faixa_top)}</td>
          ${celsPos}
          <td class="num">${formatar(r.media_rank, 2)}</td>
          <td class="num"><strong>${formatar(r.score, 2)}</strong></td>
          <td>${escaparHtml(r.consenso)}</td>
        </tr>`;
      }).join("");
    }

    // Gráfico do Ranking Híbrido
    const elGraf = document.getElementById("grafico-p3h-hibrido");
    if (elGraf && typeof Chart !== "undefined") {
      destruirGrafico("p3h_hibrido");
      graficos.p3h_hibrido = new Chart(elGraf, {
        type: "bar",
        data: {
          labels: visiveis.map((r) => `${r.posicao}º ${r.variavel}`),
          datasets: [{
            label: "Score Híbrido Borda (0 a 100 pontos)",
            data: visiveis.map((r) => r.score),
            backgroundColor: visiveis.map((r) => corFaixaTopP3(r.faixa_top)),
            borderRadius: 5,
          }],
        },
        options: {
          indexAxis: "y",
          maintainAspectRatio: false,
          scales: {
            x: {
              min: 0,
              max: 100,
              ticks: { color: "#8998aa" },
              grid: { color: "#263546" },
              title: { display: true, text: "Score Híbrido Normalizado (pontos de 0 a 100)", color: "#8998aa" },
            },
            y: {
              ticks: { color: "#cbd6e1" },
              grid: { display: false },
              title: { display: true, text: "Variáveis Independentes (Posição Consenso)", color: "#8998aa" },
            },
          },
          plugins: {
            title: {
              display: true,
              text: `Ranking Híbrido — ${time} (Alvo: ${alvo}, ${hib.metodos_selecionados.length} métodos)`,
              color: "#e6edf5",
              font: { size: 13, weight: "600" },
            },
            legend: { display: true, labels: { color: "#cbd6e1" } },
          },
        },
      });
    }

    // Tabela de critérios do Ranking Híbrido
    const tbodyCrit = document.getElementById("p3h-tbody-criterios");
    if (tbodyCrit && hib.criterios) {
      tbodyCrit.innerHTML = hib.criterios.map((c) => `
        <tr><td><strong>${escaparHtml(c.faixa)}</strong></td><td><code>${escaparHtml(c.criterio)}</code></td><td>${escaparHtml(c.significado)}</td></tr>
      `).join("");
    }

    // Seção OBS-2: Comparação entre dois times para o mesmo Target
    if (comp) {
      setTxt("p3h-titulo-obs2", `${comp.time_a} vs. ${comp.time_b} — Mesmo Alvo (${comp.alvo})`);
      setTxt("p3h-badge-jaccard", `Similaridade Jaccard (Top 5): ${formatar(comp.jaccard_top5, 2)}`);
      setTxt("p3h-texto-obs2", comp.interpretacao);
      setTxt("p3h-col-time-a", `${comp.time_a} (Pos / Score)`);
      setTxt("p3h-col-time-b", `${comp.time_b} (Pos / Score)`);

      const tbodyObs = document.getElementById("p3h-tbody-obs2");
      if (tbodyObs) {
        tbodyObs.innerHTML = comp.tabela_comparativa.map((row) => `
          <tr>
            <td><strong>${escaparHtml(row.variavel)}</strong> <small class="unidade">${escaparHtml(row.nome)}</small></td>
            <td class="num">${row.pos_time_a ? `${row.pos_time_a}º (${formatar(row.score_time_a, 1)})` : "—"}</td>
            <td class="num">${row.pos_time_b ? `${row.pos_time_b}º (${formatar(row.score_time_b, 1)})` : "—"}</td>
            <td class="num">${row.diferenca_posicao === null ? "—" : (row.diferenca_posicao === 0 ? "0" : `${row.diferenca_posicao > 0 ? "+" : ""}${row.diferenca_posicao}`)}</td>
          </tr>
        `).join("");
      }

      const elCompGraf = document.getElementById("grafico-p3h-comparacao-times");
      if (elCompGraf && typeof Chart !== "undefined") {
        destruirGrafico("p3h_obs2");
        graficos.p3h_obs2 = new Chart(elCompGraf, {
          type: "bar",
          data: {
            labels: comp.tabela_comparativa.map((r) => r.variavel),
            datasets: [
              {
                label: `${comp.time_a} (Score Híbrido 0–100)`,
                data: comp.tabela_comparativa.map((r) => r.score_time_a || 0),
                backgroundColor: "#55b6ff",
                borderRadius: 4,
              },
              {
                label: `${comp.time_b} (Score Híbrido 0–100)`,
                data: comp.tabela_comparativa.map((r) => r.score_time_b || 0),
                backgroundColor: "#ffad66",
                borderRadius: 4,
              },
            ],
          },
          options: opcoesPadrao({
            titulo: `Score Híbrido por Variável: ${comp.time_a} vs. ${comp.time_b} (Alvo: ${comp.alvo})`,
            eixoX: "Variáveis Independentes Candidatas",
            eixoY: "Score Híbrido (0 a 100 pontos)",
            beginAtZero: true,
          }),
        });
      }
    }
  }

  selTime.addEventListener("change", atualizar);
  if (selTimeB) selTimeB.addEventListener("change", atualizar);
  selAlvo.addEventListener("change", atualizar);
  if (selTop) selTop.addEventListener("change", atualizar);
  if (selModo) selModo.addEventListener("change", atualizar);
  containerCb.addEventListener("change", atualizar);
  atualizar();
}

// ---------------------------------------------------------------------------
// Projeto 3 — Diagnóstico dos 12 Riscos (/projeto3/diagnostico)
// ---------------------------------------------------------------------------

async function carregarProjeto3Diagnostico() {
  const selTime = document.getElementById("seletor-p3d-time");
  const selAlvo = document.getElementById("seletor-p3d-alvo");
  const selModo = document.getElementById("seletor-p3d-modo");
  if (!selTime || !selAlvo) return;

  async function atualizar() {
    const time = selTime.value;
    const alvo = selAlvo.value;
    const modo = selModo ? selModo.value : "sem_leakage_estrito";

    const res = await buscarJsonP3(
      `/api/projeto3/analise?time=${encodeURIComponent(time)}&alvo=${encodeURIComponent(alvo)}&modo=${encodeURIComponent(modo)}`
    );
    const diag = res.diagnostico;
    const vifMod = res.modulos.vif;

    const tbodyProb = document.getElementById("p3d-tbody-problematicas");
    if (tbodyProb && diag.variaveis_problematicas) {
      tbodyProb.innerHTML = diag.variaveis_problematicas.map((v) => `
        <tr>
          <td><strong>${escaparHtml(v.variavel)}</strong></td>
          <td><span class="status-badge alerta">${escaparHtml(v.problema)}</span></td>
          <td>${escaparHtml(v.motivo)}</td>
          <td>${escaparHtml(v.tratamento)}</td>
        </tr>
      `).join("");
    }

    const tbody12 = document.getElementById("p3d-tbody-12");
    if (tbody12 && diag.verificacoes_12) {
      tbody12.innerHTML = diag.verificacoes_12.map((item) => `
        <tr>
          <td class="num"><strong>${escaparHtml(item.numero)}</strong></td>
          <td><strong>${escaparHtml(item.problema)}</strong></td>
          <td>${badgeStatusDiagnosticoP3(item.status)}</td>
          <td>${escaparHtml(item.diagnostico)}</td>
          <td>${escaparHtml(item.tratamento)}</td>
        </tr>
      `).join("");
    }

    const elVif = document.getElementById("grafico-p3d-vif");
    if (elVif && typeof Chart !== "undefined" && vifMod) {
      destruirGrafico("p3d_vif");
      const ordenado = [...vifMod.ranking].reverse(); // Maior VIF no topo para destacar riscos
      graficos.p3d_vif = new Chart(elVif, {
        type: "bar",
        data: {
          labels: ordenado.map((r) => `${r.variavel} (${r.nome})`),
          datasets: [{
            label: "VIF (Fator de Inflação de Variância — teto visual em 100)",
            data: ordenado.map((r) => Math.min(r.valor_metrica, 100)),
            backgroundColor: ordenado.map((r) => (r.valor_metrica >= 10 ? "#ff6b6b" : (r.valor_metrica >= 5 ? "#ffad66" : "#64d9a0"))),
            borderRadius: 5,
          }],
        },
        options: {
          indexAxis: "y",
          maintainAspectRatio: false,
          scales: {
            x: {
              beginAtZero: true,
              ticks: { color: "#8998aa" },
              grid: { color: "#263546" },
              title: { display: true, text: "VIF (adimensional: < 5 ideal · 5–10 alerta · ≥ 10 crítico)", color: "#8998aa" },
            },
            y: {
              ticks: { color: "#cbd6e1" },
              grid: { display: false },
              title: { display: true, text: "Variáveis Independentes Ativas", color: "#8998aa" },
            },
          },
          plugins: {
            title: {
              display: true,
              text: `Diagnóstico de Multicolinearidade (VIF) — ${time} · Alvo ${alvo} · Modo ${modo}`,
              color: "#e6edf5",
              font: { size: 13, weight: "600" },
            },
            legend: { display: true, labels: { color: "#cbd6e1" } },
            tooltip: {
              callbacks: {
                label: (ctx) => {
                  const r = ordenado[ctx.dataIndex];
                  return `VIF = ${formatar(r.valor_metrica, 2)} | R² aux = ${formatar(r.r2_auxiliar, 4)} | ${r.classificacao}`;
                },
              },
            },
          },
        },
      });
    }
  }

  selTime.addEventListener("change", atualizar);
  selAlvo.addEventListener("change", atualizar);
  if (selModo) selModo.addEventListener("change", atualizar);
  atualizar();
}

carregarProjeto3Metodos();
carregarProjeto3Hibrido();
carregarProjeto3Diagnostico();

// A CSP do app (style-src 'self') bloqueia atributos style="..." gerados em HTML.
// Cores dinâmicas (ex.: cor de cada cluster) vêm em data-cor-* e são aplicadas via
// CSSOM, que a CSP permite.
function aplicarCoresDinamicas(raiz) {
  if (!raiz || !raiz.querySelectorAll) return;
  const alvos = raiz.matches && raiz.matches("[data-cor-texto],[data-cor-borda]") ? [raiz] : [];
  alvos.push(...raiz.querySelectorAll("[data-cor-texto],[data-cor-borda]"));
  alvos.forEach((el) => {
    if (el.dataset.corTexto) el.style.color = el.dataset.corTexto;
    if (el.dataset.corBorda) el.style.borderLeftColor = el.dataset.corBorda;
  });
}
aplicarCoresDinamicas(document.body);
new MutationObserver((mudancas) => {
  mudancas.forEach((m) => m.addedNodes.forEach((no) => aplicarCoresDinamicas(no)));
}).observe(document.body, { childList: true, subtree: true });
