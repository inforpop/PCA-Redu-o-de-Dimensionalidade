/* Dashboard PCA — Computação Clássica e Quântica */
const CORES = ["#0f9d8a", "#6b3fd4", "#e07b39", "#0b3d91", "#d6336c", "#2f9e44", "#f5a700", "#1098ad", "#862e9c", "#5c7cfa"];
const LAYOUT = {
  margin: { l: 50, r: 16, t: 10, b: 44 },
  font: { family: "Inter, sans-serif", size: 12, color: "#1b2333" },
  paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  xaxis: { gridcolor: "#e9edf4", zerolinecolor: "#cfd6e4" },
  yaxis: { gridcolor: "#e9edf4", zerolinecolor: "#cfd6e4" },
  legend: { orientation: "h", y: -0.18 },
};
const CFG = { responsive: true, displaylogo: false };
const $ = (id) => document.getElementById(id);
const pct = (v, c = 1) => (v * 100).toFixed(c) + "%";
const lay = (extra) => Object.assign(JSON.parse(JSON.stringify(LAYOUT)), extra);

/* ---------- abas ---------- */
document.querySelectorAll(".aba").forEach((b) =>
  b.addEventListener("click", () => {
    document.querySelectorAll(".aba").forEach((x) => x.classList.remove("ativa"));
    document.querySelectorAll(".conteudo-aba").forEach((x) => x.classList.remove("ativa"));
    b.classList.add("ativa");
    $("aba-" + b.dataset.aba).classList.add("ativa");
    window.dispatchEvent(new Event("resize"));
    if (b.dataset.aba === "quantica" && !window._qRodou) rodarQuantico();
  })
);

$("limpar-arquivo").addEventListener("click", () => { $("arquivo").value = ""; $("coluna_rotulo").value = ""; rodarTudo(); });
$("conjunto").addEventListener("change", () => { $("arquivo").value = ""; rodarTudo(); });
$("arquivo").addEventListener("change", rodarTudo);
$("padronizar").addEventListener("change", rodarTudo);
$("rodar-classico").addEventListener("click", rodarClassico);
$("rodar-quantico").addEventListener("click", rodarQuantico);

function formulario(extra) {
  const fd = new FormData();
  fd.append("conjunto", $("conjunto").value);
  fd.append("padronizar", $("padronizar").checked ? "1" : "0");
  fd.append("coluna_rotulo", $("coluna_rotulo").value.trim());
  const f = $("arquivo").files[0];
  if (f) fd.append("arquivo", f);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, v));
  return fd;
}

async function chamar(url, fd, statusEl, botao) {
  statusEl.className = "status"; statusEl.textContent = "Calculando…"; botao.disabled = true;
  try {
    const r = await fetch(url, { method: "POST", body: fd });
    const j = await r.json();
    if (!r.ok || j.erro) throw new Error(j.erro || "Erro no servidor");
    statusEl.textContent = j.conjunto + " · " + j.n_amostras + " amostras × " + j.n_atributos + " atributos";
    return j;
  } catch (e) {
    statusEl.className = "status erro"; statusEl.textContent = "⚠ " + e.message; return null;
  } finally { botao.disabled = false; }
}

function kpis(el, itens) {
  el.innerHTML = itens.map(([n, v]) => `<div class="kpi"><div class="valor">${v}</div><div class="nome">${n}</div></div>`).join("");
}

function tracosPorRotulo(x, y, rot, z, tipo) {
  const grupos = {};
  rot.forEach((r, i) => { (grupos[r] = grupos[r] || []).push(i); });
  return Object.keys(grupos).slice(0, 12).map((g, gi) => {
    const idx = grupos[g];
    const t = { x: idx.map((i) => x[i]), y: idx.map((i) => y[i]), name: g, mode: "markers",
      type: tipo || "scattergl", marker: { size: tipo === "scatter3d" ? 3 : 6, color: CORES[gi % CORES.length], opacity: 0.8 } };
    if (z) t.z = idx.map((i) => z[i]);
    return t;
  });
}

/* ================= CLÁSSICO ================= */
async function rodarClassico() {
  const d = await chamar("/api/classico", formulario({ n_componentes: $("c_ncomp").value }), $("status-classico"), $("rodar-classico"));
  if (!d) return;
  kpis($("kpis-classico"), [
    ["Dimensão original", d.n_atributos],
    ["Componentes usados", d.n_componentes],
    ["Variância retida", pct(d.variancia_retida)],
    ["Componentes p/ 95%", d.componentes_95],
    ["Fator de compressão", d.compressao + "×"],
  ]);

  const labels = d.variancia_explicada.map((_, i) => "PC" + (i + 1));
  Plotly.react("g-scree", [
    { x: labels, y: d.variancia_explicada, type: "bar", name: "Individual", marker: { color: labels.map((_, i) => i < d.n_componentes ? "#0f9d8a" : "#b8d9d4") } },
    { x: labels, y: d.variancia_acumulada, type: "scatter", mode: "lines+markers", name: "Acumulada", line: { color: "#0b3d91" } },
  ], lay({ yaxis: { tickformat: ".0%", gridcolor: "#e9edf4", range: [0, 1.02] },
    shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 0.95, y1: 0.95, line: { dash: "dot", color: "#e07b39" } }] }), CFG);

  const p = d.projecao;
  Plotly.react("g-proj2d", tracosPorRotulo(p.pc1, p.pc2, p.rotulos), lay({ xaxis: { title: "PC1" }, yaxis: { title: "PC2" } }), CFG);
  Plotly.react("g-proj3d", tracosPorRotulo(p.pc1, p.pc2, p.rotulos, p.pc3, "scatter3d"),
    lay({ margin: { l: 0, r: 0, t: 0, b: 0 }, scene: { xaxis: { title: "PC1" }, yaxis: { title: "PC2" }, zaxis: { title: "PC3" } } }), CFG);

  Plotly.react("g-erro", [{ x: d.erro_reconstrucao.map((_, i) => i + 1), y: d.erro_reconstrucao, mode: "lines+markers", line: { color: "#0f9d8a" } }],
    lay({ xaxis: { title: "k componentes" }, yaxis: { title: "MSE", gridcolor: "#e9edf4" } }), CFG);

  Plotly.react("g-cargas", [{ z: d.cargas, x: d.atributos, y: d.cargas.map((_, i) => "PC" + (i + 1)), type: "heatmap",
    colorscale: [[0, "#e07b39"], [0.5, "#ffffff"], [1, "#0f9d8a"]], zmid: 0 }],
    lay({ margin: { l: 50, r: 16, t: 10, b: 120 }, xaxis: { tickangle: -45, automargin: true } }), CFG);

  const bi = d.biplot;
  Plotly.react("g-biplot", bi.map((a, i) => ({ x: [0, a.x], y: [0, a.y], mode: "lines+text", text: ["", a.nome], textposition: "top center",
    line: { color: CORES[i % CORES.length], width: 2 }, showlegend: false, hoverinfo: "text", hovertext: a.nome })),
    lay({ xaxis: { title: "PC1", zeroline: true }, yaxis: { title: "PC2", scaleanchor: "x" } }), CFG);

  $("top-atributos").innerHTML = d.principais_atributos.map((c) => {
    const m = Math.max(...c.atributos.map((a) => Math.abs(a.carga)));
    return `<div><h4>${c.componente}</h4>` + c.atributos.map((a) =>
      `<div class="barra-top"><span class="nome" title="${a.nome}">${a.nome}</span><span class="trilho"><span class="preench ${a.carga < 0 ? "neg" : ""}" style="width:${(Math.abs(a.carga) / m) * 100}%"></span></span><span class="num">${a.carga.toFixed(3)}</span></div>`).join("") + "</div>";
  }).join("");
}

/* ================= QUÂNTICO ================= */
function desenharCircuito(t, q) {
  const tMostra = Math.min(t, 5);
  const linhas = tMostra + 2, h = 46, topo = 30, W = 1000;
  const y = (i) => topo + i * h;
  let s = `<svg viewBox="0 0 ${W} ${topo + linhas * h}" xmlns="http://www.w3.org/2000/svg" font-family="JetBrains Mono, monospace" font-size="13">`;
  const nomes = [];
  for (let i = 0; i < tMostra; i++) nomes.push(i === tMostra - 1 && t > tMostra ? `|0⟩ ×${t - tMostra + 1}` : `|0⟩ q${i}`);
  nomes.push(`ρ (${q} qubits)`, `purif. (${q})`);
  nomes.forEach((n, i) => {
    s += `<text x="8" y="${y(i) + 4}" fill="#1b2333">${n}</text>`;
    s += `<line x1="120" x2="${W - 20}" y1="${y(i)}" y2="${y(i)}" stroke="#8a93a6" stroke-width="${i >= tMostra ? 3 : 1.5}"/>`;
  });
  // Hadamards
  for (let i = 0; i < tMostra; i++) s += `<rect x="140" y="${y(i) - 14}" width="28" height="28" rx="4" fill="#0b3d91"/><text x="149" y="${y(i) + 5}" fill="#fff">H</text>`;
  // U^(2^j) controlados
  for (let i = 0; i < tMostra; i++) {
    const x = 190 + i * 100;
    const ultimo = i === tMostra - 1;
    const exp = ultimo ? (t > tMostra ? `2^${t - tMostra}…2^0` : "2^0") : `2^${t - 1 - i}`;
    s += `<line x1="${x + 40}" x2="${x + 40}" y1="${y(i)}" y2="${y(tMostra) - 16}" stroke="#6b3fd4" stroke-width="2"/>`;
    s += `<circle cx="${x + 40}" cy="${y(i)}" r="6" fill="#6b3fd4"/>`;
    s += `<rect x="${x}" y="${y(tMostra) - 16}" width="80" height="${h + 32}" rx="6" fill="#efe8ff" stroke="#6b3fd4"/>`;
    s += `<text x="${x + 6}" y="${y(tMostra) + 18}" fill="#4a25a6">e^(2πiτρ)</text><text x="${x + 40}" text-anchor="middle" y="${y(tMostra) + 36}" fill="#4a25a6" font-size="11">^${exp}</text>`;
  }
  const xq = 190 + tMostra * 100 + 10;
  s += `<rect x="${xq}" y="${y(0) - 16}" width="70" height="${y(tMostra - 1) - y(0) + 32}" rx="6" fill="#0f9d8a"/><text x="${xq + 10}" y="${(y(0) + y(tMostra - 1)) / 2 + 5}" fill="#fff">QFT†</text>`;
  for (let i = 0; i < tMostra; i++) {
    const xm = xq + 95;
    s += `<rect x="${xm}" y="${y(i) - 14}" width="34" height="28" rx="4" fill="#fff" stroke="#1b2333"/><path d="M${xm + 6} ${y(i) + 8} Q${xm + 17} ${y(i) - 8} ${xm + 28} ${y(i) + 8}" fill="none" stroke="#1b2333"/><line x1="${xm + 17}" y1="${y(i) + 8}" x2="${xm + 26}" y2="${y(i) - 8}" stroke="#1b2333"/>`;
  }
  const xt = xq + 145;
  s += `<rect x="${xt}" y="${y(tMostra) - 16}" width="100" height="32" rx="6" fill="#fff4d6" stroke="#e0a800"/><text x="${xt + 8}" y="${y(tMostra) + 5}" fill="#7a5a00">tomografia</text>`;
  s += `</svg>`;
  $("circuito").innerHTML = s;
}

async function rodarQuantico() {
  window._qRodou = true;
  const d = await chamar("/api/quantico", formulario({ n_componentes: $("q_ncomp").value, qubits_precisao: $("q_prec").value, shots: $("q_shots").value }),
    $("status-quantico"), $("rodar-quantico"));
  if (!d) return;
  kpis($("kpis-quantico"), [
    ["Qubits de dados (log₂ d)", d.qubits_sistema],
    ["Qubits de precisão", d.qubits_precisao],
    ["Qubits no total", d.qubits_total],
    ["Variância retida (qPCA)", pct(d.variancia_retida_quantica)],
    ["Fidelidade média |⟨q|c⟩|²", d.fidelidade_media.toFixed(4)],
    ["Entropia de von Neumann", d.entropia_von_neumann.toFixed(3) + " bits"],
  ]);
  desenharCircuito(d.qubits_precisao, d.qubits_sistema);

  const h = d.histograma;
  const picos = new Set(d.tabela.map((r) => r.pico_k));
  Plotly.react("g-hist", [
    { x: h.lambda, y: h.contagens, type: "bar", name: "Medições (shots)", marker: { color: h.k.map((k) => (picos.has(k) ? "#6b3fd4" : "#cbbdf0")) },
      customdata: h.k, hovertemplate: "k=%{customdata}<br>λ≈%{x:.4f}<br>%{y} contagens<extra></extra>" },
    { x: h.lambda, y: h.probabilidade_teorica, type: "scatter", mode: "lines", name: "Distribuição teórica", line: { color: "#0f9d8a", width: 1.5 } },
  ], lay({ xaxis: { title: "autovalor estimado λ = k / (2ᵗ·τ)  (fração da variância)" }, yaxis: { title: "contagens", type: "log", gridcolor: "#e9edf4" }, bargap: 0.05 }), CFG);

  const n = d.autovalores_quanticos.length;
  const lc = d.tabela.map((r) => r.lambda_classico);
  Plotly.react("g-autoval", [
    { x: d.tabela.map((r) => r.pc_classico), y: lc, type: "bar", name: "Clássico (exato)", marker: { color: "#0f9d8a" } },
    { x: d.tabela.map((r) => r.pc_classico), y: d.autovalores_quanticos, type: "bar", name: "Quântico (QPE)", marker: { color: "#6b3fd4" } },
  ], lay({ barmode: "group", yaxis: { tickformat: ".1%", gridcolor: "#e9edf4" } }), CFG);

  const p = d.projecao;
  Plotly.react("g-qproj", tracosPorRotulo(p.pc1, p.pc2, p.rotulos), lay({ xaxis: { title: "qPC1" }, yaxis: { title: n > 1 ? "qPC2" : "" } }), CFG);

  Plotly.react("g-rho", [{ z: d.matriz_densidade, x: d.atributos, y: d.atributos, type: "heatmap",
    colorscale: [[0, "#e07b39"], [0.5, "#ffffff"], [1, "#6b3fd4"]], zmid: 0 }],
    lay({ margin: { l: 90, r: 10, t: 10, b: 90 }, xaxis: { tickangle: -45, automargin: true, showticklabels: d.atributos.length <= 16 },
      yaxis: { autorange: "reversed", automargin: true, showticklabels: d.atributos.length <= 16 } }), CFG);

  const amp = d.amplitudes_amostra0;
  const bits = Math.log2(amp.length);
  Plotly.react("g-amp", [{ x: amp.map((_, i) => "|" + i.toString(2).padStart(bits, "0") + "⟩"), y: amp, type: "bar",
    marker: { color: amp.map((a) => (a >= 0 ? "#6b3fd4" : "#e07b39")) } }],
    lay({ xaxis: { tickangle: -60, showticklabels: amp.length <= 32 }, yaxis: { title: "amplitude", gridcolor: "#e9edf4" } }), CFG);

  $("tabela-q").innerHTML = `<table><thead><tr><th>Componente</th><th>Pico k</th><th>Fase k/2ᵗ</th><th>Contagens</th><th>λ quântico</th><th>PC clássico</th><th>λ clássico</th><th>Erro relativo</th><th>Fidelidade</th></tr></thead><tbody>` +
    d.tabela.map((r) => `<tr><td>${r.componente}</td><td>${r.pico_k}</td><td>${r.fase}</td><td>${r.contagens}</td><td>${pct(r.lambda_quantico, 2)}</td><td>${r.pc_classico}</td><td>${pct(r.lambda_classico, 2)}</td><td>${pct(Math.abs(r.lambda_quantico - r.lambda_classico) / r.lambda_classico, 2)}</td><td>${r.fidelidade.toFixed(4)}</td></tr>`).join("") +
    `</tbody></table><p style="font-size:.82rem;color:#5b6578;margin:8px 0 0">Pureza tr(ρ²) = ${d.pureza.toFixed(4)} · τ = ${d.tau.toFixed(3)} · ${d.shots} shots · espaço de Hilbert ${d.dimensao_hilbert}-dimensional</p>`;
}

function rodarTudo() {
  rodarClassico();
  if (window._qRodou) rodarQuantico();
}

rodarClassico();
