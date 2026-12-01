// NewsDesk — editor triage UI
const state = {
  view: "new",        // new | review | approved | spiked
  category: null,     // desk filter
  q: "",
  meta: null,
  stats: null,
};

const $ = (sel) => document.querySelector(sel);
const CAT_COLOR = (c) => `var(--c-${c}, #777)`;
const VIEW_TITLES = { new: "Inbox", review: "Needs review", approved: "Approved", spiked: "Spiked" };

// ---------- helpers ----------
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (ch) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));

const safeUrl = (u) => (/^https?:\/\//i.test(u || "") ? u : "#");

const pct = (x) => `${Math.round(x * 100)}%`;

function timeAgo(iso) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let msg = res.statusText;
    try { msg = (await res.json()).detail || msg; } catch {}
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return res.json();
}

let toastTimer;
function toast(msg, isError = false) {
  const el = $("#toast");
  el.textContent = msg;
  el.className = "toast" + (isError ? " error" : "");
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), 3200);
}

function scoreBars(scores) {
  return Object.entries(scores)
    .sort((a, b) => b[1] - a[1])
    .map(([c, p]) => `
      <span class="name">${esc(c)}</span>
      <span class="bar"><i style="width:${pct(p)};background:${CAT_COLOR(c)}"></i></span>
      <span class="pct">${pct(p)}</span>`)
    .join("");
}

// ---------- sidebar ----------
function renderSidebar() {
  const { meta, stats } = state;
  if (!meta || !stats) return;

  document.querySelectorAll("#queue-nav .side-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === state.view);
  });
  $('[data-count="new"]').textContent = stats.status.new || 0;
  $('[data-count="review"]').textContent = stats.needs_review || 0;
  $('[data-count="approved"]').textContent = stats.status.approved || 0;
  $('[data-count="spiked"]').textContent = stats.status.spiked || 0;
  $("#m-corrected").textContent = stats.corrected || 0;

  // Desk counts follow the current queue (inbox counts in Inbox, etc.)
  const key = state.view === "review" ? "new" : state.view;
  const desks = [`<button class="side-item ${state.category ? "" : "active"}" data-cat="">
      <span class="label">All desks</span></button>`];
  for (const c of meta.categories) {
    const n = stats.categories[c]?.[key] || 0;
    desks.push(`<button class="side-item ${state.category === c ? "active" : ""}" data-cat="${esc(c)}">
      <span class="label"><span class="dot" style="background:${CAT_COLOR(c)}"></span>${esc(c)}</span>
      <span class="count">${n}</span></button>`);
  }
  $("#desk-nav").innerHTML = desks.join("");

  // Distribution bar across desks for this queue
  const total = meta.categories.reduce((s, c) => s + (stats.categories[c]?.[key] || 0), 0);
  $("#desk-bar").innerHTML = total
    ? meta.categories.map((c) => {
        const n = stats.categories[c]?.[key] || 0;
        return n ? `<span title="${esc(c)}: ${n}" style="width:${(n / total) * 100}%;background:${CAT_COLOR(c)}"></span>` : "";
      }).join("")
    : "";

  const lf = meta.last_fetch;
  $("#last-fetch").textContent = lf ? `Last fetch ${timeAgo(lf.started_at)} · +${lf.added} new` : "Never fetched";
  $("#feed-info").textContent =
    `${meta.feeds.length} feeds · auto-fetch every ${meta.fetch_interval_min} min · review below ${pct(meta.review_threshold)} confidence`;
}

// ---------- list ----------
function cardHtml(a) {
  const review = a.status === "new" && !a.editor_category && a.confidence < state.meta.review_threshold;
  const options = state.meta.categories
    .map((c) => `<option value="${esc(c)}" ${c === a.category ? "selected" : ""}>${esc(c)}${c === a.predicted_category ? " (model)" : ""}</option>`)
    .join("");

  const flags = [];
  if (review) flags.push(`<span class="flag">⚑ Needs review</span>`);
  if (a.editor_category) flags.push(`<span class="flag-edit">✎ Rerouted from ${esc(a.predicted_category)}</span>`);
  if (a.status !== "new") flags.push(`<span class="status-pill">${esc(a.status)}</span>`);

  const actions = a.status === "new"
    ? `<div class="row">
         <button class="btn btn-sm btn-approve" data-act="approved">Approve</button>
         <button class="btn btn-sm btn-spike" data-act="spiked">Spike</button>
       </div>`
    : `<button class="btn btn-sm btn-ghost" data-act="new">Back to inbox</button>`;

  return `
  <article class="card ${review ? "review" : ""}" data-id="${a.id}" style="--cat:${CAT_COLOR(a.category)}">
    <div class="card-main">
      <div class="card-meta">
        <span class="chip">${esc(a.category)}</span>
        <span class="conf" title="Model confidence for ${esc(a.predicted_category)}">
          <span class="conf-bar"><i style="width:${pct(a.confidence)};background:${CAT_COLOR(a.predicted_category)}"></i></span>${pct(a.confidence)}
        </span>
        <span>·</span><span>${esc(a.source)}</span>
        <span>·</span><span>${timeAgo(a.published || a.fetched_at)}</span>
        ${flags.join("")}
      </div>
      <h3><a href="${esc(safeUrl(a.link))}" target="_blank" rel="noopener noreferrer">${esc(a.title)}</a></h3>
      ${a.summary ? `<p class="summary">${esc(a.summary)}</p>` : ""}
    </div>
    <div class="card-actions">
      <select data-act="route" aria-label="Route to desk">${options}</select>
      ${actions}
    </div>
    <details class="why">
      <summary>Why this desk?</summary>
      <div class="scores">${scoreBars(a.scores)}</div>
    </details>
  </article>`;
}

let listReq = 0;
async function loadList() {
  const id = ++listReq;
  const params = new URLSearchParams();
  if (state.view === "review") { params.set("status", "new"); params.set("review", "true"); }
  else params.set("status", state.view);
  if (state.category) params.set("category", state.category);
  if (state.q) params.set("q", state.q);

  const items = await api(`/api/articles?${params}`);
  if (id !== listReq) return; // a newer request superseded this one

  $("#view-title").textContent = state.category ? `${VIEW_TITLES[state.view]} · ${state.category}` : VIEW_TITLES[state.view];
  $("#view-sub").textContent = `${items.length} ${items.length === 1 ? "story" : "stories"}${state.q ? ` matching “${state.q}”` : ""}`;

  $("#list").innerHTML = items.length
    ? items.map(cardHtml).join("")
    : `<div class="empty"><strong>Nothing here</strong>${state.view === "new" ? "Hit “Fetch now” to pull the latest wire." : "No stories in this queue yet."}</div>`;
}

async function refresh() {
  try {
    const [meta, stats] = await Promise.all([api("/api/meta"), api("/api/stats")]);
    state.meta = meta;
    state.stats = stats;
    renderSidebar();
    await loadList();
  } catch (e) {
    toast(`Could not load: ${e.message}`, true);
  }
}

async function refreshCounts() {
  const [meta, stats] = await Promise.all([api("/api/meta"), api("/api/stats")]);
  state.meta = meta;
  state.stats = stats;
  renderSidebar();
}

// ---------- actions ----------
function removeCard(card) {
  card.classList.add("leaving");
  setTimeout(() => {
    card.remove();
    const left = document.querySelectorAll("#list .card").length;
    $("#view-sub").textContent = `${left} ${left === 1 ? "story" : "stories"}`;
    if (!left) loadList();
  }, 250);
}

async function updateArticle(card, body) {
  const id = card.dataset.id;
  try {
    const a = await api(`/api/articles/${id}`, { method: "PATCH", body: JSON.stringify(body) });

    const stillFits =
      (state.view === "review" ? a.status === "new" && !a.editor_category && a.confidence < state.meta.review_threshold
                               : a.status === state.view) &&
      (!state.category || a.category === state.category);

    if (stillFits) {
      card.outerHTML = cardHtml(a);
    } else {
      removeCard(card);
    }

    if (body.status === "approved") toast(`Approved → ${a.category} desk`);
    else if (body.status === "spiked") toast("Story spiked");
    else if (body.status === "new") toast("Moved back to inbox");
    else if (body.category) toast(`Rerouted to ${a.category}`);

    refreshCounts();
  } catch (e) {
    toast(e.message, true);
  }
}

$("#list").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  updateArticle(btn.closest(".card"), { status: btn.dataset.act });
});

$("#list").addEventListener("change", (e) => {
  if (e.target.matches("select[data-act='route']")) {
    updateArticle(e.target.closest(".card"), { category: e.target.value });
  }
});

$("#queue-nav").addEventListener("click", (e) => {
  const b = e.target.closest("[data-view]");
  if (!b) return;
  state.view = b.dataset.view;
  renderSidebar();
  loadList();
});

$("#desk-nav").addEventListener("click", (e) => {
  const b = e.target.closest("[data-cat]");
  if (!b) return;
  state.category = b.dataset.cat || null;
  renderSidebar();
  loadList();
});

let searchTimer;
$("#search").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { state.q = e.target.value.trim(); loadList(); }, 250);
});

$("#fetch-now").addEventListener("click", async () => {
  const btn = $("#fetch-now");
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner"></span><span class="btn-label">Fetching…</span>`;
  try {
    const r = await api("/api/fetch", { method: "POST" });
    if (r.skipped) toast(r.reason);
    else {
      const errs = r.errors.length ? ` · ${r.errors.length} feed(s) failed` : "";
      toast(`${r.added} new ${r.added === 1 ? "story" : "stories"} routed (${r.fetched} checked)${errs}`, r.errors.length > 0 && r.added === 0);
    }
    await refresh();
  } catch (e) {
    toast(`Fetch failed: ${e.message}`, true);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span class="btn-label">Fetch now</span>`;
  }
});

// ---------- classify dialog ----------
const dialog = $("#classify-dialog");
$("#classify-open").addEventListener("click", () => {
  $("#c-result").hidden = true;
  dialog.showModal();
  $("#c-title").focus();
});

$("#c-submit").addEventListener("click", async () => {
  const title = $("#c-title").value.trim();
  const text = $("#c-text").value.trim();
  if (!title && !text) { toast("Enter a headline or some text", true); return; }

  const btn = $("#c-submit");
  btn.disabled = true;
  try {
    const r = await api("/api/classify", { method: "POST", body: JSON.stringify({ title, text }) });
    const out = $("#c-result");
    out.innerHTML = `
      <div class="verdict" style="--cat:${CAT_COLOR(r.category)}">
        Routes to <span class="chip">${esc(r.category)}</span>
        <span class="muted">${pct(r.confidence)} confidence</span>
        ${r.needs_review ? `<span class="flag">⚑ Low confidence — check it</span>` : ""}
      </div>
      <div class="scores">${scoreBars(r.scores)}</div>`;
    out.hidden = false;
  } catch (e) {
    toast(e.message, true);
  } finally {
    btn.disabled = false;
  }
});

// ---------- boot ----------
refresh();
setInterval(() => refreshCounts().catch(() => {}), 60_000);
