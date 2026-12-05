/* SLM living survey site: table filtering/sorting and the interactive figures. No dependencies. */
(function () {
  "use strict";
  const tip = document.getElementById("tip");
  function showTip(evt, html) {
    tip.innerHTML = html; tip.hidden = false;
    const r = tip.getBoundingClientRect();
    let x = (evt.clientX ?? 0) + 14, y = (evt.clientY ?? 0) + 14;
    if (evt.type === "focus" || evt.type === "focusin") { const b = evt.target.getBoundingClientRect(); x = b.right + 8; y = b.top; }
    if (x + r.width > innerWidth - 8) x = Math.max(8, (evt.clientX ?? x) - r.width - 14);
    if (y + r.height > innerHeight - 8) y = Math.max(8, innerHeight - r.height - 8);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function hideTip() { tip.hidden = true; }
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---------------------------------------------------------------- tables
  document.querySelectorAll(".tablebox").forEach(box => {
    const table = box.querySelector("table"), tbody = table.tBodies[0];
    const rows = Array.from(tbody.rows), count = box.querySelector(".count");
    const search = box.querySelector("[data-search]"), newonly = box.querySelector("[data-newonly]");
    const facets = Array.from(box.querySelectorAll("[data-facet]"));
    table.querySelectorAll("th").forEach((th, i) => {
      if (th.dataset.kind === "num") rows.forEach(r => r.cells[i].setAttribute("data-num", ""));
    });
    const text = rows.map(r => r.textContent.toLowerCase());
    function apply() {
      const q = (search.value || "").toLowerCase().trim();
      let n = 0;
      rows.forEach((r, i) => {
        let ok = !q || q.split(/\s+/).every(w => text[i].includes(w));
        if (ok && newonly.checked) ok = r.dataset.new === "1";
        if (ok) for (const f of facets) if (f.value && r.dataset[f.dataset.facet] !== f.value) { ok = false; break; }
        r.hidden = !ok; if (ok) n++;
      });
      count.textContent = n === rows.length ? `${n} rows` : `${n} of ${rows.length} rows`;
    }
    search.addEventListener("input", apply); newonly.addEventListener("change", apply);
    facets.forEach(f => f.addEventListener("change", apply));
    table.querySelectorAll("th").forEach((th, i) => {
      th.tabIndex = 0;
      const sort = () => {
        const dir = th.getAttribute("aria-sort") === "ascending" ? -1 : 1;
        table.querySelectorAll("th").forEach(h => h.removeAttribute("aria-sort"));
        th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
        const num = th.dataset.kind === "num";
        const val = r => r.cells[i].dataset.v ?? r.cells[i].textContent;
        rows.sort((a, b) => {
          const x = val(a), y = val(b);
          if (num) { const fx = parseFloat(x), fy = parseFloat(y);
            if (isNaN(fx) && isNaN(fy)) return 0; if (isNaN(fx)) return 1; if (isNaN(fy)) return -1; return (fx - fy) * dir; }
          return x.localeCompare(y, undefined, { numeric: true }) * dir;
        });
        rows.forEach(r => tbody.appendChild(r));
      };
      th.addEventListener("click", sort);
      th.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sort(); } });
    });
    apply();
  });
  document.querySelectorAll("[data-tip]").forEach(el => {
    el.addEventListener("mouseenter", e => showTip(e, esc(el.dataset.tip)));
    el.addEventListener("mousemove", e => showTip(e, esc(el.dataset.tip)));
    el.addEventListener("mouseleave", hideTip);
    el.addEventListener("focus", e => showTip(e, esc(el.dataset.tip)));
    el.addEventListener("blur", hideTip);
  });

  // ---------------------------------------------------------------- figures
  const dataEl = document.getElementById("figdata");
  if (!dataEl) return;
  const D = JSON.parse(dataEl.textContent);
  const NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent, text) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  function hover(node, html) {
    node.style.cursor = "default";
    node.setAttribute("tabindex", "0");
    node.addEventListener("mousemove", e => showTip(e, html));
    node.addEventListener("mouseleave", hideTip);
    node.addEventListener("focus", e => showTip(e, html));
    node.addEventListener("blur", hideTip);
  }
  const ym = s => { const [y, m] = s.split("-").map(Number); return y + (m - 0.5) / 12; };
  const newTag = r => r.new_in === D.edition ? ' <span class="new">new in ' + esc(r.new_in) + "</span>" : "";
  const fmt = r => r < 10 ? r.toFixed(1) : Math.round(r).toLocaleString("en-US");
  const SHAPES = { "Dense": "circle", "Hybrid": "square", "Small-active MoE": "triangle", "Diffusion": "diamond" };
  const ACOL = { "Dense": "--c1", "Hybrid": "--c2", "Small-active MoE": "--c3", "Diffusion": "--c4" };
  function shape(g, kind, x, y, s, fill, stroke) {
    const a = { fill, stroke, "stroke-width": 2 };
    if (kind === "circle") return el("circle", { cx: x, cy: y, r: s / 2, ...a }, g);
    if (kind === "square") return el("rect", { x: x - s / 2.2, y: y - s / 2.2, width: s / 1.1, height: s / 1.1, rx: 1.5, ...a }, g);
    if (kind === "triangle") return el("path", { d: `M${x},${y - s * 0.62}L${x + s * 0.6},${y + s * 0.42}L${x - s * 0.6},${y + s * 0.42}Z`, ...a }, g);
    return el("path", { d: `M${x},${y - s * 0.62}L${x + s * 0.55},${y}L${x},${y + s * 0.62}L${x - s * 0.55},${y}Z`, ...a }, g);
  }
  function legend(container, items) {
    const d = document.createElement("div"); d.className = "legend";
    d.innerHTML = items.map(i => `<span>${i[0]}${esc(i[1])}</span>`).join("");
    container.appendChild(d);
  }
  const sw = (kind, color, dash) => kind === "arrow"
    ? `<svg viewBox="0 0 22 10" style="width:22px;height:10px"><line x1="1" y1="5" x2="16" y2="5" stroke="${color}" stroke-width="2.5" ${dash ? 'stroke-dasharray="4 2.5"' : ""}/><path d="M15,1L21,5L15,9Z" fill="${color}"/></svg>`
    : `<svg viewBox="0 0 14 14">${kind === "circle" ? `<circle cx="7" cy="7" r="5" fill="${color}"/>` : kind === "square" ? `<rect x="2" y="2" width="10" height="10" rx="1.5" fill="${color}"/>` : kind === "triangle" ? `<path d="M7,1L13,12L1,12Z" fill="${color}"/>` : kind === "diamond" ? `<path d="M7,1L13,7L7,13L1,7Z" fill="${color}"/>` : `<line x1="0" y1="7" x2="14" y2="7" stroke="${color}" stroke-width="2.5" ${kind === "dash" ? 'stroke-dasharray="3 2"' : ""}/>`}</svg>`;

  // ---- Punch Index: one row per claim, an arrow from own size to matched size (log parameters)
  function punch(box) {
    const st = box._state || (box._state = { sort: "punch", known: box.dataset.known === "1" });
    const nEst = D.claims.filter(c => c.reference_size_estimated).length;
    const ctr = document.createElement("div"); ctr.className = "filters";
    ctr.innerHTML = `<label>Order rows by <select data-k="sort"><option value="punch">Punch Index</option><option value="date">release date</option></select></label>
      <label class="chk"><input type="checkbox" data-k="est"> Include the ${nEst} claims against references of undisclosed size</label>`;
    box.appendChild(ctr);
    ctr.querySelector("[data-k=sort]").value = st.sort; ctr.querySelector("[data-k=est]").checked = !st.known;
    ctr.querySelector("[data-k=sort]").onchange = e => { st.sort = e.target.value; render(box); };
    ctr.querySelector("[data-k=est]").onchange = e => { st.known = !e.target.checked; render(box); };
    const RC = { "dense reference": "--c1", "MoE reference (total params)": "--c2", "with test-time scaling": "--c4" };
    const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length ? (s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2) : NaN; };
    const periods = [["2023–2024", D.claims.filter(c => c.date < "2025")], ["2025–2026", D.claims.filter(c => c.date >= "2025")]];
    const grid = document.createElement("div"); grid.className = "punchgrid"; box.appendChild(grid);
    const side = box.clientWidth >= 900;
    const W = side ? (box.clientWidth - 28) / 2 : box.clientWidth, narrow = W < 520;
    const LW = narrow ? 112 : 150, RW = 52, X0 = LW + 8, X1 = W - RW, RH = narrow ? 17 : 19;
    const lmin = Math.log10(0.04), lmax = Math.log10(4000);
    const X = b => X0 + (Math.log10(b) - lmin) / (lmax - lmin) * (X1 - X0);
    const shown = periods.map(([, r]) => r.filter(c => !st.known || !c.reference_size_estimated));
    const nmax = side ? Math.max(...shown.map(r => r.length)) : null;
    periods.forEach(([title, rows0], pi) => {
      const kn = rows0.filter(r => !r.reference_size_estimated).map(r => r.punch);
      const es = rows0.filter(r => r.reference_size_estimated).map(r => r.punch);
      let rows = shown[pi];
      rows = st.sort === "punch" ? [...rows].sort((a, b) => b.punch - a.punch) : [...rows].sort((a, b) => a.date.localeCompare(b.date));
      const cell = document.createElement("div"); grid.appendChild(cell);
      const h = document.createElement("div"); h.className = "punchhead";
      h.innerHTML = `<span class="period">${title}</span><span class="med"><b>${median(kn).toFixed(1)}×</b> median, known references (n=${kn.length})</span>` +
        (es.length ? `<span class="est">${median(es).toFixed(1)}× median, estimated references (n=${es.length})${st.known ? ", hidden" : ""}</span>` : "");
      cell.appendChild(h);
      const n = side ? nmax : rows.length, H = n * RH + 30;
      const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Punch Index ${title}: arrows from each model's size to the size it is reported to match` }, cell);
      const top = 4;
      for (let d = -1; d <= 3; d++) {
        el("line", { x1: X(10 ** d), x2: X(10 ** d), y1: top, y2: top + rows.length * RH, class: "gridl" }, svg);
        el("text", { x: X(10 ** d), y: top + rows.length * RH + 16, "text-anchor": "middle" }, svg, ["0.1B", "1B", "10B", "100B", "1000B"][d + 1]);
      }
      rows.forEach((r, i) => {
        const yy = top + i * RH + RH / 2;
        const link = box.dataset.href !== undefined;
        const g = link ? el("a", { href: (box.dataset.href || "") + "#c-" + r.slug, class: "prow", "aria-label": `${r.model}, ${fmt(r.punch)}×: sources` }, svg) : el("g", {}, svg);
        if (link) {
          const go = e => { e.preventDefault(); const h = (box.dataset.href || "") + "#c-" + r.slug; if (box.dataset.href) location.href = h; else { history.pushState(null, "", h); dispatchEvent(new HashChangeEvent("hashchange")); } };
          g.addEventListener("click", go); g.addEventListener("keydown", e => { if (e.key === "Enter") go(e); });
        }
        el("rect", { x: 0, y: yy - RH / 2, width: W, height: RH, fill: i % 2 === 0 ? css("--panel") : "transparent", opacity: 0.75 }, g);
        const est = r.reference_size_estimated, col = est ? css("--muted") : css(RC[r.reference] || "--c1");
        el("text", { x: LW, y: yy + 4, "text-anchor": "end", class: "lab", "font-size": narrow ? 11 : 12.5 }, g, r.model + (r.source_support === "not supported" ? " †" : r.source_support === "partly supported" ? " *" : ""));
        const x0 = X(r.size_b), x1 = X(r.equivalent_b);
        el("line", { x1: x0, x2: Math.max(x0, x1 - 7), y1: yy, y2: yy, stroke: col, "stroke-width": 2.6, "stroke-dasharray": est ? "5 3" : null, "stroke-linecap": "round" }, g);
        el("path", { d: `M${x1 - 9},${yy - 5}L${x1},${yy}L${x1 - 9},${yy + 5}Z`, fill: col }, g);
        el("circle", { cx: x0, cy: yy, r: 3.6, fill: css("--text"), stroke: css("--surface"), "stroke-width": 1.5 }, g);
        el("text", { x: W - 4, y: yy + 4, "text-anchor": "end", "font-weight": est ? 400 : 700, "font-size": 12.5, fill: est ? css("--muted") : css("--text") }, g, fmt(r.punch) + "×");
        const rm = r.reference_model || {}, ev = (r.evidence || [])[0];
        hover(g, `<b>${esc(r.model)}</b>${newTag(r)} · ${esc(r.date)}<br>${r.size_b}B matches <b>${esc(rm.name || "a " + r.equivalent_b + "B model")}</b> (${r.equivalent_b}B${est ? ", estimated" : ""})` +
          (ev ? `<br>${esc(ev.benchmark)}: <b>${esc(ev.small)}</b> vs. ${esc(ev.ref)}` : (r.claim ? `<br>${esc(r.claim)}` : "")) +
          `<br>Punch Index <b>${fmt(r.punch)}×</b>${r.source_support ? " · source check: " + esc(r.source_support) : ""}${link ? '<br><span style="opacity:.75">Click for paper, model cards and benchmarks</span>' : ""}`);
      });
    });
    legend(box, [[sw("circle", css("--text")), "model's own size"], [sw("arrow", css("--c1")), "dense reference of known size"],
      [sw("arrow", css("--c2")), "MoE reference (total parameters)"], [sw("arrow", css("--c4")), "with test-time scaling"],
      [sw("arrow", css("--muted"), true), "reference size undisclosed (estimated)"], ["*", "source partly supports the claim"], ["†", "source does not support it"]]);
  }

  // ---- release timeline
  function timeline(box) {
    const rel = D.releases, W = box.clientWidth, narrow = W < 640;
    const devs = [...new Set(rel.map(r => r.developer))];
    devs.sort((a, b) => rel.filter(r => r.developer === b).length - rel.filter(r => r.developer === a).length);
    const LW = narrow ? 92 : 128, RH = 24, T = 26, H = T + devs.length * RH + 30;
    const t0 = 2023.4, t1 = 2027.05, X = t => LW + (t - t0) / (t1 - t0) * (W - LW - 12);
    legend(box, Object.keys(SHAPES).map(k => [sw(SHAPES[k], css(ACOL[k])), k]));
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Release timeline by developer" }, box);
    for (let yr = 2024; yr <= 2027; yr++) {
      el("line", { x1: X(yr), x2: X(yr), y1: T - 6, y2: H - 26, class: "gridl" }, svg);
      el("text", { x: X(yr), y: H - 8, "text-anchor": "middle" }, svg, yr);
    }
    devs.forEach((d, i) => {
      const yy = T + i * RH + RH / 2;
      if (i % 2 === 0) el("rect", { x: 0, y: yy - RH / 2, width: W, height: RH, fill: css("--panel"), opacity: 0.6 }, svg);
      el("text", { x: LW - 10, y: yy + 4, "text-anchor": "end", class: "lab", "font-size": narrow ? 11 : 12.5 }, svg, d);
    });
    const seen = {};
    rel.forEach(r => {
      const i = devs.indexOf(r.developer), k = r.developer + r.date; seen[k] = (seen[k] || 0) + 1;
      const yy = T + i * RH + RH / 2 + (seen[k] - 1) * 5 - (seen[k] > 1 ? 2 : 0), xx = X(ym(r.date));
      const g = el("g", {}, svg);
      shape(g, SHAPES[r.arch], xx, yy, 11, css(ACOL[r.arch]), css("--surface"));
      el("circle", { cx: xx, cy: yy, r: 11, fill: "transparent" }, g);
      hover(g, `<b>${esc(r.model)}</b>${newTag(r)}<br>${esc(r.developer)} · ${esc(r.date)}<br>${esc(r.arch)}`);
    });
  }

  // ---- distillation tree
  function lineage(box) {
    const { teachers, students } = D.lineage, W = box.clientWidth, narrow = W < 640;
    const st = [...students].sort((a, b) => a.date.localeCompare(b.date));
    const RH = 24, H = Math.max(teachers.length, st.length) * RH + 20;
    const XT = narrow ? W * 0.42 : W * 0.36, XS = narrow ? W * 0.58 : W * 0.6;
    const ty = {}, tg = (H - 20 - teachers.length * RH) / 2;
    teachers.forEach((t, i) => ty[t.id] = 10 + tg + i * RH + RH / 2);
    const MC = { "traces or synthetic data": ["--c2", null], "logit distillation": ["--c1", null], "pruning + distillation": ["--c3", "5 3"] };
    legend(box, [[sw("line", css("--c2")), "traces or synthetic data"], [sw("line", css("--c1")), "logit distillation"],
      [sw("dash", css("--c3")), "pruning + distillation"], ['<b style="font-weight:700">Bold</b>&nbsp;', "teacher with open weights"]]);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Teacher to student distillation" }, box);
    const edges = [], nodes = { t: {}, s: [] };
    st.forEach((s, i) => {
      const yy = 10 + i * RH + RH / 2;
      s.teachers.forEach(e => {
        const [c, dash] = MC[e.method], y0 = ty[e.id];
        const p = el("path", { d: `M${XT + 6},${y0} C${(XT + XS) / 2},${y0} ${(XT + XS) / 2},${yy} ${XS - 6},${yy}`, fill: "none", stroke: css(c), "stroke-width": 1.8, "stroke-dasharray": dash, opacity: 0.85 }, svg);
        edges.push({ p, t: e.id, s: i });
      });
    });
    function focus(pred) { edges.forEach(e => e.p.setAttribute("opacity", pred(e) ? 1 : 0.12)); }
    function reset() { edges.forEach(e => e.p.setAttribute("opacity", 0.85)); }
    teachers.forEach(t => {
      const g = el("g", {}, svg), yy = ty[t.id];
      el("circle", { cx: XT, cy: yy, r: 4.5, fill: css("--text") }, g);
      el("text", { x: XT - 10, y: yy + 4, "text-anchor": "end", class: "lab", "font-size": narrow ? 10.5 : 12.5, "font-weight": t.open_weights ? 700 : 400 }, g, t.label);
      el("rect", { x: 0, y: yy - RH / 2, width: XT + 8, height: RH, fill: "transparent" }, g);
      const n = st.filter(s => s.teachers.some(e => e.id === t.id)).length;
      hover(g, `<b>${esc(t.label)}</b><br>${t.open_weights ? "open weights" : "closed"} · teacher of ${n} student${n > 1 ? "s" : ""}`);
      g.addEventListener("mouseenter", () => focus(e => e.t === t.id)); g.addEventListener("mouseleave", reset);
    });
    st.forEach((s, i) => {
      const g = el("g", {}, svg), yy = 10 + i * RH + RH / 2;
      el("circle", { cx: XS, cy: yy, r: 4.5, fill: css("--text") }, g);
      el("text", { x: XS + 10, y: yy + 4, class: "lab", "font-size": narrow ? 10.5 : 12.5 }, g, s.label + (narrow ? "" : "  ")).appendChild(el("tspan", { fill: css("--muted"), "font-size": 11.5 }, null, narrow ? "" : s.date));
      el("rect", { x: XS - 8, y: yy - RH / 2, width: W - XS + 8, height: RH, fill: "transparent" }, g);
      hover(g, `<b>${esc(s.label)}</b>${newTag(s)}<br>${esc(s.date)}<br>` + s.teachers.map(e => esc((teachers.find(t => t.id === e.id) || {}).label) + " (" + esc(e.method) + ")").join("<br>"));
      g.addEventListener("mouseenter", () => focus(e => e.s === i)); g.addEventListener("mouseleave", reset);
    });
  }

  // ---- atlas
  function atlas(box) {
    const { rows, refs } = D.atlas, W = box.clientWidth, narrow = W < 640;
    const COLS = ["≤2022", "2023", "2024", "2025", "2026"], col = y => Math.max(0, Math.min(4, (y || 2022) - 2022));
    const LW = narrow ? 120 : 250, RW = 34, CW = (W - LW - RW) / 5, PITCH = narrow ? 8 : 11, PER = Math.max(3, Math.floor((CW - 8) / PITCH));
    const cells = rows.map(() => COLS.map(() => []));
    refs.forEach(r => { const i = rows.indexOf(r.area); if (i >= 0) cells[i][col(r.year)].push(r); });
    cells.forEach(rw => rw.forEach(c => c.sort((a, b) => (a.new_in === D.edition) - (b.new_in === D.edition))));
    const heights = cells.map(rw => Math.max(1, ...rw.map(c => Math.ceil(c.length / PER))) * PITCH + 12);
    const H = 24 + heights.reduce((a, b) => a + b, 0) + 6;
    legend(box, [[sw("circle", css("--c1")), "carried over from earlier editions"], [sw("circle", css("--c2")), `added in ${D.edition}`]]);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Cited works by area and year" }, box);
    COLS.forEach((c, j) => el("text", { x: LW + j * CW + CW / 2, y: 14, "text-anchor": "middle", "font-weight": 600 }, svg, c));
    let y = 24;
    rows.forEach((name, i) => {
      if (i % 2 === 0) el("rect", { x: 0, y, width: W, height: heights[i], fill: css("--panel"), opacity: 0.7 }, svg);
      el("text", { x: 4, y: y + heights[i] / 2 + 4, class: "lab", "font-size": narrow ? 10.5 : 12.5 }, svg, name);
      el("text", { x: W - 4, y: y + heights[i] / 2 + 4, "text-anchor": "end" }, svg, cells[i].reduce((a, c) => a + c.length, 0));
      cells[i].forEach((c, j) => c.forEach((r, k) => {
        const cx = LW + j * CW + 6 + (k % PER) * PITCH + PITCH / 2, cy = y + 6 + Math.floor(k / PER) * PITCH + PITCH / 2;
        const d = el("circle", { cx, cy, r: PITCH * 0.36, fill: css(r.new_in === D.edition ? "--c2" : "--c1") }, svg);
        hover(d, `<b>${esc(r.title)}</b>${newTag(r)}<br>${r.year || ""} · ${esc(r.area)}`);
      }));
      y += heights[i];
    });
    for (let j = 1; j < 5; j++) el("line", { x1: LW + j * CW, x2: LW + j * CW, y1: 20, y2: y, class: "gridl" }, svg);
  }

  const FIG = { punch, timeline, lineage, atlas };
  function render(box) { box.innerHTML = ""; FIG[box.dataset.fig](box); }
  const boxes = document.querySelectorAll(".fig[data-fig]");
  boxes.forEach(render);
  let w = innerWidth, t;
  addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => { if (innerWidth !== w) { w = innerWidth; boxes.forEach(render); } }, 150); });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => boxes.forEach(render));

  // ---------------------------------------------------------------- Punch Index claim cards
  const cbox = document.querySelector(".claims");
  if (cbox) {
    const cards = Array.from(cbox.querySelectorAll(".claim")), f = document.querySelector(".claimfilters");
    const q = f.querySelector("[data-csearch]"), per = f.querySelector("[data-cf=period]"), kn = f.querySelector("[data-cf=known]"), su = f.querySelector("[data-cf=support]"),
      nw = f.querySelector("[data-cnew]"), cnt = f.querySelector(".count"), txt = cards.map(c => c.textContent.toLowerCase());
    const apply = () => {
      const s = q.value.toLowerCase().trim(); let n = 0;
      cards.forEach((c, i) => {
        const ok = (!s || txt[i].includes(s)) && (!per.value || c.dataset.period === per.value) && (!kn.value || c.dataset.known === kn.value) && (!su.value || c.dataset.support === su.value) && (!nw.checked || c.dataset.new === "1");
        c.hidden = !ok; n += ok;
      });
      cnt.textContent = `${n} of ${cards.length} claims`;
    };
    [q, per, kn, su, nw].forEach(x => x.addEventListener("input", apply)); apply();
    const flash = () => {
      const id = decodeURIComponent(location.hash.slice(1)), c = id && document.getElementById(id);
      if (!c || !c.classList.contains("claim")) return;
      if (c.hidden) { q.value = ""; per.value = ""; kn.value = ""; su.value = ""; nw.checked = false; apply(); }
      c.scrollIntoView({ block: "center", behavior: "smooth" });
      c.classList.remove("flash"); void c.offsetWidth; c.classList.add("flash");
    };
    addEventListener("hashchange", flash); setTimeout(flash, 60);
  }
})();
