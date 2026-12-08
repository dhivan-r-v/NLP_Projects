(() => {
  "use strict";

  const SAMPLES = {
    confidentiality: "Each party shall hold in strict confidence all Confidential Information received from the other party and shall not disclose such information to any third party without the prior written consent of the disclosing party, except to its employees and advisors who need to know such information for the purposes of this Agreement.",
    termination: "Either party may terminate this Agreement upon thirty (30) days' written notice to the other party if the other party materially breaches any of its obligations hereunder and fails to cure such breach within the notice period.",
    salary: "During the Employment Period, the Executive shall receive an annual base salary of $275,000, payable in regular installments in accordance with the Company's customary payroll practices, which may be increased from time to time by the Board.",
    severability: "If any term or provision of this Agreement is held to be invalid, illegal or unenforceable in any jurisdiction, such invalidity shall not affect any other term or provision of this Agreement, which shall remain in full force and effect.",
    indemnity: "The Company shall indemnify and hold harmless the Purchaser and its officers, directors and agents from and against any and all losses, claims, damages and liabilities arising out of any breach of the representations made by the Company herein.",
  };

  const HISTORY_KEY = "cse.history";
  const HISTORY_MAX = 6;

  const $ = (id) => document.getElementById(id);
  const el = {
    clause: $("clause"), counter: $("counter"), submit: $("submit"), clear: $("clear"),
    samples: $("samples"), copy: $("copy-json"),
    history: $("history"), historyList: $("history-list"), typeIndex: $("type-index"),
    empty: $("state-empty"), loading: $("state-loading"), error: $("state-error"), result: $("state-result"),
    errorBody: $("error-body"),
    label: $("r-label"), conf: $("r-conf"), confBar: $("r-conf-bar"),
    sim: $("r-sim"), simBar: $("r-sim-bar"), simNote: $("r-sim-note"),
    coverage: $("r-coverage"), candidates: $("r-candidates"), matches: $("r-matches"),
  };

  let lastResult = null;
  let inFlight = null;

  // ---- helpers -----------------------------------------------------
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const pct = (x) => `${(x * 100).toFixed(1)}%`;
  const fixed = (x) => x.toFixed(3);
  const wordCount = (s) => (s.trim() ? s.trim().split(/\s+/).length : 0);

  function similarityNote(s) {
    if (s >= 0.9) return "Very close to a reference clause";
    if (s >= 0.75) return "Close match";
    if (s >= 0.5) return "Loose match, review the nearest clauses";
    return "Weak match, the type may be unreliable";
  }

  function showState(name) {
    for (const key of ["empty", "loading", "error", "result"]) el[key].hidden = key !== name;
    el.copy.hidden = name !== "result";
  }

  function toast(message) {
    let node = document.querySelector(".toast");
    if (!node) {
      node = document.createElement("div");
      node.className = "toast";
      node.setAttribute("role", "status");
      document.body.appendChild(node);
    }
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(node._t);
    node._t = setTimeout(() => node.classList.remove("show"), 1600);
  }

  // ---- type index (exact labels from the model) --------------------
  function renderTypeIndex() {
    let classes = [];
    try { classes = JSON.parse($("class-data").textContent); } catch { /* ignore */ }
    el.typeIndex.innerHTML = classes.map((c) => `<li>${escapeHtml(c)}</li>`).join("");
  }

  // ---- history -----------------------------------------------------
  function readHistory() {
    try { return JSON.parse(localStorage.getItem(HISTORY_KEY)) || []; } catch { return []; }
  }
  function pushHistory(text, type) {
    const items = readHistory().filter((h) => h.text !== text);
    items.unshift({ text, type });
    localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, HISTORY_MAX)));
    renderHistory();
  }
  function renderHistory() {
    const items = readHistory();
    el.history.hidden = items.length === 0;
    el.historyList.innerHTML = items.map((h, i) => `
      <li><button type="button" data-i="${i}">
        <span class="h-text">${escapeHtml(h.text)}</span>
        <span class="h-type">${escapeHtml(h.type)}</span>
      </button></li>`).join("");
  }

  // ---- render result -----------------------------------------------
  function render(d) {
    lastResult = d;
    const top = d.predicted_class;

    el.label.textContent = top;
    el.conf.textContent = pct(d.confidence);
    el.sim.textContent = fixed(d.similarity_score);
    el.simNote.textContent = similarityNote(d.similarity_score);
    el.coverage.textContent =
      `${d.words_used} of ${d.words_total} tokens after preprocessing were found in the model vocabulary.`;

    el.confBar.style.width = "0";
    el.simBar.style.width = "0";
    requestAnimationFrame(() => {
      el.confBar.style.width = pct(d.confidence);
      el.simBar.style.width = pct(Math.max(0, d.similarity_score));
    });

    el.candidates.innerHTML = d.class_scores.map((c) => `
      <tr class="${c.clause_type === top ? "top" : ""}">
        <td><div class="cand-name">
          <code>${escapeHtml(c.clause_type)}</code>
          <div class="cand-bar"><span style="width:${(c.confidence * 100).toFixed(1)}%"></span></div>
        </div></td>
        <td class="num">${pct(c.confidence)}</td>
        <td class="num">${fixed(c.similarity_score)}</td>
      </tr>`).join("");

    el.matches.innerHTML = d.similar_clauses.map((m) => `
      <li><div>
        <div class="match-head">
          <span class="match-type ${m.clause_type === top ? "same" : ""}">${escapeHtml(m.clause_type)}</span>
          <span class="match-score">${fixed(m.score)}</span>
        </div>
        <p class="match-text">${escapeHtml(m.clause_text)}</p>
        <button type="button" class="match-toggle" hidden>Show full clause</button>
      </div></li>`).join("");

    showState("result");

    // Only offer "show full clause" where the text is actually clamped
    el.matches.querySelectorAll(".match-text").forEach((p) => {
      if (p.scrollHeight > p.clientHeight + 2) p.nextElementSibling.hidden = false;
    });
  }

  // ---- request -----------------------------------------------------
  async function classify() {
    const text = el.clause.value.trim();
    if (!text) { el.clause.focus(); return; }

    inFlight?.abort();
    inFlight = new AbortController();
    el.submit.disabled = true;
    showState("loading");

    try {
      const res = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
        signal: inFlight.signal,
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : `The server returned ${res.status}.`);
      }
      render(data);
      pushHistory(text, data.predicted_class);
    } catch (err) {
      if (err.name === "AbortError") return;
      el.errorBody.textContent = err.message === "Failed to fetch"
        ? "The server could not be reached. Check that the API is running."
        : err.message;
      showState("error");
    } finally {
      el.submit.disabled = false;
    }
    revealOutput();
  }

  // Single-column layout: bring the analysis pane into view once it has content
  function revealOutput() {
    if (!window.matchMedia("(max-width: 860px)").matches) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    requestAnimationFrame(() => {
      document.querySelector(".pane-output").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    });
  }

  // ---- events ------------------------------------------------------
  function updateCounter() {
    const n = wordCount(el.clause.value);
    el.counter.textContent = `${n} ${n === 1 ? "word" : "words"}`;
  }

  el.clause.addEventListener("input", updateCounter);
  el.clause.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); classify(); }
  });
  el.submit.addEventListener("click", classify);

  el.clear.addEventListener("click", () => {
    el.clause.value = "";
    updateCounter();
    showState("empty");
    el.clause.focus();
  });

  el.samples.addEventListener("click", (e) => {
    const key = e.target.closest("[data-sample]")?.dataset.sample;
    if (!key) return;
    el.clause.value = SAMPLES[key];
    el.samples.open = false;
    updateCounter();
    classify();
  });
  document.addEventListener("click", (e) => {
    if (el.samples.open && !el.samples.contains(e.target)) el.samples.open = false;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") el.samples.open = false;
  });

  el.historyList.addEventListener("click", (e) => {
    const i = e.target.closest("[data-i]")?.dataset.i;
    if (i === undefined) return;
    el.clause.value = readHistory()[Number(i)].text;
    updateCounter();
    classify();
  });

  el.matches.addEventListener("click", (e) => {
    const btn = e.target.closest(".match-toggle");
    if (!btn) return;
    const p = btn.previousElementSibling;
    const open = p.classList.toggle("open");
    btn.textContent = open ? "Show less" : "Show full clause";
  });

  el.copy.addEventListener("click", async () => {
    if (!lastResult) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(lastResult, null, 2));
      toast("Result copied as JSON");
    } catch {
      toast("Clipboard is not available");
    }
  });

  // ---- init --------------------------------------------------------
  renderTypeIndex();
  renderHistory();
  updateCounter();
})();
