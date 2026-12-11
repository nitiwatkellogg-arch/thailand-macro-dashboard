/* Thailand Macroeconomic & International Finance Monitor - front end.
 * Reads window.DASHBOARD_DATA (built by pipeline/bundle.py). No network calls.
 * Components: KpiCard, ChartPanel, OutlookPanel, StatusTable, HistoryTable.
 */
(function () {
  "use strict";
  const D = window.DASHBOARD_DATA;
  if (!D) { document.body.innerHTML = "<p style='padding:2rem'>No data bundle found. Run <code>python dashboard.py refresh</code>.</p>"; return; }
  const IND = Object.fromEntries(D.indicators.map(i => [i.id, i]));
  const S = D.series;
  const state = { from: null, to: null, preset: "full", mpiMode: "yoy" };

  // ------------------------------------------------------------------ helpers
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const FREQ = { gdp: "Q", mpi: "M", cpi: "M", rates: "D", fx: "D", reer: "M", ca: "M", yield10: "M" };
  function fmtDate(s, f) {
    if (!s) return "-";
    const [y, m, d] = s.split("-").map(Number);
    if (f === "Q") return `${y}-Q${Math.floor((m - 1) / 3) + 1}`;
    if (f === "M") return `${MON[m - 1]} ${y}`;
    return `${String(d).padStart(2, "0")} ${MON[m - 1]} ${y}`;
  }
  const fmtTs = s => s ? s.replace("T", " ").replace(/([+-]\d\d:\d\d)$/, " (UTC$1)") : "-";
  const nf = (v, d) => v == null || isNaN(v) ? "-" : Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const sgn = (v, d) => v == null || isNaN(v) ? "-" : (v > 0 ? "+" : v < 0 ? "\u2212" : "\u00b1") + nf(Math.abs(v), d);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const el = (tag, attrs = {}, html = "") => { const e = document.createElement(tag); Object.assign(e, attrs); if (html) e.innerHTML = html; return e; };

  function lastValid(id, col, offset = 0) {           // offset 0 = latest non-null, 1 = previous ...
    const s = S[id]; if (!s) return null;
    let seen = -1;
    for (let i = s.date.length - 1; i >= 0; i--) {
      if (s[col][i] != null) { seen++; if (seen === offset) return { date: s.date[i], value: s[col][i], i }; }
    }
    return null;
  }
  function windowIdx(id) {
    const s = S[id]; const out = [];
    if (!s) return out;
    for (let i = 0; i < s.date.length; i++) if (s.date[i] >= state.from && s.date[i] <= state.to) out.push(i);
    return out;
  }
  const pick = (id, col, idx) => idx.map(i => S[id][col][i]);
  const maxDate = () => Object.values(S).map(s => s.date[s.date.length - 1]).sort().pop();
  const minDate = () => Object.values(S).map(s => s.date[0]).sort()[0];

  // ------------------------------------------------------------------ KPI logic (economic meaning, not good/bad)
  const ARW = d => d > 0 ? "\u25B2" : d < 0 ? "\u25BC" : "\u25B6";
  function kpiFor(id) {
    const cfg = IND[id];
    const L = (c, o = 0) => lastValid(id, c, o);
    switch (id) {
      case "gdp": { const a = L("gdp_yoy"), b = L("gdp_yoy", 1); const d = a.value - b.value;
        return { v: nf(a.value, 1), u: "% YoY", date: fmtDate(a.date, "Q"), d, chg: `${sgn(d, 1)} pp vs ${fmtDate(b.date, "Q")} (${nf(b.value, 1)}%)`,
          meaning: Math.abs(d) < 0.05 ? "Growth broadly unchanged" : d > 0 ? "Growth accelerating" : "Growth slowing" }; }
      case "mpi": { const a = L("mpi_yoy"), b = L("mpi_yoy", 1), lv = L("mpi_2021"); const d = a.value - b.value;
        return { v: sgn(a.value, 1), u: "% YoY", date: fmtDate(a.date, "M") + (lv ? ` \u00b7 index ${nf(lv.value, 1)} (2021=100)` : ""), d,
          chg: `${sgn(d, 1)} pp vs ${fmtDate(b.date, "M")} (${sgn(b.value, 1)}%)`, meaning: a.value >= 0 ? "Manufacturing expanding YoY" : "Manufacturing contracting YoY" }; }
      case "cpi": { const a = L("cpi_yoy"), b = L("cpi_yoy", 1); const d = a.value - b.value; const [lo, hi] = D.inflation_target;
        const pos = a.value < lo ? "below" : a.value > hi ? "above" : "within";
        return { v: nf(a.value, 2), u: "% YoY", date: fmtDate(a.date, "M"), d, chg: `${sgn(d, 2)} pp vs ${fmtDate(b.date, "M")} (${nf(b.value, 2)}%)`,
          meaning: `Inflation ${Math.abs(d) < 0.05 ? "stable" : d > 0 ? "rising" : "falling"} \u00b7 ${pos} 1\u20133% target` }; }
      case "rates": { const s = S.rates, n = s.date.length - 1; const cur = s.differential[n];
        let j = n; while (j > 0 && s.differential[j - 1] === cur) j--; const prev = j > 0 ? s.differential[j - 1] : null; const d = prev == null ? 0 : cur - prev;
        return { v: sgn(cur, 3), u: "pp", date: `${fmtDate(s.date[n], "D")} \u00b7 TH ${nf(s.th_policy[n], 2)}% / US ${nf(s.us_mid[n], 3)}%`, d,
          chg: prev == null ? "no change in sample" : `${sgn(d, 3)} pp since ${fmtDate(s.date[j], "D")} (was ${sgn(prev, 3)})`,
          meaning: cur < 0 ? "Thai rate below US rate" : cur > 0 ? "Thai rate above US rate" : "Rates equal" }; }
      case "fx": { const a = L("thb_per_usd"), b = L("thb_per_usd", 1); const d = a.value - b.value;
        return { v: nf(a.value, 3), u: "THB per USD", date: fmtDate(a.date, "D"), d, chg: `${sgn(d, 3)} (${sgn(100 * d / b.value, 2)}%) vs ${fmtDate(b.date, "D")}`,
          meaning: d > 0 ? "THB depreciated vs USD" : d < 0 ? "THB appreciated vs USD" : "Unchanged" }; }
      case "reer": { const a = L("reer"), b = L("reer", 1); const p = 100 * (a.value / b.value - 1);
        return { v: nf(a.value, 2), u: "2020=100", date: fmtDate(a.date, "M"), d: p, chg: `${sgn(p, 2)}% vs ${fmtDate(b.date, "M")} (${nf(b.value, 2)})`,
          meaning: p > 0 ? "Real appreciation" : p < 0 ? "Real depreciation" : "Unchanged" }; }
      case "ca": { const a = L("ca_usd_bn"), b = L("ca_usd_bn", 1); const d = a.value - b.value;
        const flag = S.ca.flag[a.i] === "p" ? " (preliminary)" : "";
        return { v: sgn(a.value, 2), u: "USD bn", date: fmtDate(a.date, "M") + flag, d, chg: `${sgn(d, 2)} bn vs ${fmtDate(b.date, "M")} (${sgn(b.value, 2)})`,
          meaning: a.value >= 0 ? "Current account surplus" : "Current account deficit" }; }
      case "yield10": { const a = L("yield_10y"), b = L("yield_10y", 1); const d = a.value - b.value;
        return { v: nf(a.value, 2), u: "% p.a.", date: fmtDate(a.date, "M"), d, chg: `${sgn(d * 100, 0)} bp vs ${fmtDate(b.date, "M")} (${nf(b.value, 2)}%)`,
          meaning: Math.abs(d) < 0.005 ? "Yield unchanged" : d > 0 ? "Yield rising" : "Yield falling" }; }
    }
  }
  const KPI_NAMES = { gdp: "Real GDP growth", mpi: "Manufacturing production (MPI)", cpi: "Headline CPI inflation",
    rates: "TH\u2013US policy rate differential", fx: "THB/USD exchange rate", reer: "Real effective exchange rate",
    ca: "Current account balance", yield10: "10Y government bond yield" };

  function renderKpis() {
    const box = document.getElementById("kpis"); box.innerHTML = "";
    for (const cfg of D.indicators) {
      const st = (D.state.indicators || {})[cfg.id] || {};
      const card = el("div", { className: "kpi" + (st.status === "failed" ? " stale" : "") });
      if (!S[cfg.id]) { card.innerHTML = `<div class="name">${esc(KPI_NAMES[cfg.id])}</div><div class="value">n/a</div><div class="chg">No data retrieved yet</div>`; box.append(card); continue; }
      const k = kpiFor(cfg.id);
      card.innerHTML = `<div class="name">${esc(KPI_NAMES[cfg.id])}</div>
        <div class="value">${k.v}<span class="unit">${esc(k.u)}</span></div>
        <div class="chg"><span class="arrow" aria-hidden="true">${ARW(k.d)}</span>${esc(k.chg)}</div>
        <div class="meaning">${esc(k.meaning)}</div>
        <div class="date">Latest: ${esc(k.date)} \u00b7 ${esc(cfg.frequency)}${st.status === "failed" ? " \u00b7 \u26A0 not refreshed" : ""}</div>`;
      card.title = `Change basis: ${cfg.change_basis}`;
      box.append(card);
    }
  }

  // ------------------------------------------------------------------ outlook
  function renderOutlook() {
    const o = D.outlook, box = document.getElementById("outlook");
    const grid = o.assessments.map(a => `<div class="oi"><div class="t">${esc(a.topic)}</div><div class="s">${esc(a.status)}</div>
      <div class="stm">${esc(a.statement)}</div><div class="cmp">Comparison: ${esc(a.comparison)} \u00b7 Rule: ${esc(a.rule)}</div></div>`).join("");
    const overall = o.overall.map(p => `<p><span class="pill ${p.type === "interpretation" ? "interp" : ""}">${esc(p.type)}</span>${esc(p.text)}</p>`).join("");
    box.innerHTML = `<div class="outlook-grid">${grid}</div><div class="overall"><b>Overall assessment</b>${overall}
      <div class="disclaimer">${esc(o.disclaimer)}</div></div>`;
  }

  // ------------------------------------------------------------------ charts
  function baseLayout(ytitle) {
    const grid = css("--grid"), txt = css("--text-secondary");
    return {
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
      font: { family: css("--font") || "system-ui", size: 12, color: txt },
      margin: { l: 56, r: 14, t: 10, b: 36 }, hovermode: "x unified",
      hoverlabel: { bgcolor: css("--surface-1"), bordercolor: css("--border"), font: { color: css("--text-primary") } },
      legend: { orientation: "h", x: 0, y: 1.02, yanchor: "bottom", bgcolor: "rgba(0,0,0,0)" },
      xaxis: { type: "date", gridcolor: grid, linecolor: css("--border"), showspikes: true, spikemode: "across", spikethickness: 1, spikecolor: css("--text-muted"), spikedash: "dot" },
      yaxis: { title: { text: ytitle, standoff: 6 }, gridcolor: grid, zeroline: false, linecolor: css("--border"), automargin: true },
      shapes: [], annotations: []
    };
  }
  const hline = (y, dash = "solid", color) => ({ type: "line", xref: "paper", x0: 0, x1: 1, y0: y, y1: y, line: { color: color || css("--text-muted"), width: 1, dash } });
  const line = (x, y, name, color, extra = {}) => ({ type: "scatter", mode: "lines", x, y, name, line: { color, width: 2 }, connectgaps: false, ...extra });

  const CHARTS = {
    gdp(idx) {
      const x = pick("gdp", "date", idx), y = pick("gdp", "gdp_yoy", idx), lv = pick("gdp", "real_gdp_thb_mn", idx), fl = pick("gdp", "flag", idx);
      const lay = baseLayout("% YoY"); lay.shapes.push(hline(0)); lay.bargap = 0.25; lay.hovermode = "closest";
      return [[{ type: "bar", x, y, name: "Real GDP growth", marker: { color: css("--series-1") },
        customdata: x.map((d, i) => [fmtDate(d, "Q"), nf(lv[i] / 1e3, 1), fl[i] === "p" ? " (preliminary)" : fl[i] === "r" ? " (revised)" : ""]),
        hovertemplate: "%{customdata[0]}%{customdata[2]}<br>Real GDP growth: <b>%{y:.1f}% YoY</b><br>Level: %{customdata[1]} bn THB (CVM, ref. 2002)<extra></extra>" }], lay];
    },
    mpi(idx) {
      const x = pick("mpi", "date", idx);
      if (state.mpiMode === "yoy") {
        const lay = baseLayout("% YoY"); lay.shapes.push(hline(0));
        const base = pick("mpi", "mpi_yoy_base", idx);
        return [[line(x, pick("mpi", "mpi_yoy", idx), "MPI growth (YoY)", css("--series-1"), {
          customdata: base.map(b => b ? `${b}=100 series` : ""), hovertemplate: "<b>%{y:.1f}% YoY</b> (from %{customdata})<extra></extra>" })], lay];
      }
      const lay = baseLayout("Index (base year = 100)");
      return [[
        line(x, pick("mpi", "mpi_2021", idx), "Current: 2021=100 (chain-linked)", css("--series-1"), { hovertemplate: "%{y:.1f}" }),
        line(x, pick("mpi", "mpi_2016", idx), "Previous base: 2016=100", css("--series-2"), { hovertemplate: "%{y:.1f}" }),
        line(x, pick("mpi", "mpi_2011", idx), "Earlier base: 2011=100", css("--series-3"), { hovertemplate: "%{y:.1f}" }),
      ], lay];
    },
    cpi(idx) {
      const x = pick("cpi", "date", idx), [lo, hi] = D.inflation_target;
      const lay = baseLayout("% YoY"); lay.shapes.push(hline(0));
      lay.shapes.push({ type: "rect", xref: "paper", x0: 0, x1: 1, y0: lo, y1: hi, fillcolor: css("--band"), line: { width: 0 }, layer: "below" });
      lay.annotations.push({ xref: "paper", x: 0.01, y: hi, yanchor: "bottom", xanchor: "left", text: `BOT target range ${lo}\u2013${hi}%`, showarrow: false, font: { size: 11, color: css("--text-secondary") } });
      const ix = pick("cpi", "cpi_index", idx);
      return [[line(x, pick("cpi", "cpi_yoy", idx), "Headline CPI inflation", css("--series-1"), {
        customdata: ix, hovertemplate: "<b>%{y:.2f}% YoY</b> (CPI index %{customdata:.2f})<extra></extra>" })], lay];
    },
    rates(idx) {
      const x = pick("rates", "date", idx);
      const lay = baseLayout("% p.a. (rates) / pp (differential)"); lay.shapes.push(hline(0, "dot"));
      return [[
        line(x, pick("rates", "th_policy", idx), "Thailand policy rate (% p.a.)", css("--series-1"), { line: { color: css("--series-1"), width: 2, shape: "hv" }, hovertemplate: "%{y:.2f}%" }),
        line(x, pick("rates", "us_mid", idx), "US fed funds target midpoint (% p.a.)", css("--series-2"), { line: { color: css("--series-2"), width: 2, shape: "hv" }, hovertemplate: "%{y:.3f}%" }),
        line(x, pick("rates", "differential", idx), "Differential TH \u2212 US (pp)", css("--series-3"), { line: { color: css("--series-3"), width: 2, shape: "hv", dash: "dash" }, hovertemplate: "%{y:+.3f} pp" }),
      ], lay];
    },
    fx(idx) {
      const lay = baseLayout("THB per 1 USD  (\u2191 = baht depreciation)");
      return [[line(pick("fx", "date", idx), pick("fx", "thb_per_usd", idx), "THB/USD", css("--series-1"), { hovertemplate: "<b>%{y:.3f} THB per USD</b><extra></extra>" })], lay];
    },
    reer(idx) {
      const lay = baseLayout("Index, 2020 = 100"); lay.shapes.push(hline(100, "dot"));
      lay.annotations.push({ xref: "paper", x: 0.995, xanchor: "right", y: 100, yanchor: "bottom", text: "2020 average = 100 (not a fair-value line)", showarrow: false, font: { size: 11, color: css("--text-muted") } });
      return [[line(pick("reer", "date", idx), pick("reer", "reer", idx), "REER (broad)", css("--series-1"), { hovertemplate: "<b>%{y:.2f}</b> (2020=100)<extra></extra>" })], lay];
    },
    ca(idx) {
      const x = pick("ca", "date", idx), fl = pick("ca", "flag", idx);
      const lay = baseLayout("USD billion"); lay.shapes.push(hline(0, "solid", css("--text-secondary"))); lay.hovermode = "closest"; lay.bargap = 0.15;
      lay.annotations.push({ xref: "paper", x: 0.01, xanchor: "left", y: 1, yref: "paper", yanchor: "top", text: "Above 0 = surplus \u00b7 below 0 = deficit", showarrow: false, font: { size: 11, color: css("--text-muted") } });
      return [[{ type: "bar", x, y: pick("ca", "ca_usd_bn", idx), name: "Current account", marker: { color: css("--series-1") },
        customdata: x.map((d, i) => [fmtDate(d, "M"), fl[i] === "p" ? " (preliminary)" : ""]),
        hovertemplate: "%{customdata[0]}%{customdata[1]}<br><b>%{y:+.2f} USD bn</b><extra></extra>" }], lay];
    },
    yield10(idx) {
      const lay = baseLayout("% per annum");
      return [[line(pick("yield10", "date", idx), pick("yield10", "yield_10y", idx), "10-year government bond yield", css("--series-1"), { hovertemplate: "<b>%{y:.2f}%</b><extra></extra>" })], lay];
    },
  };

  const PLOT_CFG = { responsive: true, displaylogo: false, scrollZoom: false, modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"] };

  function panelShell(id) {
    const cfg = IND[id], st = (D.state.indicators || {})[id] || {};
    const host = document.getElementById("p-" + id);
    const latest = lastValid(id, cfg.primary_value);
    const src2 = cfg.source_url_2 ? ` \u00b7 <a href="${esc(cfg.source_url_2)}" target="_blank" rel="noopener">Federal Reserve</a>` : "";
    const rows = [
      ["Series / dataset", cfg.series_id], ["Original source", cfg.original_source], ["Data endpoint", cfg.data_url + (cfg.data_url_2 ? " ; " + cfg.data_url_2 : "")],
      ["Base year", cfg.base_year], ["Seasonal adjustment", cfg.seasonal_adjustment], ["Quotation convention", cfg.quotation],
      ["Transformation", cfg.transformation], ["How to interpret", cfg.interpretation],
      ["Source substitution", cfg.substitution_note], ["Retrieval method", cfg.retrieval_note], ["Rejected alternative", cfg.rejected_alternative],
      ["KPI change basis", cfg.change_basis], ["Last successful retrieval", fmtTs(st.last_success)],
    ].filter(r => r[1]);
    host.className = "panel";
    host.innerHTML = `
      <div class="panel-head"><h3>${esc(cfg.name)}</h3>
        <div class="actions">${id === "mpi" ? `<div class="seg" role="group" aria-label="MPI view"><button data-m="yoy">YoY %</button><button data-m="level">Index level</button></div>` : ""}
        <button class="btn small" data-csv="${id}" title="Download the data shown (selected period) as CSV">CSV</button></div></div>
      <div class="meta">
        <span>Unit: <b>${esc(cfg.unit)}</b></span><span>Frequency: <b>${esc(cfg.frequency)}</b></span>
        <span>Latest observation: <b>${latest ? fmtDate(latest.date, FREQ[id]) : "-"}</b></span>
        ${cfg.base_year ? `<span>Base: <b>${esc(String(cfg.base_year).split(".")[0].split("(")[0].slice(0, 60))}</b></span>` : ""}
        <span>Source: <a href="${esc(cfg.source_url)}" target="_blank" rel="noopener">${esc(cfg.source_org)}</a>${src2}</span>
      </div>
      ${cfg.quotation ? `<div class="quote">${esc(cfg.quotation)}</div>` : ""}
      ${st.status === "failed" ? `<div class="stale-note">\u26A0 Last refresh of this source failed (${esc(st.error)}). Showing last successfully retrieved data.</div>` : ""}
      <div class="chart" id="c-${id}" role="img" aria-label="${esc(cfg.name)} chart"></div>
      <details class="about"><summary>About this indicator \u2014 methodology, transformation &amp; interpretation</summary>
        <dl>${rows.map(r => `<dt>${esc(r[0])}</dt><dd>${esc(r[1])}</dd>`).join("")}</dl></details>`;
    host.querySelector("[data-csv]").addEventListener("click", () => exportCsv([id]));
    if (id === "mpi") host.querySelectorAll("[data-m]").forEach(b => {
      b.classList.toggle("on", b.dataset.m === state.mpiMode);
      b.addEventListener("click", () => { state.mpiMode = b.dataset.m; host.querySelectorAll("[data-m]").forEach(x => x.classList.toggle("on", x === b)); drawChart("mpi"); });
    });
  }

  function drawChart(id) {
    if (!S[id]) { document.getElementById("c-" + id).innerHTML = "<p>No data available.</p>"; return; }
    const [traces, layout] = CHARTS[id](windowIdx(id));
    layout.xaxis.range = [state.from, state.to];
    Plotly.react("c-" + id, traces, layout, { ...PLOT_CFG, toImageButtonOptions: { filename: "thailand_" + id, format: "png", scale: 2 } });
  }
  const drawAll = () => D.indicators.forEach(c => S[c.id] && drawChart(c.id));

  // ------------------------------------------------------------------ CSV export
  function exportCsv(ids) {
    const lines = [];
    if (ids.length === 1) {
      const id = ids[0], s = S[id], cols = Object.keys(s);
      lines.push(`# ${IND[id].name} | unit: ${IND[id].unit} | source: ${IND[id].source_org} | period ${state.from} to ${state.to}`);
      lines.push(cols.join(","));
      for (const i of windowIdx(id)) lines.push(cols.map(c => s[c][i] ?? "").join(","));
    } else {
      lines.push("indicator,date,variable,value");
      for (const id of ids) { const s = S[id]; if (!s) continue;
        for (const i of windowIdx(id)) for (const c of Object.keys(s)) if (c !== "date" && s[c][i] != null) lines.push(`${id},${s.date[i]},${c},${s[c][i]}`); }
    }
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const a = el("a", { href: URL.createObjectURL(blob), download: `thailand_${ids.length === 1 ? ids[0] : "all_indicators"}_${state.from}_${state.to}.csv` });
    document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }

  // ------------------------------------------------------------------ status, history, header
  const stBadge = s => `<span class="st ${esc(s)}"><span class="ico" aria-hidden="true">${s === "success" ? "\u2713" : s === "partial" ? "!" : "\u2715"}</span>${esc(s === "success" ? "Success" : s === "partial" ? "Partial" : "Failed")}</span>`;
  function renderStatus() {
    const t = document.getElementById("statusTbl"), st = D.state.indicators || {};
    t.innerHTML = `<thead><tr><th>Indicator</th><th>Source</th><th>Last refresh status</th><th>Latest observation</th><th>Observations stored</th><th>Last attempt</th><th>Last success</th><th>Notes / errors</th></tr></thead><tbody>` +
      D.indicators.map(c => { const s = st[c.id] || {};
        return `<tr><td>${esc(c.name)}</td><td><a href="${esc(c.source_url)}" target="_blank" rel="noopener">${esc(c.source_org)}</a></td>
          <td>${s.status ? stBadge(s.status) : "-"}</td><td class="num">${fmtDate(s.latest_observation, FREQ[c.id])}</td><td class="num">${nf(s.observations, 0)}</td>
          <td class="num">${esc(fmtTs(s.last_attempt))}</td><td class="num">${esc(fmtTs(s.last_success))}</td><td>${esc([s.error, s.warnings].filter(Boolean).join(" \u00b7 ")) || "-"}</td></tr>`; }).join("") + "</tbody>";
  }
  function renderHistory() {
    const t = document.getElementById("historyTbl");
    t.innerHTML = `<thead><tr><th>Refresh started</th><th>Status</th><th>Sources OK</th><th>New obs.</th><th>Revised obs.</th><th>Details</th></tr></thead><tbody>` +
      D.history.map(h => { const nn = h.results.reduce((a, r) => a + (+r.new_observations || 0), 0), rv = h.results.reduce((a, r) => a + (+r.revised_observations || 0), 0);
        const fails = h.results.filter(r => r.status !== "success").map(r => `${r.indicator}: ${r.error}`).join("; ");
        return `<tr><td class="num">${esc(fmtTs(h.started))}</td><td>${stBadge(h.status)}</td><td class="num">${h.succeeded}/${h.attempted}</td>
          <td class="num">${nf(nn, 0)}</td><td class="num">${nf(rv, 0)}</td><td>${esc(fails || (h.subset ? "subset: " + h.subset.join(", ") : "all sources refreshed"))}</td></tr>`; }).join("") + "</tbody>";
  }
  function renderHeader() {
    const s = D.state, la = s.last_attempt || {}, fs = s.last_full_success || {};
    document.getElementById("refreshStrip").innerHTML = `
      <span>Last refresh attempt: <b>${esc(fmtTs(la.time))}</b> ${la.status ? `<span class="badge ${esc(la.status)}"><span class="dot"></span>${esc(la.status === "success" ? "full success" : la.status)}</span>` : ""}</span>
      <span>Last successful full refresh: <b>${esc(fmtTs(fs.time))}</b></span>
      <span>Time zone: <b>${esc(D.timezone)}</b></span>`;
    const failed = Object.entries(s.indicators || {}).filter(([, v]) => v.status === "failed");
    if (failed.length) document.getElementById("alerts").innerHTML = `<div class="alert">\u26A0 <strong>Partial refresh:</strong> ${failed.length} source(s) could not be refreshed in the last attempt
      (${failed.map(([k]) => esc(IND[k].name)).join(", ")}). Their charts show the last successfully retrieved data. See <em>Data source status</em> below.</div>`;
    document.getElementById("genStamp").textContent = `Dashboard data bundle generated ${fmtTs(D.generated_at)}.`;
  }

  // ------------------------------------------------------------------ range controls
  function setPreset(p) {
    const latest = maxDate();
    state.preset = p; state.to = latest;
    if (p === "full") state.from = D.default_start;
    else { const d = new Date(latest + "T00:00:00Z"); d.setUTCFullYear(d.getUTCFullYear() - Number(p)); state.from = d.toISOString().slice(0, 10); }
    syncControls(); drawAll();
  }
  function syncControls() {
    document.getElementById("dFrom").value = state.from; document.getElementById("dTo").value = state.to;
    document.querySelectorAll("#presets button").forEach(b => b.classList.toggle("on", b.dataset.p === state.preset));
  }
  function initControls() {
    const f = document.getElementById("dFrom"), t = document.getElementById("dTo");
    f.min = t.min = minDate(); f.max = t.max = maxDate();
    document.querySelectorAll("#presets button").forEach(b => b.addEventListener("click", () => setPreset(b.dataset.p)));
    document.getElementById("applyRange").addEventListener("click", () => {
      if (!f.value || !t.value || f.value >= t.value) { f.setCustomValidity("Start must be before end"); f.reportValidity(); return; }
      f.setCustomValidity(""); state.from = f.value; state.to = t.value; state.preset = "custom"; syncControls(); drawAll();
    });
    document.getElementById("exportAll").addEventListener("click", () => exportCsv(D.indicators.map(c => c.id)));
    document.getElementById("themeBtn").addEventListener("click", () => {
      const cur = document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      const next = cur === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = next;
      try { localStorage.setItem("thmacro-theme", next); } catch (e) { /* storage unavailable */ }
      drawAll();
    });
    try { const t0 = localStorage.getItem("thmacro-theme"); if (t0) document.documentElement.dataset.theme = t0; } catch (e) { /* ignore */ }
  }

  // ------------------------------------------------------------------ boot
  initControls();
  renderHeader(); renderKpis(); renderOutlook();
  D.indicators.forEach(c => panelShell(c.id));
  renderStatus(); renderHistory();
  setPreset("full");
})();
