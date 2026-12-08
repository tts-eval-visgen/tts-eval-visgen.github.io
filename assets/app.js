(function () {
  "use strict";

  /* ------------------------------------------------------------------ explorer */

  // ConceptMix examples (examples.js) plus T2I-CoReBench / GenEval2 examples of the open-weight setup (examples_more.js)
  var EX = (window.EXAMPLES || []).map(function (e) { e.dataset = e.dataset || "cm"; return e; }).concat(window.EXAMPLES_MORE || []);
  var DS = {
    cm: { budgets: ["4", "16"], judge: "the independent judge",
          note: "" },
    cb: { budgets: ["8", "16"], judge: "the official T2I-CoReBench judge (Qwen3.5-9B)",
          note: "Qwen-Image-2.1-Turbo with Inkling 2 Mini. " +
                "<a href='#open-stack'>How this setup compares with GPT-Image-2.6 (flare) and Nano Banana 2 ›</a>" },
    ge2: { budgets: ["8", "16"], judge: "the official GenEval2 judge (Soft-TIFA, Qwen3-VL-8B; a check passes at probability 0.5 or more)",
          note: "Qwen-Image-2.1-Turbo with Inkling 2 Mini. " +
                "<a href='#open-stack'>How this setup compares with GPT-Image-2.6 (flare) ›</a>" }
  };
  var NAMES = { P: "Parallel sampling", IR: "Iterative refinement", H: "Hybrid (P-SS-IR)" };
  var KIND = { sample: "sample from the prompt", build: "plan step (step-by-step construction)", edit: "edit written by the critic" };
  var TICK_MS = 520, HOLD_MS = 3200;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var state = { ds: "cm", ex: 0, budget: "16", round: 0, playing: false, timer: null, auto: true, lbList: null, lbIndex: 0 };
  var inDs = function () { var out = []; EX.forEach(function (e, i) { if (e.dataset === state.ds) out.push(i); }); return out; };
  var $ = function (id) { return document.getElementById(id); };
  var B = function () { return +state.budget; };
  var cur = function () { return EX[state.ex].budgets[state.budget]; };
  var doneRound = function (key) { return key === "P" ? 1 : key === "IR" ? B() : B() / cur().H.length; };

  function orderedTiles(d, key) {
    if (key !== "H") return d[key].map(function (t, i) { return { tile: t, index: i, stream: null }; });
    var out = [];
    for (var j = 0; j < d.H[0].length; j++) {
      for (var s = 0; s < d.H.length; s++) out.push({ tile: d.H[s][j], index: j, stream: s });
    }
    return out;
  }

  function isKept(d, key, index, stream) {
    if (key === "H") return d.best.H[0] === stream && d.best.H[1] === index;
    return d.best[key] === index;
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }

  function buildTabs() {
    var tabs = $("ex-tabs");
    tabs.innerHTML = "";
    inDs().forEach(function (i, k) {
      var ex = EX[i];
      var b = document.createElement("button");
      b.className = "ex-tab";
      b.setAttribute("role", "tab");
      b.dataset.ex = i;
      var label = ex.title ? escapeHtml(ex.title) :
        escapeHtml(ex.prompt.replace(/^The image shows |^An image depicts |^In the image, /, "").split(" ").slice(0, 5).join(" ")) + "&hellip;";
      b.innerHTML = (k + 1) + ". " + label + "<span class='tag'>" + escapeHtml(ex.tag) + "</span>";
      b.addEventListener("click", function () { state.auto = true; stop(); selectExample(i, true); play(); });
      tabs.appendChild(b);
    });
  }

  function setBudgetButtons() {
    var bs = DS[state.ds].budgets;
    if (bs.indexOf(state.budget) < 0) state.budget = bs[bs.length - 1];
    Array.prototype.forEach.call($("seg-budget").querySelectorAll("button"), function (b, k) {
      b.dataset.v = bs[k]; b.textContent = bs[k] + " calls"; b.classList.toggle("on", bs[k] === state.budget);
    });
  }

  function setDataset(ds) {
    state.ds = ds;
    Array.prototype.forEach.call($("seg-ds").querySelectorAll("button"), function (b) { b.classList.toggle("on", b.dataset.v === ds); });
    setBudgetButtons();
    $("ex-note").innerHTML = DS[ds].note; $("ex-note").hidden = !DS[ds].note;
    buildTabs();
    stop();
    selectExample(inDs()[0], true);
    if (!reduceMotion) { state.auto = true; play(); }
  }

  function tileButton(d, key, t, index, stream) {
    var b = document.createElement("button");
    b.className = "tile " + t.kind;
    b.dataset.round = t.round;
    b.dataset.kept = isKept(d, key, index, stream) ? "1" : "";
    var img = document.createElement("img");
    img.src = t.src;
    img.alt = NAMES[key] + ", call " + t.round;
    img.loading = "lazy";
    b.appendChild(img);
    b.addEventListener("click", function () {
      if (b.classList.contains("pending")) return;
      var list = orderedTiles(d, key);
      var pos = list.findIndex(function (o) { return o.index === index && o.stream === stream; });
      openLightbox(d, key, list, pos);
    });
    return b;
  }

  function subtitles(d) {
    var n = B(), steps = d.plan.length, ns = d.H.length, perStream = n / ns, edits = perStream / steps - 1;
    $("sub-P").textContent = n + " samples in one round; the verifier keeps the best";
    $("sub-IR").textContent = "1 sample, then " + (n - 1) + " critic-guided edits; keep the best";
    $("sub-H").textContent = (ns === 1 ? "1 stream" : ns + " parallel streams") + ": a " + steps + "-step plan, " + edits + (edits === 1 ? " edit" : " edits") +
      (steps === 1 ? " after it" : " after each step");
  }

  function selectExample(i, fromStart) {
    state.ex = i;
    var ex = EX[i], d = cur();
    Array.prototype.forEach.call($("ex-tabs").children, function (b) {
      var on = +b.dataset.ex === i;
      b.classList.toggle("on", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    // long prompts (T2I-CoReBench) show 3 lines; a toggle reveals the rest
    var ep = $("ex-prompt"); ep.textContent = "“" + ex.prompt + "”"; ep.classList.add("clamp"); ep.classList.remove("open");
    var more = $("ex-prompt-more");
    if (!more) {
      more = document.createElement("button"); more.type = "button"; more.id = "ex-prompt-more"; more.className = "ex-prompt-more";
      ep.insertAdjacentElement("afterend", more);
      more.addEventListener("click", function () {
        var open = ep.classList.toggle("open"); more.textContent = open ? "show less" : "show full prompt";
      });
    }
    more.textContent = "show full prompt";
    more.hidden = ep.scrollHeight <= ep.clientHeight + 2;
    ["P", "IR"].forEach(function (key) {
      var box = $("tiles-" + key);
      box.innerHTML = "";
      d[key].forEach(function (t, j) { box.appendChild(tileButton(d, key, t, j, null)); });
    });
    var hb = $("tiles-H");
    hb.innerHTML = "";
    d.H.forEach(function (stream, s) {
      var lab = document.createElement("div");
      lab.className = "stream-label";
      lab.textContent = "stream " + (s + 1);
      hb.appendChild(lab);
      stream.forEach(function (t, j) { hb.appendChild(tileButton(d, "H", t, j, s)); });
    });
    subtitles(d);
    $("round").max = B();
    buildChecks(d);
    setRound(fromStart ? 0 : B(), false);
  }

  function setRound(r, animate) {
    var n = B();
    state.round = Math.max(0, Math.min(n, r));
    var d = cur();
    $("round").value = state.round;
    $("round-label").textContent = "round " + state.round + " of " + n;
    ["P", "IR", "H"].forEach(function (key) {
      var tiles = $("tiles-" + key).querySelectorAll(".tile");
      var used = 0, dr = doneRound(key);
      Array.prototype.forEach.call(tiles, function (b) {
        var tr = +b.dataset.round;
        var shown = tr <= state.round;
        if (shown) used++;
        b.classList.toggle("pending", !shown);
        b.classList.toggle("new", animate && tr === state.round);
        b.classList.toggle("kept", state.round >= dr && b.dataset.kept === "1");
        b.disabled = !shown;
      });
      var done = state.round >= dr;
      $("status-" + key).innerHTML = done
        ? "<b>done after " + dr + (dr === 1 ? " round" : " rounds") + "</b> &middot; " + n + " of " + n + " image calls"
        : "image calls " + used + " of " + n;
      renderOutput(d, key, done);
    });
    updateChecks();
  }

  function renderOutput(d, key, done) {
    var box = $("out-" + key);
    if (!done) {
      box.innerHTML = "<span class='waiting'>" + (state.round === 0 ? "waiting to start" : "running&hellip;") + "</span>";
      return;
    }
    var f = d.finals[key];
    if (!f.judge) {
      box.innerHTML = "<img alt='Image kept by " + NAMES[key] + "' src='" + f.src + "'><div><div class='verdict'>judge pending</div>" +
        "<div class='small'>this image is still being scored</div></div>";
      box.querySelector("img").addEventListener("click", function () { openFinal(d, key); });
      return;
    }
    var ok = f.judge[0] === f.judge[1];
    box.innerHTML = "<img alt='Image kept by " + NAMES[key] + "' src='" + f.src + "'>" +
      "<div><button type='button' class='verdict vbtn " + (ok ? "ok" : "bad") + "' aria-label='Show the judge checks of " + NAMES[key] + "'>" + (ok ? "✓ " : "✗ ") + "judge " + f.judge[0] + "/" + f.judge[1] + " <span class='vshow'>show ›</span></button>" +
      "<div class='small'>" + (ok ? "passes every check" : "fails " + (f.judge[1] - f.judge[0]) + " of " + f.judge[1] + " checks") + "</div></div>";
    box.querySelector("img").addEventListener("click", function () { openFinal(d, key); });
    box.querySelector(".vbtn").addEventListener("click", function () { showChecks(key); });
  }
  // open the judge-check table and highlight one strategy's column
  function showChecks(key) {
    var det = $("checks").closest("details"), th = $("checks").querySelector("th.hl");
    if (det && det.open && th && th.dataset.key === key) { det.open = false; return; }  // same badge again: close
    if (det) det.open = true;
    Array.prototype.forEach.call($("checks").querySelectorAll("th[data-key], td[data-key]"), function (c) {
      c.classList.toggle("hl", c.dataset.key === key);
    });
    $("checks").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "nearest" });
  }

  function buildChecks(d) {
    var html = "<table><caption>Budget " + B() + " &middot; questions answered by " + DS[state.ds].judge + "</caption><thead><tr><th>Question</th>" +
      "<th data-key='P'>Parallel</th><th data-key='IR'>Refinement</th><th data-key='H'>Hybrid</th></tr></thead><tbody>";
    d.questions.forEach(function (q, i) {
      html += "<tr><td>" + escapeHtml(q) + "</td>";
      ["P", "IR", "H"].forEach(function (key) {
        var v = d.answers[key][i];
        html += "<td data-key='" + key + "' data-v='" + (v === null || v === undefined ? "" : v) + "'></td>";
      });
      html += "</tr>";
    });
    $("checks").innerHTML = html + "</tbody></table>";
  }

  function updateChecks() {
    Array.prototype.forEach.call($("checks").querySelectorAll("tbody td[data-key]"), function (td) {
      var done = state.round >= doneRound(td.dataset.key);
      var yes = td.dataset.v === "1", pending = td.dataset.v === "";
      var hl = td.classList.contains("hl");
      td.className = done && !pending ? (yes ? "y" : "n") : "hidden-cell"; if (hl) td.classList.add("hl");
      td.textContent = done ? (pending ? "–" : yes ? "✓" : "✗") : "·";
    });
  }

  /* playback */
  function stop() {
    state.playing = false;
    clearTimeout(state.timer);
    $("play").innerHTML = "&#9654;";
    $("play").setAttribute("aria-label", "Play");
  }

  function play() {
    if (state.round >= B()) setRound(0, false);
    state.playing = true;
    $("play").innerHTML = "&#10074;&#10074;";
    $("play").setAttribute("aria-label", "Pause");
    schedule(TICK_MS);
  }

  function schedule(ms) {
    clearTimeout(state.timer);
    state.timer = setTimeout(tick, ms);
  }

  function tick() {
    if (!state.playing) return;
    if (state.round < B()) {
      setRound(state.round + 1, true);
      schedule(state.round >= B() ? HOLD_MS : TICK_MS * (B() === 4 ? 2 : 1));
    } else if (state.auto) {
      var ids = inDs(), k = ids.indexOf(state.ex);
      selectExample(ids[(k + 1) % ids.length], true);
      schedule(TICK_MS * 2);
    } else {
      stop();
    }
  }

  function userAction() { state.auto = false; }

  function initControls() {
    $("play").addEventListener("click", function () { if (state.playing) { userAction(); stop(); } else { state.auto = true; play(); } });
    $("step-back").addEventListener("click", function () { userAction(); stop(); setRound(state.round - 1, false); });
    $("step-fwd").addEventListener("click", function () { userAction(); stop(); setRound(state.round + 1, true); });
    $("round").addEventListener("input", function (e) { userAction(); stop(); setRound(+e.target.value, false); });
    Array.prototype.forEach.call($("seg-ds").querySelectorAll("button"), function (b) {
      if (!EX.some(function (e) { return e.dataset === b.dataset.v; })) b.hidden = true;
      b.addEventListener("click", function () { if (b.dataset.v !== state.ds) setDataset(b.dataset.v); });
    });
    Array.prototype.forEach.call($("seg-budget").querySelectorAll("button"), function (b) {
      b.addEventListener("click", function () {
        Array.prototype.forEach.call($("seg-budget").querySelectorAll("button"), function (o) { o.classList.toggle("on", o === b); });
        state.budget = b.dataset.v;
        stop();
        selectExample(state.ex, true);
        if (!reduceMotion) { state.auto = true; play(); }
      });
    });
  }

  /* lightbox */
  function openLightbox(d, key, list, pos) {
    state.lbList = { d: d, key: key, list: list };
    state.lbIndex = pos;
    showLightboxItem();
    $("lightbox").hidden = false;
    $("lb-close").focus();
  }

  function showLightboxItem() {
    var L = state.lbList, o = L.list[state.lbIndex], t = o.tile, n = B();
    $("lb-img").src = t.src;
    $("lb-img").alt = NAMES[L.key] + ", call " + t.round;
    var where = L.key === "H" ? "stream " + (o.stream + 1) + ", call " + (o.index + 1) + " of " + n / L.d.H.length :
      L.key === "P" ? "sample " + (o.index + 1) + " of " + n : "call " + (o.index + 1) + " of " + n;
    $("lb-title").textContent = NAMES[L.key] + " · " + where;
    var meta = KIND[t.kind] + " · round " + t.round + " · in-loop verifier: " + t.verifier[0] + "/" + t.verifier[1] + " checks";
    if (isKept(L.d, L.key, o.index, o.stream)) meta += " · kept as the output";
    if (t.regen) meta += " · image regenerated from the recorded prompt and seed (the original was not kept)";
    $("lb-meta").textContent = meta;
    var note = t.note;
    if (t.kind === "edit" && note && note.indexOf("The critic found nothing") !== 0) note = "Critic: “" + note + "”";
    $("lb-note").textContent = note || "";
    var visible = function (k) { return L.list[k] && L.list[k].tile.round <= state.round; };
    $("lb-prev").disabled = !visible(state.lbIndex - 1);
    $("lb-next").disabled = !visible(state.lbIndex + 1);
    $("lb-prev").parentNode.style.display = "";
  }

  function openFinal(d, key) {
    var f = d.finals[key];
    state.lbList = null;
    $("lb-img").src = f.src;
    $("lb-img").alt = "Image kept by " + NAMES[key];
    $("lb-title").textContent = NAMES[key] + " · kept image (budget " + B() + ")";
    if (!f.judge) {
      $("lb-meta").textContent = "Judge pending: this image is still being scored.";
      $("lb-note").textContent = "";
    } else {
      $("lb-meta").textContent = "Judge: " + f.judge[0] + " of " + f.judge[1] + " checks passed";
      var fails = d.questions.filter(function (q, i) { return !d.answers[key][i]; });
      $("lb-note").textContent = (fails.length ? "Failed: " + fails.join(" ") : "Passes every check.") +
        (f.regen ? " (Judged on the regenerated image shown here; the original was not kept.)" : "");
    }
    $("lb-prev").parentNode.style.display = "none";
    $("lightbox").hidden = false;
    $("lb-close").focus();
  }

  function closeLightbox() { $("lightbox").hidden = true; }

  function initLightbox() {
    $("lb-close").addEventListener("click", closeLightbox);
    $("lightbox").addEventListener("click", function (e) { if (e.target === $("lightbox")) closeLightbox(); });
    $("lb-prev").addEventListener("click", function () { state.lbIndex--; showLightboxItem(); });
    $("lb-next").addEventListener("click", function () { state.lbIndex++; showLightboxItem(); });
    document.addEventListener("keydown", function (e) {
      if ($("lightbox").hidden) return;
      if (e.key === "Escape") closeLightbox();
      if (!state.lbList) return;
      if (e.key === "ArrowLeft" && !$("lb-prev").disabled) { state.lbIndex--; showLightboxItem(); }
      if (e.key === "ArrowRight" && !$("lb-next").disabled) { state.lbIndex++; showLightboxItem(); }
    });
  }

  /* rollout popup: every call of one strategy, with the planner's plan, the critic's replies (and reasoning, where the
     model returns it) and the in-loop verifier's answers. Data: assets/rollouts/<slug>.js (build_demo/build_rollouts.py). */
  var ROLL = {}, rollWait = {}, ro = { key: null, stream: 0, focus: null, back: null };
  window.ROLLOUT_LOADED = function (slug, data) {
    ROLL[slug] = data; (rollWait[slug] || []).forEach(function (f) { f(); }); delete rollWait[slug];
  };
  function loadRollout(slug, cb) {
    if (ROLL[slug]) { cb(); return; }
    if (rollWait[slug]) { rollWait[slug].push(cb); return; }
    rollWait[slug] = [cb];
    var sc = document.createElement("script");
    sc.src = "assets/rollouts/" + slug + ".js?v=202612082";
    sc.onerror = function () { delete rollWait[slug]; $("ro-body").innerHTML = "<p class='ro-msg'>This rollout could not be loaded.</p>"; };
    document.head.appendChild(sc);
  }
  function rolloutFor(slug) { var r = ROLL[slug][state.budget]; return typeof r === "string" ? ROLL[slug][r] : r; }
  function reasoningBlock(label, text) {
    return "<details class='ro-think'><summary>" + label + "</summary><pre>" + escapeHtml(text.trim()) + "</pre></details>";
  }
  function verifierBlock(c, Q) {
    var app = c.app ? c.app : null, yes = 0, rows = "", fails = [];
    c.chk.forEach(function (qa) {
      var qi = qa[0], ok = qa[1] === 1, req = !app || app.indexOf(qi) >= 0, q = escapeHtml(Q[qi - 1] || ("question " + qi));
      if (ok) yes++;
      rows += "<li class='" + (ok ? "y" : "n") + (req ? "" : " later") + "'>" + q + (req ? "" : " <span class='ro-later'>(not required yet)</span>") + "</li>";
      if (!ok && req) fails.push(q);
    });
    var head = "<b>In-loop verifier:</b> " + yes + " of " + c.chk.length + " checks" +
      (app && app.length < c.chk.length ? " <span class='ro-later'>(" + app.length + " required after this plan step)</span>" : "");
    var failLine = fails.length ? "<div class='ro-fails'>Fails: " + fails.join(" · ") + "</div>" : "<div class='ro-pass'>Every required check passes.</div>";
    return "<div class='ro-ver'>" + head + failLine + "<details class='ro-all'><summary>all answers</summary><ul class='ro-checks'>" + rows + "</ul></details></div>";
  }
  function thumbHtml(t, alt) { return t.thumb ? t.thumb : "<img loading='lazy' alt='" + escapeHtml(alt) + "' src='" + t.src + "'>"; }
  function callCard(c, t, i, key, n, kept, stepNo) {
    var label = key === "P" ? "Sample " + (i + 1) + " of " + n : "Call " + (i + 1) + " of " + n;
    var kind = c.kind === "build" ? "plan step " + stepNo : c.kind === "edit" ? "edit written by the critic" :
      key === "P" ? "sample from the prompt" : "first sample from the prompt";
    var badges = (kept ? "<span class='ro-badge kept'>kept as the output</span>" : "") +
      (t.regen ? "<span class='ro-badge regen' title='The run kept only its final image; this one was regenerated from the recorded prompt and seed. The verifier and critic saw the original.'>regenerated image</span>" : "");
    var body = "";
    if (c.kind === "build") {
      body += "<div class='ro-ask build'><span class='ro-lab'>Plan step " + stepNo + " sent to the image model</span>" + escapeHtml(c.ask) + "</div>";
    } else if (c.kind === "edit" && c.crit) {
      if (c.crit.dec === "STOP") {
        body += "<div class='ro-crit'>" + (ro.stopShown ? "The critic said to <b>stop</b> again: a light in-place edit." :
          "The critic looked at the previous image and said to <b>stop</b>: nothing left to fix. " +
          "The budget is fixed, so this and any further calls the critic also stops are light in-place edits.") + "</div>";
        ro.stopShown = true;
      } else {
        body += "<div class='ro-crit'>The critic looked at the previous image and wrote this edit:</div>" +
          "<div class='ro-ask edit'><span class='ro-lab'>Edit sent to the image model</span>" + escapeHtml(c.crit.edit || c.ask) + "</div>";
      }
      if (c.crit.thought) body += reasoningBlock("Critic's reasoning", c.crit.thought);
    } else if (key === "P") {
      body += "<div class='ro-crit'>Generated from the prompt with its own seed.</div>";
    } else {
      body += "<div class='ro-crit'>Generated from the prompt.</div>";
    }
    return "<li class='ro-call k-" + c.kind + (kept ? " kept" : "") + "' id='ro-call-" + i + "'>" +
      "<button class='ro-thumb' type='button' aria-label='Enlarge image'>" + thumbHtml(t, label) + "</button>" +
      "<div class='ro-main'><div class='ro-callhead'><b>" + label + "</b> · " + kind + badges + "</div>" + body + "</div>" +
      "<div class='ro-side'>" + verifierBlock(c, ro.Q) + "</div></li>";
  }
  /* generic renderer. spec = {title, prompt, model, reasoning, key ("P" | "IR" | "H"), plan, planner_thought, questions,
     streams: [{tiles: [{src | thumb, regen}], calls: [...], kept: index or -1}], finalHtml}; used by the explorer and the
     open-stack case browser (window.TTSRollout) */
  function renderSpec() {
    var S = ro.spec, key = S.key, html = "";
    ro.Q = S.questions; ro.stopShown = false;
    html += "<p class='ro-models'>" + escapeHtml(S.model) + "." + (S.reasoning ?
      " Open a call's “reasoning” to read the model's own reasoning text." :
      " GPT-5.4-mini's reasoning is not returned by the API, so only its answers and decisions are shown.") + "</p>";
    if (S.plan) {
      html += "<div class='ro-plan'><div class='ro-h'>Planner's plan" + (S.streams.length > 1 ? " (shared by both streams)" : "") + "</div><ol>" +
        S.plan.map(function (p) { return "<li>" + escapeHtml(p) + "</li>"; }).join("") + "</ol>" +
        (S.planner_thought ? reasoningBlock("Planner's reasoning", S.planner_thought) : "") + "</div>";
    }
    if (S.streams.length > 1) {
      html += "<div class='seg ro-streams' role='tablist' aria-label='Stream'>" + S.streams.map(function (x, s) {
        return "<button type='button' data-s='" + s + "' class='" + (s === ro.stream ? "on" : "") + "'>Stream " + (s + 1) + (x.kept >= 0 ? " (kept image)" : "") + "</button>";
      }).join("") + "</div>";
    }
    var st = S.streams[ro.stream], tiles = st.tiles, calls = st.calls, step = 0;
    var isStop = function (k) { return calls[k] && calls[k].kind === "edit" && calls[k].crit && calls[k].crit.dec === "STOP"; };
    var keptAt = function (k) { return st.kept === k; };
    html += "<ol class='ro-calls'>";
    for (var i = 0; i < tiles.length; i++) {
      var c = calls[i]; if (c.kind === "build") step++;
      html += callCard(c, tiles[i], i, key, tiles.length, keptAt(i), step);
      if (!isStop(i)) continue;
      var j = i + 1; while (j < tiles.length && isStop(j)) j++;   // calls i+1 .. j-1: the critic said stop again
      if (j > i + 1) {
        var open = false, keptIn = false, minis = "";
        for (var k = i + 1; k < j; k++) {
          var tk = tiles[k], ck = calls[k], yes = ck.chk.filter(function (x) { return x[1] === 1; }).length;
          if (keptAt(k)) keptIn = true;
          if (keptAt(k) || ro.focus === k) open = true;
          minis += "<figure class='ro-mini" + (keptAt(k) ? " kept" : "") + "' id='ro-call-" + k + "'><button type='button' class='ro-thumb' aria-label='Enlarge image'>" +
            thumbHtml(tk, "Call " + (k + 1)) + "</button><figcaption>call " + (k + 1) + " · " + yes + "/" + ck.chk.length +
            (keptAt(k) ? " · <b>kept</b>" : "") + (tk.regen ? " · regen." : "") + "</figcaption></figure>";
        }
        var n = j - i - 1;
        html += "<li class='ro-stopgroup'><details" + (open ? " open" : "") + "><summary>" + (n === 1 ?
          "Call " + j + ": the critic said stop again; a light in-place edit" + (keptIn ? " (kept)" : "") :
          "Calls " + (i + 2) + "–" + j + ": the critic said stop again " + (n === 2 ? "both times" : "each time") + "; light in-place edits" +
          (keptIn ? " (one of them is kept)" : "")) +
          "</summary><div class='ro-minis'>" + minis + "</div><p class='ro-mininote'>Numbers: checks passed by the in-loop verifier.</p></details></li>";
        i = j - 1;
      }
    }
    html += "</ol>";
    if (S.finalHtml) html += "<p class='ro-final'>" + S.finalHtml + "</p>";
    $("ro-body").innerHTML = html;
    Array.prototype.forEach.call($("ro-body").querySelectorAll(".ro-streams button"), function (b) {
      b.addEventListener("click", function () { ro.stream = +b.dataset.s; ro.focus = null; renderSpec(); $("ro-body").scrollTop = 0; });
    });
    Array.prototype.forEach.call($("ro-body").querySelectorAll(".ro-thumb"), function (b) {
      b.addEventListener("click", function () { var p = b.closest(".ro-mini") || b.parentNode; p.classList.toggle("big"); });
    });
    if (ro.focus !== null) {
      var el = $("ro-call-" + ro.focus);
      if (el) { el.classList.add("focus"); el.scrollIntoView({ block: "center" }); }
    }
  }
  function openShell(title, prompt) {
    ensureRolloutDom();
    ro.back = document.activeElement;
    $("ro-title").textContent = title;
    $("ro-prompt").textContent = "“" + prompt + "”";
    $("ro-body").innerHTML = "<p class='ro-msg'>Loading…</p>";
    $("rollout").hidden = false;
    document.body.classList.add("ro-open-body");
    $("ro-close").focus();
  }
  function showSpec(spec, stream, index) {
    ro.spec = spec; ro.stream = stream || 0; ro.focus = index === undefined || index === null ? null : index; renderSpec();
  }
  window.TTSRollout = {
    loading: function (title, prompt) { openShell(title, prompt); },
    show: showSpec,
    error: function (msg) { ensureRolloutDom(); $("ro-body").innerHTML = "<p class='ro-msg'>" + escapeHtml(msg) + "</p>"; }
  };
  function explorerSpec(key) {
    var ex = EX[state.ex], d = cur(), all = rolloutFor(ex.slug), R = all[key], f = d.finals[key];
    var streams = key === "H" ? d.H.map(function (tiles, s) { return { tiles: tiles, calls: R.streams[s], kept: d.best.H[0] === s ? d.best.H[1] : -1 }; }) :
      [{ tiles: d[key], calls: R.calls, kept: d.best[key] }];
    return { title: NAMES[key] + " · budget " + B() + " · full rollout", prompt: ex.prompt, model: all.model, reasoning: all.reasoning, key: key,
      plan: key === "H" ? R.plan : null, planner_thought: key === "H" ? R.planner_thought : "", questions: R.questions, streams: streams,
      finalHtml: (key === "P" ? "The in-loop verifier keeps the sample with the most passed checks." :
        "The in-loop verifier keeps the best image among the calls" + (key === "H" ? " of both streams that ran after every plan step." : ".")) +
        " Kept image: " + (f.judge ? f.judge[0] + " of " + f.judge[1] + " final judge checks." : "final judge pending.") };
  }
  function openRollout(key, index, stream) {
    stop(); state.auto = false;
    var ex = EX[state.ex];
    openShell(NAMES[key] + " · budget " + B() + " · full rollout", ex.prompt);
    loadRollout(ex.slug, function () { showSpec(explorerSpec(key), stream, index); });
  }
  function closeRollout() {
    $("rollout").hidden = true; document.body.classList.remove("ro-open-body");
    if (ro.back && ro.back.focus) ro.back.focus();
  }
  function ensureRolloutDom() {
    if ($("rollout")) return;
    var box = document.createElement("div");
    box.className = "rollout"; box.id = "rollout"; box.hidden = true;
    box.innerHTML = "<div class='ro-card' role='dialog' aria-modal='true' aria-labelledby='ro-title'>" +
      "<div class='ro-top'><div><div class='ro-title' id='ro-title'></div><div class='ro-prompt' id='ro-prompt'></div></div>" +
      "<button class='lb-close ro-x' id='ro-close' aria-label='Close'>&times;</button></div><div class='ro-body' id='ro-body'></div></div>";
    document.body.appendChild(box);
    $("ro-close").addEventListener("click", closeRollout);
    box.addEventListener("click", function (e) { if (e.target === box) closeRollout(); });
    document.addEventListener("keydown", function (e) { if (!box.hidden && e.key === "Escape") closeRollout(); });
  }
  function initRollout() {
    ensureRolloutDom();
    Array.prototype.forEach.call(document.querySelectorAll(".ex-col"), function (col) {
      var k = col.dataset.strategy, b = document.createElement("button");
      b.type = "button"; b.className = "ro-open"; b.textContent = "Full rollout";
      b.setAttribute("aria-label", "Full rollout of " + NAMES[k]);
      b.addEventListener("click", function () { openRollout(k); });
      col.querySelector(".ex-head").appendChild(b);
    });
    var lb = document.createElement("button");
    lb.type = "button"; lb.id = "lb-roll"; lb.textContent = "full rollout at this call";
    lb.addEventListener("click", function () {
      var L = state.lbList; if (!L) return;
      var o = L.list[state.lbIndex]; closeLightbox(); openRollout(L.key, o.index, o.stream);
    });
    $("lb-next").parentNode.appendChild(lb);
  }

  function initExplorer() {
    if (!EX.length) return;
    setBudgetButtons();
    buildTabs();
    initControls();
    initLightbox();
    initRollout();
    if (reduceMotion) {
      selectExample(0, false);
      return;
    }
    selectExample(0, true);
    play();
  }

  /* ------------------------------------------------------------------ chart (data of the paper's Fig. 2) */

  var SERIES = [
    { name: "Denoising steps", color: "#9ca3af", dash: "5 4" },
    { name: "Parallel sampling", color: "#2f70c0" },
    { name: "Step-by-step", color: "#d8aa55", dash: "8 5" },
    { name: "Iterative refinement", color: "#2a9d6f" },
    { name: "Hybrid (parallel + iter refine)", color: "#8f3dbf" }
  ];
  var BUDGETS = [1, 2, 4, 8, 16];
  var KS = [1, 2, 3, 4, 5, 6, 7];
  var DATA = {
    qwen: {
      budget: {
        "Denoising steps": [36.3, 41.0, 46.4, 52.2],
        "Step-by-step": [38.4, 44.0, 58.4, 65.2, 69.0],
        "Parallel sampling": [36.3, 45.2, 55.1, 63.0, 68.4],
        "Iterative refinement": [36.3, 44.6, 59.2, 69.6, 74.4],
        "Hybrid (parallel + iter refine)": [36.3, 44.6, 56.4, 70.3, 76.2]
      },
      complexity: {
        "Denoising steps": [87.8, 81.7, 64.5, 52.3, 44.6, 35.1, 30.0],
        "Step-by-step": [92.8, 89.1, 79.0, 75.8, 66.8, 57.4, 54.0],
        "Parallel sampling": [93.6, 86.6, 76.3, 71.1, 64.5, 54.6, 50.2],
        "Iterative refinement": [92.0, 88.5, 83.8, 80.0, 77.2, 65.0, 61.6],
        "Hybrid (parallel + iter refine)": [93.0, 89.1, 84.8, 82.3, 76.9, 69.4, 64.7]
      }
    },
    nano: {
      budget: {
        "Step-by-step": [48.8, 56.8, 67.0, 72.2, 77.0],
        "Parallel sampling": [46.8, 56.3, 65.4, 73.5, 78.6],
        "Iterative refinement": [46.8, 55.2, 66.6, 75.4, 81.2],
        "Hybrid (parallel + iter refine)": [46.8, 55.2, 65.2, 76.0, 82.2]
      },
      complexity: {
        "Step-by-step": [97.2, 93.0, 90.0, 80.0, 66.6, 62.0, 58.4],
        "Parallel sampling": [97.0, 92.8, 88.8, 81.2, 68.8, 64.7, 61.8],
        "Iterative refinement": [96.6, 92.0, 89.2, 83.3, 75.5, 68.8, 67.4],
        "Hybrid (parallel + iter refine)": [96.2, 93.0, 89.5, 84.8, 73.4, 72.8, 68.0]
      }
    }
  };
  var chart = { model: "qwen", view: "budget", hidden: {} };
  var NS = "http://www.w3.org/2000/svg";

  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function drawChart() {
    var svg = $("chart");
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var W = 720, H = 400, m = { l: 58, r: 20, t: 16, b: 52 };
    var data = DATA[chart.model][chart.view];
    var names = SERIES.filter(function (s) { return data[s.name]; });
    var xsFor = function (name) {
      if (chart.view === "complexity") return KS;
      return name === "Denoising steps" ? [1, 2, 3, 4] : BUDGETS;
    };
    var all = [];
    names.forEach(function (s) { all = all.concat(data[s.name]); });
    var y0 = Math.floor((Math.min.apply(null, all) - 4) / 10) * 10, y1 = Math.min(100, Math.ceil((Math.max.apply(null, all) + 4) / 10) * 10);
    var X = chart.view === "complexity"
      ? function (v) { return m.l + (v - 0.7) / 6.6 * (W - m.l - m.r); }
      : function (v) { return m.l + (Math.log2(v) - Math.log2(0.8)) / (Math.log2(19) - Math.log2(0.8)) * (W - m.l - m.r); };
    var Y = function (v) { return H - m.b - (v - y0) / (y1 - y0) * (H - m.t - m.b); };

    var defs = el("defs", {}, svg), cp = el("clipPath", { id: "chart-clip" }, defs);
    el("rect", { x: 0, y: 0, width: W, height: H }, cp);
    var grid = el("g", { class: "grid" }, svg), axis = el("g", { class: "axis" }, svg);
    el("line", { class: "guide", x1: 0, x2: 0, y1: m.t, y2: H - m.b, visibility: "hidden" }, svg);
    for (var v = y0; v <= y1; v += 10) {
      el("line", { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }, grid);
      el("text", { x: m.l - 8, y: Y(v) + 4, "text-anchor": "end" }, axis).textContent = v;
    }
    var ticks = chart.view === "complexity" ? KS : BUDGETS;
    ticks.forEach(function (t) {
      el("line", { x1: X(t), x2: X(t), y1: H - m.b, y2: H - m.b + 5 }, axis);
      el("text", { x: X(t), y: H - m.b + 20, "text-anchor": "middle" }, axis).textContent = t;
    });
    el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b }, axis);
    el("text", { class: "label", x: (m.l + W - m.r) / 2, y: H - 10, "text-anchor": "middle" }, svg).textContent =
      chart.view === "complexity" ? "Prompt complexity k (fixed budget)" : "Budget B (image calls)";
    el("text", { class: "label", x: 16, y: (m.t + H - m.b) / 2, "text-anchor": "middle",
                 transform: "rotate(-90 16 " + (m.t + H - m.b) / 2 + ")" }, svg).textContent = "ConceptMix full-solve rate (%)";

    names.forEach(function (s) {
      var ys = data[s.name], xs = xsFor(s.name);
      var g = el("g", { class: "series" + (chart.hidden[s.name] ? " dim" : ""), "clip-path": "url(#chart-clip)" }, svg);
      var d = ys.map(function (y, i) { return (i ? "L" : "M") + X(xs[i]).toFixed(1) + "," + Y(y).toFixed(1); }).join("");
      var p = el("path", { d: d, stroke: s.color }, g);
      if (s.dash) p.setAttribute("stroke-dasharray", s.dash);
      ys.forEach(function (y, i0) {
        var i = i0;
        var c = el("circle", { cx: X(xs[i]), cy: Y(y), r: 5, fill: s.color, "data-x": xs[i] }, g);
        c.addEventListener("mouseenter", function () { showTip(s.name, xs[i], y, X(xs[i]), Y(y)); });
        c.addEventListener("mouseleave", hideTip);
        c.addEventListener("click", function () {
          var ti = (chart.view === "complexity" ? KS : BUDGETS).indexOf(xs[i0]);
          if (!sweep || ti < 0 || !chart.spans) return;
          chart.spans.forEach(function (sp, k) { if (ti >= sp.start && ti <= sp.end) sweep.select(k); });
        });
      });
    });
    chart.geom = { X: X, Y: Y, W: W, ticks: ticks, top: m.t, bottom: H - m.b };
    revealChart();
    drawLegend(names);
    $("chart-note").textContent = chart.view === "complexity"
      ? "ConceptMix full-solve rate at a fixed budget as prompts gain more concepts (k), " +
        (chart.model === "qwen" ? "Qwen-Image" : "Nano-Banana") + ". Data of Fig. 2 in the paper."
      : "ConceptMix full-solve rate as the budget grows, " + (chart.model === "qwen" ? "Qwen-Image" : "Nano-Banana") +
        ". Data of Fig. 2 in the paper, which plots the same points against compute; here they are plotted against " +
        "the image-call budget." + (chart.model === "qwen" ? " Denoising steps: one call with 1–4× the denoising steps." :
        " Sampler depth is not available for Nano-Banana.");
  }

  function drawLegend(names) {
    var box = $("chart-legend");
    box.innerHTML = "";
    names.forEach(function (s) {
      var b = document.createElement("button");
      b.className = chart.hidden[s.name] ? "off" : "";
      b.innerHTML = "<i style='background:" + s.color + "'></i>" + s.name;
      b.title = "Show or hide";
      b.addEventListener("click", function () {
        chart.hidden[s.name] = !chart.hidden[s.name]; drawChart();
        if (sweep) sweep.reset(chartSteps());
      });
      box.appendChild(b);
    });
  }

  function showTip(name, x, y, px, py) {
    var tip = $("tooltip"), svg = $("chart");
    var scale = svg.getBoundingClientRect().width / 720;
    var where = chart.view === "complexity" ? "k = " + x : (name === "Denoising steps" ? x + "× steps" : "B = " + x);
    tip.textContent = name + " · " + where + " · " + y.toFixed(1) + "%";
    tip.style.left = px * scale + "px";
    tip.style.top = py * scale + "px";
    tip.hidden = false;
  }

  function hideTip() { $("tooltip").hidden = true; }

  // Show the lines only up to tick chart.reveal (null: everything), with a guide at that tick.
  function revealChart() {
    var svg = $("chart"), g = chart.geom;
    var rect = svg.querySelector("#chart-clip rect"), guide = svg.querySelector(".guide");
    if (!rect || !g) return;
    var full = !chart.reveal;
    var t = full ? null : g.ticks[Math.min(chart.reveal.end, g.ticks.length - 1)];
    var x = full ? g.W : g.X(t);
    rect.setAttribute("width", full ? g.W : x + 8);
    guide.setAttribute("x1", x); guide.setAttribute("x2", x);
    guide.setAttribute("visibility", full ? "hidden" : "visible");
    Array.prototype.forEach.call(svg.querySelectorAll("circle[data-x]"), function (c) {
      c.setAttribute("r", !full && Number(c.getAttribute("data-x")) === t ? 7 : 5);
    });
    var old = svg.querySelector(".callout");
    if (old) old.parentNode.removeChild(old);
    var oldBand = svg.querySelector(".span-band");
    if (oldBand) oldBand.parentNode.removeChild(oldBand);
    var co = !full && chart.reveal.callout;
    if (!co) return;
    if (chart.reveal.start < chart.reveal.end) {   // shade the span this step is about
      var xa = g.X(g.ticks[chart.reveal.start]);
      var band = el("rect", { class: "span-band", x: xa - 10, y: g.top, width: x - xa + 20, height: g.bottom - g.top });
      svg.insertBefore(band, svg.querySelector(".grid"));
    }
    var grp = el("g", { class: "callout" }, svg), left = x > g.W - 190;
    var bx = left ? x - 14 : x + 14, anchor = left ? "end" : "start", tx = left ? bx - 8 : bx + 8;
    var yA = g.Y(co.close ? co.top : co.top), yB = g.Y(co.close ? co.low : co.par);
    el("line", { x1: bx, x2: bx, y1: yA, y2: yB }, grp);
    el("line", { x1: bx - 4, x2: bx + 4, y1: yA, y2: yA }, grp);
    el("line", { x1: bx - 4, x2: bx + 4, y1: yB, y2: yB }, grp);
    var label = co.close ? "within " + co.spread.toFixed(1) + " pts" :
      (co.lead === "Parallel sampling" ? "parallel ahead" : "+" + co.gap.toFixed(1) + " over parallel");
    // place the label where it is farthest from the drawn lines: beside, above or below the pointer
    var lines = [];
    Array.prototype.forEach.call(svg.querySelectorAll(".series:not(.dim) path"), function (pth) {
      var nums = (pth.getAttribute("d").match(/-?\d*\.?\d+/g) || []).map(Number), pts = [];
      for (var k = 0; k + 1 < nums.length; k += 2) pts.push([nums[k], nums[k + 1]]);
      lines.push(pts);
    });
    function yAt(pts, px) {
      for (var k = 0; k + 1 < pts.length; k++) {
        var a = pts[k], b2 = pts[k + 1];
        if (px >= a[0] && px <= b2[0]) return a[1] + (b2[1] - a[1]) * (px - a[0]) / (b2[0] - a[0] || 1);
      }
      return null;
    }
    var wText = 8 * label.length, cands = [
      { x: tx, y: (yA + yB) / 2 + 4, a: anchor },
      { x: bx + 4, y: yA - 14, a: left ? "end" : "start" },
      { x: bx + 4, y: yB + 20, a: left ? "end" : "start" }];
    var bestC = cands[0], bestD = -1;
    cands.forEach(function (c) {
      var x0 = c.a === "end" ? c.x - wText : c.x, d = 1e9;
      for (var px = x0; px <= x0 + wText; px += 6) {
        if (px > x + 8) continue;   // lines right of the cursor are not drawn yet
        lines.forEach(function (pts) { var yy = yAt(pts, px); if (yy !== null) d = Math.min(d, Math.abs(yy - (c.y - 4))); });
      }
      if (d > bestD) { bestD = d; bestC = c; }
    });
    el("text", { x: bestC.x, y: bestC.y, "text-anchor": bestC.a }, grp).textContent = label;
  }

  function initChart() {
    ["seg-model", "seg-view"].forEach(function (id) {
      Array.prototype.forEach.call($(id).querySelectorAll("button"), function (b) {
        b.addEventListener("click", function () {
          Array.prototype.forEach.call($(id).querySelectorAll("button"), function (o) { o.classList.toggle("on", o === b); });
          if (id === "seg-model") chart.model = b.dataset.v; else chart.view = b.dataset.v;
          drawChart();
          if (sweep) sweep.reset(chartSteps());
        });
      });
    });
    drawChart();
  }


  /* ------------------------------------------------------------------ interactive paper figures */

  var SVGNS = "http://www.w3.org/2000/svg";

  function figTip(target, lines) {
    var tip = $("ftip");
    tip.innerHTML = lines.map(function (l, i) { return i === 0 ? "<b>" + escapeHtml(l) + "</b>" : escapeHtml(l); }).join("<br>");
    var r = target.getBoundingClientRect();
    tip.style.left = (r.left + r.width / 2 + window.scrollX) + "px";
    tip.style.top = (r.top + window.scrollY) + "px";
    tip.hidden = false;
  }

  function figHide() { $("ftip").hidden = true; }

  function bindTip(el, lines) {
    el.addEventListener("mouseenter", function () { el.classList.add("hl"); figTip(el, lines); });
    el.addEventListener("mouseleave", function () { el.classList.remove("hl"); figHide(); });
    el.addEventListener("click", function (e) { e.stopPropagation(); figTip(el, lines); });
  }

  function pointsOf(el, n) {
    var uses = el.querySelectorAll("use");
    if (uses.length >= n) {
      return Array.prototype.slice.call(uses, 0, n).map(function (u) {
        return [parseFloat(u.getAttribute("x")), parseFloat(u.getAttribute("y"))];
      });
    }
    var path = el.querySelector("path");
    if (!path) return [];
    var nums = (path.getAttribute("d").match(/-?\d*\.?\d+(?:e-?\d+)?/gi) || []).map(parseFloat), pts = [];
    for (var i = 0; i + 1 < nums.length && pts.length < n; i += 2) pts.push([nums[i], nums[i + 1]]);
    return pts;
  }

  function initFigure(fig) {
    var key = fig.dataset.fig, d = (window.FIGS || {})[key];
    if (!d) return;
    var holder = fig.querySelector(".ifig-svg");
    var part = fig.dataset.part || "";
    if (part) {  // one panel of a multi-panel figure: give this copy its own ids
      var re = new RegExp(key + "-", "g"), sub = key + part + "-";
      var remap = function (obj) {
        var out = {};
        Object.keys(obj).forEach(function (k) { out[k.replace(re, sub)] = obj[k]; });
        return out;
      };
      d = { svg: d.svg.replace(re, sub), items: remap(d.items), legend: remap(d.legend), meta: remap(d.meta || {}) };
    }
    holder.innerHTML = d.svg;
    var svg = holder.querySelector("svg");
    if (!svg) return;
    if (fig.dataset.crop) {  // show only the x-range "x0,x1" (SVG units) of the figure
      var c = fig.dataset.crop.split(",").map(Number), vb = svg.getAttribute("viewBox").split(/\s+/).map(Number);
      svg.setAttribute("viewBox", [c[0], vb[1], c[1] - c[0], vb[3]].join(" "));
    }
    svg.setAttribute("role", "img");
    var alt = fig.querySelector("figcaption");
    if (alt) svg.setAttribute("aria-label", alt.textContent.trim().slice(0, 300));
    var overlay = document.createElementNS(SVGNS, "g");
    overlay.setAttribute("class", "ifig-overlay");
    svg.appendChild(overlay);
    Object.keys(d.items).forEach(function (gid) {
      var it = d.items[gid], el = svg.querySelector("[id='" + gid + "']");
      if (!el) return;
      el.setAttribute("data-series", it.series || "");
      if (it.tip) { el.classList.add("hov"); bindTip(el, it.tip); }
      if (it.tips) {
        pointsOf(el, it.tips.length).forEach(function (p, i) {
          var c = document.createElementNS(SVGNS, "circle");
          c.setAttribute("cx", p[0]); c.setAttribute("cy", p[1]); c.setAttribute("r", 4);
          c.setAttribute("class", "ifig-pt");
          c.setAttribute("data-gid", gid);
          c.setAttribute("data-idx", i);
          c.setAttribute("data-series", it.series || "");
          overlay.appendChild(c);
          bindTip(c, it.tips[i]);
        });
      }
    });
    var hidden = {};
    var apply = function () {
      Array.prototype.forEach.call(svg.querySelectorAll("[data-series]"), function (el) {
        el.classList.toggle("off", !!hidden[el.getAttribute("data-series")]);
      });
      Array.prototype.forEach.call(svg.querySelectorAll("[data-legend]"), function (el) {
        el.classList.toggle("legoff", !!hidden[el.getAttribute("data-legend")]);
      });
    };
    Object.keys(d.legend).forEach(function (gid) {
      var el = svg.querySelector("[id='" + gid + "']"), label = d.legend[gid];
      if (!el) return;
      el.classList.add("ifig-leg");
      el.setAttribute("data-legend", label);
      el.addEventListener("click", function (e) { e.stopPropagation(); hidden[label] = !hidden[label]; apply(); });
    });
    initStory(fig, svg, d, key + part);
  }


  function initFigures() {
    Array.prototype.forEach.call(document.querySelectorAll(".ifig"), initFigure);
    document.addEventListener("click", figHide);
    window.addEventListener("scroll", figHide, { passive: true });
  }

  /* Fig. 1: highlight one strategy panel */
  var OV = [
    { name: "Sampler depth", x0: 0.0093, x1: 0.1438,
      text: "Spends more compute inside one generation by running more denoising steps. Most relevant for open-weight models that expose sampler control." },
    { name: "Parallel sampling", x0: 0.15, x1: 0.3135,
      text: "Generates P independent candidates and keeps the one the verifier scores highest. Easy to parallelize and keeps native image quality, but fails when no sample satisfies a complex prompt." },
    { name: "Step-by-step", x0: 0.3196, x1: 0.4984,
      text: "A planner splits the prompt into subgoals and the editor builds the scene one step at a time. Each step is easier, but early choices about layout, scale, field of view and style get locked in." },
    { name: "Iterative refinement", x0: 0.5046, x1: 0.7238,
      text: "Generates a full image, then a critic writes an edit instruction and the editor applies it, step after step. The verifier keeps the best state seen." },
    { name: "Hybrid", x0: 0.73, x1: 0.9907,
      text: "Combines parallel exploration with step-by-step construction and refinement, and keeps the best verified state across all streams." }
  ];

  function initOverview() {
    var wrap = $("ov-wrap"), tabs = $("ov-tabs"), desc = $("ov-desc");
    if (!wrap) return;
    var shades = [], buttons = [];
    var select = function (i) {
      wrap.classList.toggle("active", i !== null);
      shades.forEach(function (sh, j) { sh.classList.toggle("on", j === i); });
      buttons.forEach(function (b, j) { b.classList.toggle("on", j === i); });
      desc.innerHTML = i === null ? "Each panel spends the same kind of budget differently. Pick a strategy to read about it." :
        "<b>" + OV[i].name + ".</b>" + escapeHtml(OV[i].text);
    };
    OV.forEach(function (o, i) {
      var sh = document.createElement("div");
      sh.className = "ov-shade";
      sh.style.left = (o.x0 * 100) + "%"; sh.style.width = ((o.x1 - o.x0) * 100) + "%";
      sh.style.top = "1.6%"; sh.style.height = "89.4%";
      wrap.appendChild(sh); shades.push(sh);
      var hot = document.createElement("div");
      hot.className = "ov-hot";
      hot.style.left = sh.style.left; hot.style.width = sh.style.width; hot.style.top = sh.style.top; hot.style.height = sh.style.height;
      hot.addEventListener("mouseenter", function () { select(i); });
      hot.addEventListener("click", function () { select(i); });
      wrap.appendChild(hot);
      var b = document.createElement("button");
      b.textContent = o.name;
      b.addEventListener("mouseenter", function () { select(i); });
      b.addEventListener("click", function () { select(i); });
      tabs.appendChild(b); buttons.push(b);
    });
    wrap.addEventListener("mouseleave", function () { select(null); });
    select(null);
  }

  /* ------------------------------------------------------------------ guided walk-throughs */

  var REDUCED = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  function onView(el, enter, leave) {
    if (!("IntersectionObserver" in window)) { enter(); return; }
    new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) enter(); else if (leave) leave(); });
    }, { threshold: 0.45 }).observe(el);
  }

  // A step-through player: back / play / forward, dots, one line of text per step. apply(i) draws step i;
  // apply(-1) draws the full figure, which is what is shown until the reader presses play or picks a step.
  function makePlayer(host, before, steps, apply, opts) {
    opts = opts || {};
    var bar = document.createElement("div");
    bar.className = "story";
    var btn = document.createElement("button");
    btn.className = "story-play";
    btn.setAttribute("aria-label", "Play or pause the walk-through");
    var dots = document.createElement("div");
    dots.className = "story-dots";
    var text = document.createElement("p");
    text.className = "story-text";
    text.setAttribute("aria-live", "polite");
    var prevBtn = document.createElement("button"), nextBtn = document.createElement("button");
    prevBtn.className = nextBtn.className = "story-play story-nav";
    prevBtn.innerHTML = "&#8249;"; nextBtn.innerHTML = "&#8250;";
    prevBtn.setAttribute("aria-label", "Previous step"); nextBtn.setAttribute("aria-label", "Next step");
    var ctrl = document.createElement("div");
    ctrl.className = "story-ctrl";
    ctrl.appendChild(prevBtn); ctrl.appendChild(btn); ctrl.appendChild(nextBtn);
    bar.appendChild(ctrl); bar.appendChild(dots); bar.appendChild(text);
    host.insertBefore(bar, before || null);
    var st = { i: -1, playing: false, hover: false, timer: null };
    var dotEls = [];
    function makeDots() {
      dots.innerHTML = "";
      dotEls = steps.map(function (s, i) {
        var d = document.createElement("button");
        d.className = "story-dot";
        d.setAttribute("aria-label", "Step " + (i + 1));
        d.addEventListener("click", function (e) { e.stopPropagation(); select(i); });
        dots.appendChild(d);
        return d;
      });
    }
    function go(i) {
      st.i = i;
      dotEls.forEach(function (d, j) { d.classList.toggle("on", j === i); });
      text.innerHTML = i < 0 ? (opts.fullText || "") :
        '<span class="story-n">' + (i + 1) + "/" + steps.length + "</span>" + steps[i].text;
      apply(i);
    }
    function schedule() {
      clearTimeout(st.timer);
      if (!st.playing || st.hover) return;
      st.timer = setTimeout(function () {
        if (st.i >= steps.length - 1) { pause(); go(-1); return; }   // after the last step: back to the full figure
        go(st.i + 1);
        schedule();
      }, (st.i < 0 ? 0 : (steps[st.i].ms || opts.ms || 4200)));
    }
    function setBtn() { btn.innerHTML = st.playing ? "&#10074;&#10074;" : "&#9654;"; }
    function play() {
      st.playing = true; setBtn();
      if (st.i < 0) go(0);
      schedule();
    }
    function pause() { st.playing = false; clearTimeout(st.timer); setBtn(); }
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      if (st.playing) pause(); else play();
    });
    // back / forward cycle through: full figure, step 1, ..., last step, full figure
    function stepBy(d) {
      pause();
      var n = steps.length + 1, k = (st.i + 1 + d + n) % n;
      go(k - 1);
    }
    prevBtn.addEventListener("click", function (e) { e.stopPropagation(); stepBy(-1); });
    nextBtn.addEventListener("click", function (e) { e.stopPropagation(); stepBy(1); });
    var hoverEl = opts.hoverEl || host;
    hoverEl.addEventListener("mouseenter", function () { st.hover = true; clearTimeout(st.timer); });
    hoverEl.addEventListener("mouseleave", function () { st.hover = false; schedule(); });
    function reset(newSteps) { pause(); steps = newSteps; makeDots(); go(-1); }
    function note(html) {
      dotEls.forEach(function (d) { d.classList.remove("on"); });
      text.innerHTML = html;
    }
    function select(i) { pause(); go(i); }
    makeDots();
    go(-1);
    setBtn();
    onView(opts.viewEl || host, function () {}, function () { if (st.playing) pause(); });
    return { go: go, play: play, pause: pause, reset: reset, state: st, note: note, select: select };
  }

  // Step text and selection per paper figure. sel(m) -> true: highlight, false: fade, undefined: leave as is.
  var BAR = function (m) { return m.k === "bar"; };
  var STORIES = {
    budget_complexity: [
      { sel: function (m) { return BAR(m) && m.col !== "#f2f2f2" ? m.c === 0 : undefined; },
        text: "Simpler prompts, low budget: parallel sampling (the zero line) leads, and every other strategy falls below it." },
      { sel: function (m) { return BAR(m) && m.col !== "#f2f2f2" ? m.c === 1 : undefined; },
        text: "Simpler prompts, high budget: all strategies are within 2.5 points of parallel sampling." },
      { sel: function (m) { return BAR(m) && m.col !== "#f2f2f2" ? m.c === 2 : undefined; },
        text: "Complex prompts, low budget: iterative refinement and the hybrid already beat parallel sampling." },
      { sel: function (m) { return BAR(m) && m.col !== "#f2f2f2" ? m.c === 3 : undefined; },
        text: "Complex prompts, high budget: the gap grows, and the hybrid gains most (+9.6 points on Qwen-Image, +4.8 on Nano-Banana)." }
    ],
    persistence: [
      { sel: function (m) { return BAR(m) ? (m.c === 1 && m.col !== "#2563eb") : undefined; },
        text: "76% of the errors in a parallel sample come back in at least 2 of 8 samples." },
      { sel: function (m) { return BAR(m) ? (m.c === 7) : undefined; },
        text: "25% are in all 8 samples, so picking the best of 8 cannot fix them." },
      { sel: function (m) { return BAR(m) ? (m.c === 1) : undefined; },
        text: "The hybrid (2 samples &times; 4 iterations) edits errors away: only 33% persist across its samples." }
    ],
    preference: [
      { sel: function (m) { return BAR(m) && m.col !== "#eef2f7" ? (m.v === 41.3 || m.v === 58.7) : undefined; },
        text: "Prompt adherence: people prefer the hybrid&rsquo;s image 58.7% of the time." },
      { sel: function (m) { return BAR(m) && m.col !== "#eef2f7" ? (m.v === 53.1 || m.v === 46.9) : undefined; },
        text: "Aesthetics: parallel sampling is preferred 53.1% of the time; repeated edits cost some image quality." }
    ],
    error_steps: [
      { reveal: 0, text: "Step 0: step-by-step starts with fewer errors than refinement (24.9% vs. 27.1%)." },
      { reveal: 3, text: "Within 3 steps, refinement&rsquo;s error rate drops to 13.0% as its edits correct errors; step-by-step is still at 23.1%." },
      { reveal: 15, ms: 5200, text: "After 15 steps, refinement still ends lower: 12.9% vs. 17.2%." }
    ],
    error_flow: [
      { sel: function (m) { return BAR(m) ? (m.c <= 1 && m.col !== "#d1495b") : undefined; },
        text: "B=4: per step, refinement repairs 42.3% of its failed questions, step-by-step 28.7%." },
      { sel: function (m) { return BAR(m) ? (m.c >= 2 && m.col !== "#d1495b") : undefined; },
        text: "B=16: the same ordering, 34.5% vs. 23.7%." },
      { sel: function (m) { return BAR(m) ? (m.col === "#d1495b") : undefined; },
        text: "Both rarely break what was already right: 4.6&ndash;6.4% of satisfied questions per step." }
    ],
    hybrids: [
      { sel: function (m) { return m.a === 2 ? (m.x.length === 1 && m.x[0] < 55) : undefined; },
        text: "At B=4, the six designs are within 5 points of each other (44.5&ndash;49.5%)." },
      { sel: function (m) { return m.a === 2 ? (m.x.length === 1 && m.x[0] >= 55) : undefined; },
        text: "At B=16, they spread out to 59.5&ndash;69.0%." },
      { sel: function (m) { return (m.a === 0 || m.a === 2) && m.y && m.y.length ? Math.floor(m.y[0]) === 5 : undefined; },
        text: "P-SS-IR, which combines all three mechanisms, is highest at B=16: 69.0%." },
      { sel: function (m) { return (m.a === 0 || m.a === 2) && m.y && m.y.length ? [0, 1, 2, 4].indexOf(Math.floor(m.y[0])) >= 0 : undefined; },
        ms: 5600,
        text: "Choosing between 2 candidates per step helps construction (SS-P 63.5% vs. P-SS 61.0%) but not refinement (DoB 59.5% vs. P-IR 66.5%)." }
    ],
    pareto: [
      { sel: function () { return undefined; },
        text: "Each line is one number of parallel streams P; moving along it adds refinement steps I, so the budget is B = P &times; I." },
      { sel: function (m) { return m.k === "points" || m.k === "line" ? (m.a === 0 || m.a === 3) : undefined; },
        text: "Latency: parallel calls run at once, so 16 parallel samples take 2.5 s and 16 sequential steps 111 s." },
      { sel: function (m) { return m.k === "points" || m.k === "line" ? (m.a === 1 || m.a === 4) : undefined; },
        text: "Image-generator FLOPs: 8 refinement steps reach 60.0% with 15,011 TFLOPs, above 16 parallel samples (52.1% with 18,112)." },
      { sel: function (m) { return m.k === "points" || m.k === "line" ? (m.a === 2 || m.a === 5) : undefined; },
        text: "Throughput: with enough workers, 16 parallel samples serve 5.8 prompts/s; 16 sequential steps serve 0.009." }
    ],
    routera: [
      { sel: function (m) { return m.a === 0 && m.k === "line" ? m.y[0] === 4 : undefined; },
        text: "Reference setting (B=16): the router reaches 70.5%, close to the fixed hybrid&rsquo;s 71.5%, with 18.4% less compute." },
      { sel: function (m) { return m.a === 0 && m.k === "line" ? m.y[0] === 3 : undefined; },
        text: "Unseen FLUX.1-dev generator: 59.0% vs. 62.0%, with 17.6% less compute." },
      { sel: function (m) { return m.a === 0 && m.k === "line" ? m.y[0] <= 2 : undefined; },
        ms: 5200,
        text: "Unseen budgets: within one point of the fixed hybrid at B=8 and B=10, and identical at B=4, where it saves no compute." }
    ],
    routerb: [
      { sel: function (m) { return BAR(m) ? m.a === 1 : undefined; },
        text: "B=4: the router mostly picks a pure strategy; hybrids are at most 10% of its choices." },
      { sel: function (m) { return BAR(m) ? m.a === 2 : undefined; },
        text: "B=8: hybrids rise to 20&ndash;45% of its choices." },
      { sel: function (m) { return BAR(m) ? m.a === 3 : undefined; },
        text: "B=16: hybrids make up 35&ndash;67% of its choices." }
    ]
  };

  function initStory(fig, svg, d, key) {
    var steps = STORIES[key];
    if (!steps || !d.meta) return;
    var els = {};
    Object.keys(d.meta).forEach(function (gid) {
      var el = svg.querySelector("[id='" + gid + "']");
      if (el) els[gid] = el;
    });
    var curtain = null, xs = null;
    if (steps.some(function (s) { return s.reveal !== undefined; })) {
      // fade the part of the plot that lies after the current step
      var line = null;
      Object.keys(d.items).forEach(function (gid) { if (d.items[gid].tips && !line) line = gid; });
      var lineEl = line && els[line];
      if (lineEl) {
        xs = pointsOf(lineEl, d.items[line].tips.length).map(function (p) { return p[0]; });
        var axes = lineEl.parentNode, bg = null, last = null;
        Array.prototype.forEach.call(axes.children, function (c) {
          var id = (c.id || "").replace(key + "-", "");
          if (!bg && /^patch_/.test(id)) bg = c;
          if (/^(a\d+|text_\d+)$/.test(id)) last = c;
        });
        if (bg && last) {
          var bb = bg.getBBox();
          curtain = document.createElementNS(SVGNS, "rect");
          curtain.setAttribute("class", "story-curtain");
          curtain.setAttribute("y", bb.y); curtain.setAttribute("height", bb.height);
          var vb = (svg.getAttribute("viewBox") || "").split(/\s+/).map(Number);
          curtain.dataset.right = vb.length === 4 ? vb[0] + vb[2] : bb.x + bb.width;
          axes.insertBefore(curtain, last.nextSibling);
        }
      }
    }
    function apply(i) {
      var s = i < 0 ? {} : steps[i];
      Object.keys(els).forEach(function (gid) {
        var el = els[gid], m = d.meta[gid];
        var r = s.sel ? s.sel(m) : undefined;
        el.classList.toggle("story-dim", r === false);
      });
      if (curtain && xs) {
        var x = s.reveal === undefined ? Number(curtain.dataset.right) : xs[Math.min(s.reveal, xs.length - 1)] + 6;
        var right = Number(curtain.dataset.right);
        curtain.setAttribute("x", Math.min(x, right));
        curtain.setAttribute("width", Math.max(0, right - x));
      }
    }
    var player = makePlayer(fig, fig.querySelector("figcaption"), steps, apply, { hoverEl: fig.querySelector(".ifig-svg") });
    function stepsFor(gid, idx) {
      var m = d.meta[gid], out = [];
      steps.forEach(function (s, i) {
        if (s.reveal !== undefined) {
          if (idx !== null && idx <= s.reveal && !out.length) out.push(i);   // first view that shows this point
        } else if (s.sel && s.sel(m) === true) out.push(i);
      });
      return out;
    }
    function pick(gid, idx) {
      var list = stepsFor(gid, idx);
      if (list.length) {
        // first click: the step about this element (stay on the current one if it is about it);
        // clicking again while paused moves to the next step about the same element
        var at = list.indexOf(player.state.i);
        player.select(at < 0 ? list[0] : (player.state.playing ? list[at] : list[(at + 1) % list.length]));
        return;
      }
      var it = d.items[gid], lines = it && (it.tip || (it.tips && it.tips[idx || 0]));
      if (lines) {
        player.pause();
        player.note(lines.map(function (l, i) { return i === 0 ? "<b>" + escapeHtml(l) + "</b>" : escapeHtml(l); }).join(" &middot; "));
      }
    }
    Object.keys(els).forEach(function (gid) {
      var has = stepsFor(gid, null).length || (d.items[gid] && d.items[gid].tip);
      if (!has) return;
      els[gid].classList.add("story-pick");
      els[gid].addEventListener("click", function () { pick(gid, null); });
    });
    Array.prototype.forEach.call(svg.querySelectorAll(".ifig-pt[data-gid]"), function (c) {
      c.addEventListener("click", function () { pick(c.getAttribute("data-gid"), Number(c.getAttribute("data-idx"))); });
    });
  }

  /* ------------------------------------------------------------------ error persistence, real samples */

  function initPersistDemo() {
    var root = $("pdemo"), data = window.PERSIST;
    if (!root || !data || !data.length) return;
    var tabs = $("pd-tabs"), prompt = $("pd-prompt"), table = $("pd-table"), edit = $("pd-edit");
    var ex = 0, cells = [];
    // phases: 0..5 reveal samples, 6 = all samples missed it, 7.. = hybrid stream steps
    function build() {
      var e = data[ex];
      prompt.textContent = "“" + e.prompt + "”";
      var nS = e.samples.length, nH = e.chain.length;
      var h = "<thead><tr><th class='pd-q'></th><th class='pd-group' colspan='" + nS + "'>" + nS +
        " parallel samples</th><th class='pd-gap'></th><th class='pd-group pd-hyb' colspan='" + nH +
        "'>hybrid stream: sample, then critic-guided edits</th></tr><tr><th class='pd-q'></th>";
      e.samples.forEach(function (s, i) { h += "<th class='pd-img' data-c='s" + i + "'><img alt='Parallel sample " + (i + 1) + "' src='" + s.src + "'></th>"; });
      h += "<th class='pd-gap'></th>";
      e.chain.forEach(function (s, i) { h += "<th class='pd-img pd-hyb' data-c='h" + i + "'><img alt='" + (i ? "Edit " + i : "Hybrid sample") + "' src='" + s.src + "'></th>"; });
      h += "</tr></thead><tbody>";
      e.questions.forEach(function (q, qi) {
        h += "<tr" + (qi === e.shared ? " class='pd-shared'" : "") + "><td class='pd-q'>" + escapeHtml(q) + "</td>";
        e.samples.forEach(function (s, i) { h += "<td data-c='s" + i + "' data-v='" + s.checks[qi] + "'></td>"; });
        h += "<td class='pd-gap'></td>";
        e.chain.forEach(function (s, i) { h += "<td data-c='h" + i + "' data-v='" + s.checks[qi] + "'></td>"; });
        h += "</tr>";
      });
      table.innerHTML = h + "</tbody>";
      Array.prototype.forEach.call(tabs.children, function (b, i) { b.classList.toggle("on", i === ex); });
    }
    function phases() { var e = data[ex]; return e.samples.length + 1 + e.chain.length; }
    function show(p) {
      var e = data[ex], nS = e.samples.length;
      Array.prototype.forEach.call(table.querySelectorAll("[data-c]"), function (c) {
        var col = c.dataset.c, idx = parseInt(col.slice(1), 10);
        var on = col[0] === "s" ? idx <= p : (p > nS && idx <= p - nS - 1);
        if (c.tagName !== "TD") c.classList.toggle("pd-on", on);
        if (c.tagName === "TD") c.textContent = on ? (c.dataset.v === "1" ? "✓" : "✗") : "";
        if (c.tagName === "TD") c.className = (on ? "pd-on " + (c.dataset.v === "1" ? "y" : "n") : "");
      });
      var q = "<b>" + escapeHtml(e.questions[e.shared]) + "</b>";
      var hstep = p - nS - 1;
      if (p < nS) edit.innerHTML = "Parallel sample " + (p + 1) + " of " + nS + ": the check " + q + " fails again" +
        (p ? " (" + (p + 1) + " of " + (p + 1) + " samples so far)." : ".");
      else if (p === nS) edit.innerHTML = "All " + nS + " samples miss the same constraint, so drawing more samples, or picking the best one, does not fix it.";
      else if (hstep === 0) edit.innerHTML = "The hybrid starts from a sample with the same error, and a critic reads the failed check.";
      else edit.innerHTML = "Edit " + hstep + ": “" + escapeHtml(e.chain[hstep].edit) + "”" +
        (hstep === e.chain.length - 1 ? " All checks now pass." : "");
    }
    var steps = [];
    function rebuildSteps() {
      steps.length = 0;
      for (var i = 0; i < phases(); i++) {
        var nS = data[ex].samples.length;
        steps.push({ text: "", ms: i === nS ? 3600 : (i === phases() - 1 ? 5200 : (i > nS ? 3800 : 1300)) });
      }
    }
    data.forEach(function (e, i) {
      var b = document.createElement("button");
      b.textContent = e.label;
      b.addEventListener("click", function () { ex = i; build(); rebuildSteps(); player.reset(steps); });
      tabs.appendChild(b);
    });
    build(); rebuildSteps();
    var player = makePlayer(root, $("pd-note"), steps, function (i) {
      show(i < 0 ? steps.length - 1 : i);
    }, { ms: 1300, hoverEl: table });
    root.querySelector(".story-dots").hidden = true;   // the table itself shows progress
    root.querySelector(".story-text").hidden = true;
  }

  /* ------------------------------------------------------------------ failure modes, tabbed */
  function initFailureTabs() {
    var root = $("qfail");
    if (!root) return;
    var buttons = root.querySelectorAll(".qf-tabs button"), panels = root.querySelectorAll(".qf-panel");
    Array.prototype.forEach.call(buttons, function (b) {
      b.addEventListener("click", function () {
        var q = b.getAttribute("data-q");
        Array.prototype.forEach.call(buttons, function (x) {
          var on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-selected", on ? "true" : "false");
        });
        Array.prototype.forEach.call(panels, function (pn) { pn.hidden = pn.getAttribute("data-q") !== q; });
      });
    });
  }

  /* ------------------------------------------------------------------ router demo */

  var ACTION_COLOR = { b16_hybrid_p8d1: "var(--parallel)", b16_hybrid_p4d3: "var(--hybrid)", b8_iterative: "var(--refine)" };

  function shapeName(a) { return a.streams + " &times; " + a.per_stream; }
  function longName(a) {
    return a.streams === 1 ? a.budget + " iterations" : a.streams + " parallel &times; " + a.per_stream + " iterations";
  }

  function shapeWords(a) {
    if (a.streams === 1) return a.budget + " iterative steps (one sample, then " + (a.budget - 1) + " edits)";
    return a.streams + " parallel streams of " + a.per_stream + " images (a sample, then " + (a.per_stream - 1) +
      (a.per_stream === 2 ? " edit)" : " edits)");
  }

  function initRouterDemo() {
    var root = $("rdemo"), R = window.ROUTER;
    if (!root || !R) return;
    var byId = {};
    R.actions.forEach(function (a) { byId[a.id] = a; });
    var fixed = byId[R.fixed], ex = 0, tabs = $("rd-tabs");
    var maxScore = 1.25;
    function pct(v) { return Math.max(0, Math.min(1, v / maxScore)) * 100; }

    function build() {
      var e = R.examples[ex];
      $("rd-prompt").innerHTML = "“" + escapeHtml(e.prompt) + "” <span class='rd-k'>k = " + e.k + "</span>";
      var best = Math.max.apply(null, R.actions.map(function (a) { return e.scores[a.id]; }));
      var h = "<div class='rd-budget'>Budget = " + fixed.budget + " image calls</div><div class='rd-head'>The nine allocations it can choose, as parallel &times; iterations</div>", last = null;
      R.actions.forEach(function (a) {
        if (a.budget !== last) { h += "<div class='rd-group'>" + (a.budget === fixed.budget ? "uses all " + a.budget + " image calls" : "uses " + a.budget + " of the " + fixed.budget + " image calls") + "</div>"; last = a.budget; }
        var s = e.scores[a.id], near = s >= best - R.epsilon;
        h += "<div class='rd-row' data-a='" + a.id + "' data-near='" + (near ? 1 : 0) + "'><span class='rd-name'>" + shapeName(a) +
          "</span><span class='rd-track'>" + (near ? "<span class='rd-band' style='left:" + pct(best - R.epsilon) + "%;width:" +
          (pct(best) - pct(best - R.epsilon)) + "%'></span>" : "") + "<span class='rd-bar' style='width:" + pct(s) +
          "%'></span></span><span class='rd-val'>" + s.toFixed(2) + "</span></div>";
      });
      h += "<div class='rd-legend'><span class='rd-swatch'></span>Shaded: within &epsilon; = " + R.epsilon.toFixed(2) +
        " of the top score. The router treats these allocations as ties and runs the cheapest one.</div>";
      $("rd-scores").innerHTML = h;
      var c = byId[e.chosen], g = "<div class='rd-alloc-title'>Runs " + longName(c) + "</div><div class='rd-grid'>";
      for (var i = 0; i < c.streams; i++) {
        g += "<div class='rd-stream'>";
        for (var j = 0; j < c.per_stream; j++) g += "<i class='" + (j ? "edit" : "sample") + "'></i>";
        g += "</div>";
      }
      if (c.budget < fixed.budget) g += "<div class='rd-unspent'>" + (fixed.budget - c.budget) + " of the 16 calls left unspent</div>";
      $("rd-alloc").innerHTML = g + "</div>";
      Array.prototype.forEach.call(tabs.children, function (b, i) { b.classList.toggle("on", i === ex); });
    }

    function show(phase) {
      var e = R.examples[ex], c = byId[e.chosen];
      root.classList.toggle("ph-scores", phase >= 0);
      root.classList.toggle("ph-near", phase >= 1);
      root.classList.toggle("ph-pick", phase >= 2);
      Array.prototype.forEach.call(root.querySelectorAll(".rd-row"), function (r) {
        r.classList.toggle("chosen", phase >= 2 && r.dataset.a === e.chosen);
      });
      var nearNames = R.actions.filter(function (a) {
        var best = Math.max.apply(null, R.actions.map(function (x) { return e.scores[x.id]; }));
        return e.scores[a.id] >= best - R.epsilon;
      }).map(function (a) { return longName(a); });
      var saved = Math.round((1 - c.cost / fixed.cost) * 100);
      if (phase === 0) $("rd-text").innerHTML = "Given the prompt and a budget of 16 image calls, the router scores all nine allocations, including cheaper ones that use only 4 or 8 calls.";
      else if (phase === 1) $("rd-text").innerHTML = (nearNames.length > 1 ? "Near the top score, within &epsilon; = " +
        R.epsilon.toFixed(2) + ", it treats " + nearNames.join(", ") + " as ties." :
        "Only " + nearNames[0] + " is within &epsilon; = " + R.epsilon.toFixed(2) + " of the top score.");
      else $("rd-text").innerHTML = (nearNames.length > 1 ? "It runs the cheapest of these: " : "It runs ") + shapeWords(c) +
        (saved > 0 ? ", about " + saved + "% less compute than the fixed hybrid (2 parallel &times; 8 iterations)." : ".");
    }

    var steps = [{ text: "", ms: 2600 }, { text: "", ms: 3200 }, { text: "", ms: 5200 }];
    var player = null;
    function apply(i) {
      if (i <= 0) {
        root.classList.remove("ph-scores", "ph-near", "ph-pick");
        build();
        void root.offsetWidth;   // let the score bars grow from zero
      }
      show(i < 0 ? 2 : i);
    }
    R.examples.forEach(function (e, i) {
      var b = document.createElement("button");
      b.innerHTML = "k = " + e.k + ": " + escapeHtml(e.prompt.length > 34 ? e.prompt.slice(0, 32) + "…" : e.prompt);
      b.addEventListener("click", function () { ex = i; player.reset(steps); });
      tabs.appendChild(b);
    });
    player = makePlayer(root, $("rd-note"), steps, apply, { hoverEl: $("rd-scores") });
    root.querySelector(".story-dots").hidden = true;
    root.querySelector(".story-text").hidden = true;

  }

  /* ------------------------------------------------------------------ Fig. 2 data: sweep across the budget */

  var sweep = null;

  var MAIN = ["Parallel sampling", "Step-by-step", "Iterative refinement", "Hybrid (parallel + iter refine)"];
  function shortName(n) { return n === "Hybrid (parallel + iter refine)" ? "the hybrid" : n === "Parallel sampling" ? "parallel sampling" : n.toLowerCase(); }
  function cap(t) { return t.charAt(0).toUpperCase() + t.slice(1); }

  // What to notice as the budget (or k) grows, in a few spans: where the strategies are tied, then where
  // refinement-based strategies pull ahead. Spans and text are computed from the data.
  function chartSteps() {
    var data = DATA[chart.model][chart.view], cx = chart.view === "complexity", ticks = cx ? KS : BUDGETS;
    var info = ticks.map(function (t, i) {
      var v = {};
      MAIN.forEach(function (n) { v[n] = data[n][i]; });
      var names = MAIN.slice().sort(function (a, b) { return v[b] - v[a]; });
      var top = v[names[0]], low = v[names[names.length - 1]];
      return { t: t, v: v, lead: names[0], top: top, low: low, par: v["Parallel sampling"], spread: top - low,
               close: top - low <= 2.5, gap: top - v["Parallel sampling"] };
    });
    // runs of tied ticks, then the rest split into at most two spans
    var spans = [], i = 0;
    while (i < info.length) {
      var j = i;
      while (j + 1 < info.length && info[j + 1].close === info[i].close) j++;
      var n = j - i + 1;
      if (!info[i].close && n > 2) {
        var cut = i + Math.floor(n / 2) - 1;
        spans.push([i, cut]); spans.push([cut + 1, j]);
      } else spans.push([i, j]);
      i = j + 1;
    }
    var unit = cx ? "k = " : "B = ";
    function range(a, b) { return unit + ticks[a] + (a === b ? "" : "&ndash;" + ticks[b]); }
    var out = spans.map(function (sp) {
      var a = sp[0], b = sp[1], part = info.slice(a, b + 1), last = info[b];
      var leads = {};
      part.forEach(function (x) { leads[x.lead] = 1; });
      var leadNames = Object.keys(leads);
      var who = leadNames.length === 1 ? shortName(leadNames[0]) :
        (leadNames.every(function (n) { return n === "Iterative refinement" || n === "Hybrid (parallel + iter refine)"; })
          ? "iterative refinement and the hybrid" : "refinement-based strategies");
      var say;
      if (part[0].close) {
        var mx = Math.max.apply(null, part.map(function (x) { return x.spread; }));
        say = "all four strategies are within " + mx.toFixed(1) + " points of each other.";
      } else if (leadNames.length === 1 && leadNames[0] === "Parallel sampling") {
        say = "parallel sampling is ahead.";
      } else {
        var g0 = part[0].gap, g1 = last.gap;
        say = (leadNames.length === 1 ? who + " leads" : who + " lead") + " parallel sampling by " +
          (part.length === 1 ? g0.toFixed(1) + " points" :
            (part.every(function (x, k) { return !k || x.gap >= part[k - 1].gap; })
              ? g0.toFixed(1) + " &rarr; " + g1.toFixed(1) + " points"
              : Math.min.apply(null, part.map(function (x) { return x.gap; })).toFixed(1) + "&ndash;" +
                Math.max.apply(null, part.map(function (x) { return x.gap; })).toFixed(1) + " points")) +
          " (" + last.top.toFixed(1) + "% vs. " + last.par.toFixed(1) + "% at " + unit + last.t + ").";
      }
      return { start: a, end: b, ms: 5200, text: "<b>" + range(a, b) + (cx ? "" : " calls") + ":</b> " + say,
               callout: { close: last.close, spread: Math.max.apply(null, part.map(function (x) { return x.spread; })),
                          lead: last.lead, gap: last.gap, top: last.top, low: last.low, par: last.par } };
    });
    chart.spans = out;
    return out;
  }

  function initSweep() {
    var wrap = document.querySelector("#results .chart-wrap");
    if (!wrap) return;
    sweep = makePlayer(wrap.parentNode, $("chart-legend"), chartSteps(), function (i) { chart.reveal = i < 0 ? null : chart.spans[i]; revealChart(); },
                       { hoverEl: wrap, ms: 2600 });
    wrap.addEventListener("mouseenter", function () { chart.reveal = null; revealChart(); });
    wrap.addEventListener("mouseleave", function () { chart.reveal = sweep.state.i < 0 ? null : chart.spans[sweep.state.i]; revealChart(); });
  }

  /* ------------------------------------------------------------------ BibTeX */

  function initCopy() {
    Array.prototype.forEach.call(document.querySelectorAll("button.copy[data-copy]"), function (btn) {
      btn.addEventListener("click", function () {
        var text = $(btn.getAttribute("data-copy")).textContent;
        var done = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = "Copy"; }, 1500); };
        var fail = function () { var r = document.createRange(); r.selectNodeContents($(btn.getAttribute("data-copy"))); var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); };
        if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, fail); else fail();
      });
    });
  }

  initExplorer();
  initChart();
  initSweep();
  initFigures();
  initPersistDemo();
  initFailureTabs();
  initRouterDemo();
  initOverview();
  initCopy();
})();
