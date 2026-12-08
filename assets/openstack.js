/* Section "Can test-time scaling make a small open model competitive with frontier generators?" (paper Sec. 4.7).
   Data: assets/openstack/data.js (window.OPENSTACK, built by build_openstack.py from the paper's figure data) and one script per
   search trace, assets/openstack/cases/<pid>.js, loaded on demand. */
(function () {
  "use strict";
  var D = window.OPENSTACK;
  if (!D || !document.getElementById("open-stack")) return;
  var NS = "http://www.w3.org/2000/svg";
  var W = 720, H = 430;
  var COL = { ours: "#e5482f", gpt: "#1e6bb8", nb: "#a03e8a", one: "#8a8f98", rep: "#9aa0a8", grid: "#eef1f4", axis: "#c9d1d9",
              parallel: "#2f70c0", stepwise: "#d8aa55", refine: "#2a9d6f", hybrid: "#8f3dbf" };
  var NAME = { B1: "1 image (no search)", flare: "GPT-Image-2.6 (flare)", nb2: "Nano Banana 2", nbp: "Nano Banana Pro" };
  var BENCH = { ge2: "GenEval2", cb: "T2I-CoReBench" };
  var SHORT = { "C-MI": "Multi-instance", "C-MA": "Multi-attribute", "C-MR": "Multi-relation", "C-TR": "Text rendering",
                "R-LR": "Logical", "R-BR": "Behavioral", "R-HR": "Hypothetical", "R-PR": "Procedural",
                "R-GR": "Generalization", "R-AR": "Analogical", "R-CR": "Commonsense", "R-RR": "Reconstructive" };
  var state = { bench: "ge2", view: "cost", hidden: {} };

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function el(name, attrs, parent, text) {
    var n = document.createElementNS(NS, name);
    for (var k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function usd(v) { return "$" + (v < 0.01 ? v.toFixed(4) : v.toFixed(3)); }
  function sg(v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1); }
  function ci(p) { return p ? '<span class="nw">' + sg(p[0]) + " [" + sg(p[1]) + ", " + sg(p[2]) + "]</span>" : ""; }
  // structured tooltip: title, muted subtitle, label/value rows, muted footer (2026-12-08: cleaner hovers)
  function TT(title, sub, rows, foot) {
    return '<div class="tt-h">' + title + "</div>" + (sub ? '<div class="tt-sub">' + sub + "</div>" : "") +
      (rows && rows.length ? '<div class="tt-rows">' + rows.map(function (q) {
        return '<span class="tt-m' + (q[3] ? " tt-ours" : "") + '">' + (q[2] ? '<i style="background:' + q[2] + '"></i>' : "") + q[0] + '</span><span class="tt-v">' + q[1] + "</span>";
      }).join("") + "</div>" : "") + (foot ? '<div class="tt-foot">' + foot + "</div>" : "");
  }
  function metric() { return state.bench === "ge2" ? "Soft-TIFA GM" : "Score"; }

  /* ---------- tooltip ---------- */
  function tip(html, x, y) {
    var t = $("os-tip"), s = $("os-chart").getBoundingClientRect().width / W;
    t.innerHTML = html; t.style.left = x * s + "px"; t.style.top = y * s + "px"; t.hidden = false;
  }
  function untip() { $("os-tip").hidden = true; }
  function hover(node, html, x, y) {
    node.addEventListener("mouseenter", function () { tip(html, x, y); });
    node.addEventListener("mouseleave", untip);
    node.addEventListener("click", function () { tip(html, x, y); });
  }

  /* ---------- legend ---------- */
  function legend(items) {
    var L = $("os-legend"); L.innerHTML = "";
    items.forEach(function (it) {
      var b = document.createElement("button");
      b.type = "button"; if (state.hidden[it.key]) b.className = "off";
      b.innerHTML = '<i style="background:' + it.color + (it.dash ? ';background:repeating-linear-gradient(90deg,' + it.color + ' 0 5px,transparent 5px 8px)' : "") + '"></i>' + esc(it.label);
      b.setAttribute("aria-pressed", state.hidden[it.key] ? "false" : "true");
      b.addEventListener("click", function () { state.hidden[it.key] = !state.hidden[it.key]; draw(); });
      L.appendChild(b);
    });
  }

  function axes(svg, m, xt, yt, X, Y, xl, yl) {
    var g = el("g", { class: "grid" }, svg), a = el("g", { class: "ax" }, svg);
    yt.forEach(function (v) {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, g);
      el("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, a, v.label || v);
    });
    xt.forEach(function (t) {
      el("line", { x1: X(t.v), x2: X(t.v), y1: H - m.b, y2: H - m.b + 5 }, a);
      el("text", { x: X(t.v), y: H - m.b + 19, "text-anchor": "middle" }, a, t.label);
    });
    el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }, a);
    el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, a, xl);
    el("text", { x: 14, y: (m.t + H - m.b) / 2, "text-anchor": "middle", transform: "rotate(-90 14 " + (m.t + H - m.b) / 2 + ")" }, a, yl);
  }

  /* ---------- view 1: score vs cost ---------- */
  function drawCost(svg) {
    var b = state.bench, d = D.charts[b], s = d.score, c = d.cost;
    var m = { l: 58, r: 22, t: 16, b: 48 };
    var lo = b === "ge2" ? 55 : 76, hi = b === "ge2" ? 87 : 90, step = b === "ge2" ? 5 : 2;
    var x0 = Math.log10(0.0011), x1 = Math.log10(0.2);
    function X(v) { return m.l + (Math.log10(v) - x0) / (x1 - x0) * (W - m.l - m.r); }
    function Y(v) { return H - m.b - (v - lo) / (hi - lo) * (H - m.t - m.b); }
    var yt = []; for (var v = Math.ceil(lo / step) * step; v <= hi; v += step) yt.push(v);
    axes(svg, m, [0.002, 0.005, 0.01, 0.02, 0.05, 0.1].map(function (v) { return { v: v, label: "$" + v }; }), yt, X, Y,
         "Cost per prompt (USD, log scale)", metric());
    var vs = b === "ge2" ? [["flare", "GPT-Image-2.6 (flare)"]] : [["nb2", "Nano Banana 2"], ["nbp", "Nano Banana Pro"], ["flare", "GPT-Image-2.6 (flare)"]];

    // reported scores of models we did not run (Nano Banana 2 / Pro on CoReBench are our own runs, drawn as points)
    if (!state.hidden.rep) {
      var used = [];
      Object.keys(d.reported).filter(function (k) { return !(b === "cb" && /^Nano Banana/.test(k)); })
        .sort(function (p, q) { return d.reported[q] - d.reported[p]; }).forEach(function (k) {
          var val = d.reported[k]; if (val < lo || val > hi) return;
          var y = Y(val), ly = y - 4;
          used.forEach(function (u) { if (Math.abs(u - ly) < 12) ly = u + 12; }); used.push(ly);
          el("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, stroke: COL.rep, "stroke-width": 1, "stroke-dasharray": "4 3" }, svg);
          el("text", { x: m.l + 6, y: ly, class: "lbl muted" }, svg, k + " (reported) " + val.toFixed(1));
          var h = el("rect", { x: m.l, y: y - 5, width: W - m.l - m.r, height: 10, class: "hit" }, svg);
          hover(h, TT(esc(k), "reported score; not run by us, cost unknown", [[metric(), val.toFixed(1)]]), m.l + 120, y);
        });
    }
    // edge marker for points below the axis
    function edge(x, val, label, color, filled, html) {
      el("path", { d: "M" + (x - 5) + "," + (H - m.b - 9) + " L" + (x + 5) + "," + (H - m.b - 9) + " L" + x + "," + (H - m.b - 1) + " Z",
                   fill: filled ? color : "#fff", stroke: color, "stroke-width": 1.5 }, svg);
      el("text", { x: x + 8, y: H - m.b - 4, class: "lbl muted" }, svg, label + ": " + val.toFixed(1));
      hover(el("circle", { cx: x, cy: H - m.b - 6, r: 12, class: "hit" }, svg), html, x, H - m.b - 10);
    }
    // single strategies at B=16 on the balanced 240-prompt subset (hollow, like the paper)
    if (!state.hidden.abl) {
      var A = d.ablation, hyb = A.arms["P-SS-IR"].score;
      [["P", "P only"], ["IR", "IR only"], ["P-RW", "Reprompt + P"]].forEach(function (p) {
        var r = A.arms[p[0]]; if (!r) return;
        var x = X(r.cost);
        var html = TT(p[1] + ", B=16", A.n + "-prompt subset" + (r.desc ? " · " + r.desc : ""),
                      [[p[1], r.score.toFixed(1), COL.ours], ["P-SS-IR", hyb.toFixed(1), COL.ours, true], ["Cost per prompt", usd(r.cost)]]);
        if (r.score < lo) { edge(x, r.score, p[1], COL.ours, false, html); return; }
        var y = Y(r.score);
        if (p[0] === "P") el("path", { d: "M" + (x - 5) + "," + (y - 4) + " L" + (x + 5) + "," + (y - 4) + " L" + x + "," + (y + 5) + " Z", fill: "#fff", stroke: COL.ours, "stroke-width": 1.5 }, svg);
        else if (p[0] === "P-RW") el("path", { d: "M" + x + "," + (y - 6) + " L" + (x + 6) + "," + y + " L" + x + "," + (y + 6) + " L" + (x - 6) + "," + y + " Z", fill: "#fff", stroke: COL.ours, "stroke-width": 1.5 }, svg);
        else el("circle", { cx: x, cy: y, r: 4.5, fill: "#fff", stroke: COL.ours, "stroke-width": 1.5 }, svg);
        if (p[0] === "P-RW") el("text", { x: x - 9, y: y + 4, class: "lbl muted", "text-anchor": "end" }, svg, p[1]);
        else el("text", { x: x + 8, y: y + 4, class: "lbl muted" }, svg, p[1]);
        hover(el("circle", { cx: x, cy: y, r: 12, class: "hit" }, svg), html, x, y);
      });
    }
    // ours
    var bud = ["B8", "B16", "B24", "B32"].filter(function (k) { return s[k] !== undefined; });
    if (!state.hidden.ours) {
      el("path", { d: bud.map(function (k, i) { return (i ? "L" : "M") + X(c[k]) + "," + Y(s[k]); }).join(" "), fill: "none", stroke: COL.ours, "stroke-width": 2.4 }, svg);
      bud.forEach(function (k) {
        var x = X(c[k]), y = Y(s[k]);
        el("circle", { cx: x, cy: y, r: 5, fill: COL.ours, stroke: "#fff", "stroke-width": 1.5 }, svg);
        el("text", { x: x - 8, y: y - 9, class: "lbl", "text-anchor": "end" }, svg, "B=" + k.slice(1));
        var html = TT("Ours, B=" + k.slice(1), "Qwen-Image-2.1-Turbo + P-SS-IR", [[metric(), s[k].toFixed(1), COL.ours, true], ["Cost per prompt", usd(c[k])]]);
        hover(el("circle", { cx: x, cy: y, r: 13, class: "hit" }, svg), html, x, y);
      });
    }
    if (!state.hidden.one) edge(X(c.B1), s.B1, "1 image", COL.one, true, TT("1 image, no search", "one Qwen-Image-2.1-Turbo image", [[metric(), s.B1.toFixed(1), COL.one], ["Cost per prompt", usd(c.B1)]]));
    // measured proprietary generators
    function square(key, color, filled, label, extra, below) {
      if (state.hidden[key] || s[key] === undefined) return;
      var x = X(c[key]), y = Y(s[key]);
      el("rect", { x: x - 5, y: y - 5, width: 10, height: 10, fill: filled ? color : "#fff", stroke: color, "stroke-width": 1.8 }, svg);
      el("text", { x: x, y: below ? y + 21 : y - 11, "text-anchor": "middle", class: "lbl", fill: color }, svg, label);
      hover(el("circle", { cx: x, cy: y, r: 13, class: "hit" }, svg), TT(label, extra, [[metric(), s[key].toFixed(1), color, true], ["Cost per prompt", usd(c[key])]]), x, y);
    }
    square("flare", COL.gpt, false, "GPT-Image-2.6 (flare)", "default quality; cost = our measured API charge" +
           (b === "cb" ? "; " + d.flare_n.toLocaleString() + " prompts answered (safety filter refused the rest)" : ""), b === "ge2");
    if (b === "cb") {
      square("nb2", COL.nb, false, "Nano Banana 2", "released images; cost = list price of a 1K image", true);
      square("nbp", COL.nb, true, "Nano Banana Pro", "released images; cost = list price of a 1K image");
    }
    var items = [{ key: "ours", label: "Qwen-Image-2.1-Turbo + P-SS-IR (ours)", color: COL.ours }, { key: "one", label: "1 image, no search", color: COL.one },
                 { key: "flare", label: "GPT-Image-2.6 (flare)", color: COL.gpt }];
    if (b === "cb") items.push({ key: "nb2", label: "Nano Banana 2 (hollow)", color: COL.nb }, { key: "nbp", label: "Nano Banana Pro (filled)", color: COL.nb });
    items.push({ key: "abl", label: (d.ablation.arms["P-RW"] ? "P only / IR only / reprompt + P" : "P only / IR only") + ", B=16 (240-prompt subset)", color: "#f3b2a6" }, { key: "rep", label: "reported, not run by us", color: COL.rep, dash: true });
    legend(items);
    $("os-note").innerHTML = b === "ge2"
      ? "All 800 GenEval2 prompts (official Soft-TIFA GM with Qwen3-VL-8B). Ours at B=24 scores 82.5 vs. 80.2 for GPT-Image-2.6 (flare), at 35% lower cost per prompt. Cost for our stack is rented A6000 time at $0.65 per GPU-hour; for GPT-Image-2.6 it is our measured API charge."
      : "All 1,080 T2I-CoReBench prompts (official checklist evaluation with Qwen3.5-9B). Ours at B=16 scores 87.9 vs. 88.2 for Nano Banana 2 and Pro (42% and 71% lower cost) and 82.3 for GPT-Image-2.6 (flare). Nano Banana cost is the list price of a 1K image.";
  }

  /* ---------- view 2a: GenEval2 by number of atoms ---------- */
  function drawAtoms(svg) {
    var d = D.charts.ge2.by_atoms, atoms = Object.keys(d).map(Number).sort(function (a, b) { return a - b; });
    var m = { l: 58, r: 158, t: 16, b: 48 };
    function X(a) { return m.l + (a - atoms[0]) / (atoms[atoms.length - 1] - atoms[0]) * (W - m.l - m.r); }
    function Y(v) { return H - m.b - v / 100 * (H - m.t - m.b); }
    axes(svg, m, atoms.map(function (a) { return { v: a, label: a }; }), [0, 20, 40, 60, 80, 100], X, Y, "Atoms per prompt (objects, attributes, relations, counts)", "Soft-TIFA GM");
    var series = [{ key: "B1", label: "1 image", color: COL.one, dash: "4 3" }, { key: "B8", label: "Ours B=8", color: "#f4b1a4" },
                  { key: "B16", label: "Ours B=16", color: "#ee8572" }, { key: "B24", label: "Ours B=24", color: COL.ours },
                  { key: "flare", label: "GPT-Image-2.6 (flare)", color: COL.gpt }];
    var ends = [];
    series.forEach(function (se) {
      if (state.hidden["a_" + se.key]) return;
      el("path", { d: atoms.map(function (a, i) { return (i ? "L" : "M") + X(a) + "," + Y(d[a][se.key]); }).join(" "), fill: "none", stroke: se.color,
                   "stroke-width": se.key === "B24" || se.key === "flare" ? 2.6 : 2, "stroke-dasharray": se.dash || null }, svg);
      atoms.forEach(function (a) { el("circle", { cx: X(a), cy: Y(d[a][se.key]), r: 3.2, fill: se.color }, svg); });
      ends.push({ y: Y(d[atoms[atoms.length - 1]][se.key]) + 4, se: se });
    });
    ends.sort(function (p, q) { return p.y - q.y; });
    ends.forEach(function (e, i) { if (i && e.y < ends[i - 1].y + 14) e.y = ends[i - 1].y + 14;
      el("text", { x: W - m.r + 8, y: e.y, class: "lbl", fill: e.se.color }, svg, e.se.label); });
    atoms.forEach(function (a) {
      var r = d[a], html = TT(a + " atoms", r.n + " prompts", series.map(function (se) { return [se.label, r[se.key].toFixed(1), se.color, se.key === "B24"]; }));
      var cx = X(a), half = (X(atoms[1]) - X(atoms[0])) / 2;
      hover(el("rect", { x: cx - half, y: m.t, width: 2 * half, height: H - m.t - m.b, class: "row-hit" }, svg), html, cx, Y(Math.max(r.B24, r.flare)));
    });
    legend(series.map(function (se) { return { key: "a_" + se.key, label: se.label, color: se.color, dash: !!se.dash }; }));
    $("os-note").innerHTML = "GenEval2 has 100 prompts per atom count. One Turbo image falls apart as prompts grow (27.0 at 3 atoms, 2.2 at 8), while the search keeps most of it: ours at B=24 scores above GPT-Image-2.6 (flare) at every prompt size, by 0.1 to 5.4 points. Hover a column for all values.";
  }

  /* ---------- view 2b: T2I-CoReBench per category ---------- */
  function drawDims(svg) {
    var d = D.charts.cb.dims, keys = Object.keys(d).sort(function (a, b) { return (d[b].B16 - d[b].nb2) - (d[a].B16 - d[a].nb2); });
    var m = { l: 126, r: 22, t: 12, b: 48 }, x0 = 60, x1 = 100, rh = (H - m.t - m.b) / keys.length;
    function X(v) { return m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r); }
    var g = el("g", { class: "grid" }, svg), a = el("g", { class: "ax" }, svg);
    [60, 70, 80, 90, 100].forEach(function (v) {
      el("line", { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b }, g);
      el("text", { x: X(v), y: H - m.b + 19, "text-anchor": "middle" }, a, v);
    });
    el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, a, "Score (official checklist evaluation, Qwen3.5-9B)");
    var series = [{ key: "nbp", label: "Nano Banana Pro", color: COL.nb, shape: "sq", fill: true }, { key: "nb2", label: "Nano Banana 2", color: COL.nb, shape: "sq" },
                  { key: "flare", label: "GPT-Image-2.6 (flare)", color: COL.gpt, shape: "sq" }, { key: "B16", label: "Ours B=16", color: COL.ours, shape: "dot" }];
    keys.forEach(function (k, i) {
      var r = d[k], y = m.t + rh * (i + 0.5), win = r.B16 > r.nb2;
      if (win) el("rect", { x: m.l, y: y - rh / 2, width: W - m.l - m.r, height: rh, fill: "#fdeeea" }, svg);
      el("text", { x: m.l - 8, y: y + 4, "text-anchor": "end", class: "lbl" + (win ? " bold" : "") }, svg, SHORT[k] || r.name);
      var vals = series.filter(function (se) { return !state.hidden["d_" + se.key] && r[se.key] !== undefined; }).map(function (se) { return r[se.key]; });
      if (vals.length > 1) el("line", { x1: X(Math.max(x0, Math.min.apply(null, vals))), x2: X(Math.max.apply(null, vals)), y1: y, y2: y, stroke: "#c9ccd2", "stroke-width": 1 }, svg);
      series.forEach(function (se) {
        if (state.hidden["d_" + se.key]) return;
        var v = r[se.key];
        if (v === undefined) return;
        if (v < x0) {
          el("path", { d: "M" + (X(x0) + 1) + "," + y + " L" + (X(x0) + 9) + "," + (y - 5) + " L" + (X(x0) + 9) + "," + (y + 5) + " Z", fill: "#fff", stroke: se.color, "stroke-width": 1.4 }, svg);
          el("text", { x: X(x0) + 12, y: y + 4, class: "lbl muted" }, svg, v.toFixed(0));
          return;
        }
        if (se.shape === "dot") el("circle", { cx: X(v), cy: y, r: 5, fill: se.color, stroke: "#fff", "stroke-width": 1.2 }, svg);
        else el("rect", { x: X(v) - 4.5, y: y - 4.5, width: 9, height: 9, fill: se.fill ? se.color : "#fff", stroke: se.color, "stroke-width": 1.5 }, svg);
      });
      var rows = [["Ours B=16", r.B16.toFixed(1), COL.ours, true], ["Nano Banana 2", r.nb2.toFixed(1), COL.nb], ["Nano Banana Pro", r.nbp.toFixed(1), COL.nb]];
      if (r.flare !== undefined) rows.push(["GPT-Image-2.6 (flare)", r.flare.toFixed(1), COL.gpt]);
      rows.push(["1 image", r.B1.toFixed(1), COL.one]);
      var html = TT(esc(r.name), esc(r.main) + " · " + r.n + " prompts", rows);
      hover(el("rect", { x: 0, y: y - rh / 2, width: W, height: rh, class: "row-hit" }, svg), html, X(Math.max(r.B16, r.nb2)), y - 6);
    });
    legend(series.slice().reverse().map(function (se) { return { key: "d_" + se.key, label: se.label, color: se.color }; }));
    $("os-note").innerHTML = "Each T2I-CoReBench category has 90 prompts. Categories are sorted by ours minus Nano Banana 2; shaded, bold rows are where ours scores higher. Ours leads Nano Banana 2 most on analogical, hypothetical and procedural reasoning, and leads GPT-Image-2.6 (flare) by large margins on logical, reconstructive and hypothetical reasoning; it trails all three on commonsense reasoning.";
  }

  /* ---------- view 3: strategies at B=16 (balanced subsets) ---------- */
  function drawAbl(svg) {
    var A = D.charts[state.bench].ablation, order = ["B1", "P", "P-RW", "SS", "IR", "P-SS", "P-IR", "SS-IR", "P-SS-IR"].filter(function (k) { return A.arms[k]; });
    var lab = { B1: "1 image", P: "P only", "P-RW": "Reprompt + P", SS: "SS only", IR: "IR only", "P-SS": "P-SS", "P-IR": "P-IR", "SS-IR": "SS-IR", "P-SS-IR": "P-SS-IR (ours)" };
    var col = { B1: COL.one, P: COL.parallel, "P-RW": COL.parallel, SS: COL.stepwise, IR: COL.refine, "P-SS": COL.hybrid, "P-IR": COL.hybrid, "SS-IR": COL.hybrid, "P-SS-IR": COL.ours };
    var m = { l: 126, r: 60, t: 12, b: 48 }, rh = (H - m.t - m.b) / order.length;
    function X(v) { return m.l + v / 100 * (W - m.l - m.r); }
    var g = el("g", { class: "grid" }, svg), a = el("g", { class: "ax" }, svg);
    [0, 20, 40, 60, 80, 100].forEach(function (v) {
      el("line", { x1: X(v), x2: X(v), y1: m.t, y2: H - m.b }, g);
      el("text", { x: X(v), y: H - m.b + 19, "text-anchor": "middle" }, a, v);
    });
    el("text", { x: (m.l + W - m.r) / 2, y: H - 6, "text-anchor": "middle" }, a, metric() + ", B=16 image calls, " + A.n + "-prompt balanced subset");
    order.forEach(function (k, i) {
      var r = A.arms[k]; if (!r) return;
      var y = m.t + rh * i + 5, h = rh - 10;
      el("text", { x: m.l - 8, y: y + h / 2 + 4, "text-anchor": "end", class: "lbl" + (k === "P-SS-IR" ? " bold" : "") }, svg, lab[k]);
      el("rect", { x: m.l, y: y, width: Math.max(1, X(r.score) - m.l), height: h, rx: 3, fill: col[k], "fill-opacity": k === "P-RW" ? 0.55 : 1 }, svg);
      el("text", { x: X(r.score) + 6, y: y + h / 2 + 4, class: "lbl" }, svg, r.score.toFixed(1));
      var html = TT(lab[k], (k === "B1" ? "one image" : "B=16") + (r.desc ? " · " + r.desc : ""), [[metric(), r.score.toFixed(1), col[k], k === "P-SS-IR"], ["Cost per prompt", usd(r.cost)]]);
      hover(el("rect", { x: 0, y: y - 5, width: W, height: rh, class: "row-hit" }, svg), html, X(r.score), y);
    });
    $("os-legend").innerHTML = "";
    $("os-note").innerHTML = "Every strategy with the same open stack and the same budget of 16 image calls, on a balanced subset of " + A.n +
      " prompts. P = parallel sampling, SS = step-by-step construction from Inkling's plan, IR = iterative refinement by Inkling's critic; hyphenated names combine them. Inkling 2 Mini (3.4B active parameters) checks images against its own yes/no checklist written from the prompt; the benchmark's questions and judge are never used in the loop. " +
      (state.bench === "ge2" ? "On GenEval2 the full hybrid is clearly best." : "On T2I-CoReBench refinement does most of the work (IR only 85.4); adding parallel streams gives the best scores (P-IR 87.5, P-SS-IR 87.1, within noise of each other). " +
        (A.arms["P-RW"] ? "Reprompting (Inkling rewrites the prompt once, then parallel sampling) lifts P only from " + A.arms.P.score.toFixed(1) + " to " + A.arms["P-RW"].score.toFixed(1) +
          " at the same cost, but stays " + (-A.arms["P-RW"].vs_hybrid[0]).toFixed(1) + " points below the hybrid. It was run on T2I-CoReBench only." : ""));
  }

  function draw() {
    var svg = $("os-chart"); while (svg.firstChild) svg.removeChild(svg.firstChild);
    untip();
    var label = { cost: "Score vs cost per prompt on " + BENCH[state.bench], break: state.bench === "ge2" ? "GenEval2 score by prompt size" : "T2I-CoReBench score by category",
                  abl: "Strategies at B=16 on " + BENCH[state.bench] };
    svg.setAttribute("aria-label", label[state.view]);
    var bb = document.querySelector('#os-view button[data-v="break"]');
    if (bb) bb.textContent = state.bench === "ge2" ? "By prompt size" : "By category";
    if (state.view === "cost") drawCost(svg);
    else if (state.view === "abl") drawAbl(svg);
    else if (state.bench === "ge2") drawAtoms(svg);
    else drawDims(svg);
  }

  function seg(id, key, after) {
    var host = $(id);
    host.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      state[key] = b.getAttribute("data-v");
      Array.prototype.forEach.call(host.querySelectorAll("button"), function (x) { x.classList.toggle("on", x === b); });
      (after || draw)();
    });
  }

  /* ---------- cost table ---------- */
  function costTable() {
    var t = $("os-gpu"), r = function (b) { var g = D.gpu[b];
      return "<tr><td>" + BENCH[b] + "</td><td>" + g.turbo.toFixed(0) + "</td><td>" + g.planner.toFixed(1) + "</td><td>" + g.verifier.toFixed(1) +
             "</td><td>" + g.critic.toFixed(1) + "</td><td>" + g.checklist.toFixed(0) + "</td><td><b>" + g.total + "</b></td><td>$" + g.usd.toFixed(3) + "</td></tr>"; };
    t.innerHTML = "<thead><tr><th>B=8, one A6000</th><th>Turbo (8 images)</th><th>Planner</th><th>Verifier</th><th>Critic</th><th>Checklist</th><th>Total GPU-s</th><th>Per prompt</th></tr></thead><tbody>" + r("ge2") + r("cb") + "</tbody>";
  }

  /* ---------- search traces ---------- */
  var T = { bench: "cb", group: null, pid: null, sel: null }, CACHE = {};
  window.__osCase = function (c) { CACHE[c.pid] = c; if (T.pid === c.pid) renderCase(c); };
  function meta(pid) { for (var i = 0; i < D.cases.length; i++) if (D.cases[i].pid === pid) return D.cases[i]; }
  function groupOf(pid) { var g = null; D.groups[T.bench].forEach(function (x) { if (x.pids.indexOf(pid) >= 0) g = x.id; }); return g; }
  function tile(pid, i, n) {
    var cols = D.sprite.cols, rows = Math.ceil(n / cols), cx = i % cols, cy = Math.floor(i / cols);
    return 'class="tile-img" style="background-image:url(assets/openstack/sprites/' + pid + '.jpg);background-size:' + cols * 100 + '% auto;background-position:' +
           (cols > 1 ? cx / (cols - 1) * 100 : 0) + "% " + (rows > 1 ? cy / (rows - 1) * 100 : 0) + '%"';
  }
  function chips(hostId, items, cur, onPick) {
    var h = $(hostId); h.innerHTML = "";
    items.forEach(function (it) {
      var b = document.createElement("button"); b.type = "button"; b.className = "os-chip" + (it.id === cur ? " on" : "");
      b.innerHTML = esc(it.label) + (it.sub ? '<span class="os-chip-sub">' + esc(it.sub) + "</span>" : "");
      b.addEventListener("click", function () { onPick(it.id); }); h.appendChild(b);
    });
  }
  function showGroups() {
    chips("os-groups", D.groups[T.bench].map(function (g) { return { id: g.id, label: T.bench === "cb" ? (SHORT[g.id] || g.name) : g.name }; }), T.group,
          function (id) { T.group = id; var g = D.groups[T.bench].filter(function (x) { return x.id === id; })[0]; pick(g.pids[0]); });
  }
  function showCases() {
    var g = D.groups[T.bench].filter(function (x) { return x.id === T.group; })[0];
    chips("os-cases", g.pids.map(function (p) { var mt = meta(p), sc = mt ? mt.scores : {};
      return { id: p, label: mt ? mt.label : p, sub: sc.b1 !== undefined ? "1 image " + Math.round(sc.b1) + " → ours " + Math.round(sc.ours) : "" }; }), T.pid, pick);
  }
  function pick(pid) {
    T.pid = pid; T.group = groupOf(pid); T.sel = null; showGroups(); showCases();
    if (CACHE[pid]) { renderCase(CACHE[pid]); return; }
    $("os-case").innerHTML = '<p class="os-loading">Loading the search trace…</p>';
    var s = document.createElement("script"); s.src = "assets/openstack/cases/" + pid + ".js"; s.async = true;
    s.onerror = function () { $("os-case").innerHTML = '<p class="os-loading">Could not load this trace.</p>'; };
    document.body.appendChild(s);
  }
  function kindLabel(s) {
    if (s.kind === "construction_generate") return "plan step 1";
    if (s.kind === "construction_edit") return "plan step 2";
    return "critic edit";
  }
  function passes(s) { var y = 0; s.answers.forEach(function (a) { if (a === "yes") y++; }); return y; }
  var OURS = "Qwen-Image-2.1-Turbo + P-SS-IR (ours, B=16)";
  function sysName(s) { return s.key === "ours" ? OURS : s.name; }
  function renderCase(c) {
    var n = 16 + c.systems.length, nq = c.questions.length;
    var h = '<div class="os-prompt"><b>Prompt</b>' + esc(c.prompt) + "</div>";
    // the same prompt from three generators; our image opens the full rollout of its search
    var sys = c.systems.filter(function (s) { return s.key === "ours" || s.key === "nb2" || s.key === "flare"; });
    h += '<div class="os-sub">Results<span>score from the benchmark\'s own evaluation, 0–100 · click a score for its checks, our image for the full search rollout</span></div><div class="os-finals">';
    sys.forEach(function (s) {
      var img = '<div ' + tile(c.pid, s.tile, n) + ' role="img" aria-label="' + esc(sysName(s)) + '"></div>';
      if (s.key === "ours") img = '<button type="button" class="os-roll" aria-label="Open the full search rollout of ' + esc(sysName(s)) + '">' + img +
        '<span class="os-roll-hint">Full rollout ›</span></button>';
      // the score opens this image's own checks from the benchmark's judge
      var chk = "";
      if (s.verdicts) {
        var passed = 0, scored = 0, rows = "";
        c.official.forEach(function (q, i) {
          var v = s.verdicts[i], mark;
          if (v === null || v === undefined) mark = '<span class="os-cm">–</span>';
          else {
            var ok = c.verdict_kind === "binary" ? !!v : v >= 0.5; scored++; if (ok) passed++;
            mark = '<span class="os-cm ' + (ok ? "y" : "n") + '">' + (c.verdict_kind === "binary" ? (ok ? "✓" : "✗") : v.toFixed(2)) + "</span>";
          }
          rows += "<li>" + mark + "<span>" + esc(q) + (c.answers_expected ? ' <span class="os-exp">(' + esc(c.answers_expected[i]) + ")</span>" : "") + "</span></li>";
        });
        chk = '<details class="os-fchk"><summary><span class="os-fscore">' + s.score.toFixed(1) + '</span> <span class="os-fcount">' + passed + "/" + scored +
              " checks passed</span></summary><ul>" + rows + "</ul></details>";
      } else chk = '<div class="os-fscore">' + s.score.toFixed(1) + "</div>";
      h += '<div class="os-final' + (s.key === "ours" ? " ours" : "") + '">' + img +
           '<div class="os-fname">' + esc(sysName(s)) + "</div>" + chk + '<div class="os-fnote">' +
           esc(s.key === "ours" ? "kept from 16 images: two streams of a 2-step plan with critic edits" : s.note) + "</div></div>";
    });
    h += "</div>";
    h += '<p class="note">Click a score for that image\'s checks: ' + (c.verdict_kind === "binary" ? "the official judge's yes/no per question" :
         "the Soft-TIFA probability per question (0.5 or more counts as passed)") + "; the judge is not used inside the search.</p>";
    h += '<p class="note">Hand-picked examples where the search finds a fully correct image; they show how it works, not how often.</p>';
    var box = $("os-case"); box.innerHTML = h;
    box.querySelector(".os-roll").addEventListener("click", function () { openOsRollout(c); });
  }
  // full rollout popup (shared with the demo explorer: window.TTSRollout in app.js)
  var ROC = {}, rocWait = {};
  window.__osRollout = function (pid, data) { ROC[pid] = data; (rocWait[pid] || []).forEach(function (f) { f(); }); delete rocWait[pid]; };
  function openOsRollout(c, stream, index) {
    if (!window.TTSRollout) return;
    var ours = c.systems.filter(function (s) { return s.key === "ours"; })[0], n = 16 + c.systems.length;
    window.TTSRollout.loading(OURS.replace(" (ours, B=16)", "") + " · B=16 · full rollout", c.prompt);
    function go() {
      var R = ROC[c.pid];
      if (stream === undefined) { stream = R.kept[0]; index = R.kept[1]; }
      window.TTSRollout.show({
        title: "", prompt: c.prompt, model: R.model, reasoning: R.reasoning, key: "H", plan: R.H.plan, planner_thought: R.H.planner_thought,
        questions: R.H.questions,
        streams: [0, 1].map(function (st) {
          return { calls: R.H.streams[st], kept: R.kept[0] === st ? R.kept[1] : -1,
                   tiles: R.H.streams[st].map(function (x, j) { return { thumb: "<div " + tile(c.pid, st * 8 + j, n) + "></div>" }; }) };
        }),
        finalHtml: "The in-loop verifier keeps the image with the most passed checks among the calls of both streams that ran after every plan step " +
                   "(ties go to the image Inkling is most sure about). Kept image: " + ours.score.toFixed(1) + " on the benchmark's own evaluation."
      }, stream, index);
    }
    if (ROC[c.pid]) { go(); return; }
    if (rocWait[c.pid]) { rocWait[c.pid].push(go); return; }
    rocWait[c.pid] = [go];
    var sc = document.createElement("script"); sc.src = "assets/openstack/rollouts/" + c.pid + ".js?v=202612081";
    sc.onerror = function () { delete rocWait[c.pid]; window.TTSRollout.error("This rollout could not be loaded."); };
    document.head.appendChild(sc);
  }
  function initTraces() {
    seg("os-tbench", "tbench", function () {
      T.bench = document.querySelector("#os-tbench button.on").getAttribute("data-v");
      pick(D.highlights[T.bench][0]);
    });
    pick(D.highlights.cb[0]);
  }

  seg("os-bench", "bench");
  seg("os-view", "view");
  document.getElementById("os-chart").addEventListener("mouseleave", untip);
  costTable();
  draw();
  initTraces();
})();
