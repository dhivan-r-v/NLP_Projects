"use strict";

const $ = (id) => document.getElementById(id);
const form = $("form"), input = $("q"), kSelect = $("k"), goButton = $("go");
const resultsEl = $("results"), understoodEl = $("understood"), welcomeEl = $("welcome");
const seg = $("seg"), thumb = $("seg-thumb");

let method = "compare";
let requestId = 0;
const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/* ---------- small helpers (text only, never innerHTML, so results can't inject HTML) ---------- */
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function countUp(node, target, decimals = 0, suffix = "") {
  if (reducedMotion) { node.textContent = target.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix; return; }
  const start = performance.now(), duration = 900;
  const tick = (now) => {
    const t = Math.min(1, (now - start) / duration), eased = 1 - Math.pow(1 - t, 3);
    node.textContent = (target * eased).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
    if (t < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

/* ---------- header stats ---------- */
async function loadStats() {
  try {
    const response = await fetch("/api/stats");
    if (!response.ok) throw new Error((await response.json()).detail || response.statusText);
    const stats = await response.json();
    countUp($("stat-docs"), stats.documents);
    countUp($("stat-cats"), stats.categories.length);
    const key = `precision@${stats.k}`;
    if (stats.metrics) {
      const semantic = stats.metrics["FastText (semantic)"], keyword = stats.metrics["TF-IDF (keyword)"];
      if (semantic && key in semantic) countUp($("stat-sem"), semantic[key], 2);
      if (keyword && key in keyword) countUp($("stat-kw"), keyword[key], 2);
    }
    document.querySelectorAll(".stat-label").forEach((label) => {
      label.textContent = label.textContent.replace("@5", `@${stats.k}`);
    });
  } catch (error) {
    $("stat-docs").textContent = "model not loaded";
    showError(String(error.message || error));
  }
}

/* ---------- method switch with a sliding thumb ---------- */
function moveThumb() {
  const active = seg.querySelector("button.on");
  thumb.style.width = active.offsetWidth + "px";
  thumb.style.transform = `translateX(${active.offsetLeft - 4}px)`;
}
seg.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-method]");
  if (!button) return;
  seg.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b === button));
  method = button.dataset.method;
  moveThumb();
  if (input.value.trim()) runSearch();
});
window.addEventListener("resize", moveThumb);

/* ---------- rendering ---------- */
function showError(message) {
  welcomeEl.hidden = true;
  resultsEl.className = "results one";
  resultsEl.replaceChildren(el("div", "error", message));
}

function showSkeleton() {
  const columns = method === "compare" ? 2 : 1;
  resultsEl.className = "results " + (columns === 2 ? "two" : "one");
  const nodes = [];
  for (let c = 0; c < columns; c++) {
    const col = el("div", "col");
    for (let i = 0; i < 3; i++) {
      const skel = el("div", "skel");
      for (let j = 0; j < 4; j++) skel.appendChild(el("i"));
      col.appendChild(skel);
    }
    nodes.push(col);
  }
  resultsEl.replaceChildren(...nodes);
}

function renderUnderstood(data) {
  understoodEl.replaceChildren();
  if (!data.tokens.length) {
    understoodEl.append(el("span", "label", "No searchable words"),
      el("span", "note", "The query only contained stop words such as “the” or “of”. Add a more specific word."));
    understoodEl.hidden = false;
    return;
  }
  understoodEl.append(el("span", "label", "How the query was understood"));
  data.tokens.forEach((word, i) => {
    const token = el("span", "token" + (data.unseen.includes(word) ? " unseen" : ""), word);
    token.style.animationDelay = i * 60 + "ms";
    understoodEl.appendChild(token);
  });
  const note = data.unseen.length
    ? `Dashed words were not seen in training (${data.unseen.join(", ")}). FastText still builds their vectors from character pieces. Stop words were removed; the rest are averaged into one vector and compared by cosine similarity.`
    : "Stop words were removed. Each word becomes a vector, the vectors are averaged, and documents are ranked by cosine similarity.";
  understoodEl.appendChild(el("span", "note", note));
  understoodEl.hidden = false;
}

function buildCard(item, index, kind, queryCategory) {
  const card = el("article", "card" + (kind === "keyword" ? " kw" : ""));
  card.style.setProperty("--i", index);

  const top = el("div", "card-top");
  top.append(el("span", "rank", String(item.rank)),
    el("span", "cat" + (kind === "semantic" ? " hl" : ""), item.category),
    el("span", "spacer"), el("span", "score", "0.000"));
  const bar = el("div", "bar"), fill = el("i");
  bar.appendChild(fill);

  const body = el("p", null, item.text);
  body.style.display = "-webkit-box";
  body.style.webkitBoxOrient = "vertical";
  body.style.webkitLineClamp = "3";
  body.style.overflow = "hidden";

  card.append(top, bar, el("h3", null, item.title), body);

  if (item.text.length > 160) {
    const more = el("button", "more", "Show more");
    more.type = "button";
    more.addEventListener("click", () => {
      const open = body.style.webkitLineClamp === "3";
      body.style.webkitLineClamp = open ? "unset" : "3";
      more.textContent = open ? "Show less" : "Show more";
    });
    card.appendChild(more);
  }

  if (item.keywords.length) {
    const tags = el("div", "kws");
    item.keywords.slice(0, 5).forEach((word) => tags.appendChild(el("span", "kw-tag", word)));
    card.appendChild(tags);
  }

  const scoreNode = top.querySelector(".score");
  requestAnimationFrame(() => requestAnimationFrame(() => {
    fill.style.width = Math.max(2, Math.min(100, item.score * 100)) + "%";
  }));
  setTimeout(() => countUp(scoreNode, item.score, 3), index * 90 + 250);
  return card;
}

function buildColumn(kind, block, data) {
  const col = el("div", "col");
  const head = el("div", "col-head");
  const isSemantic = kind === "semantic";
  head.append(
    el("h2", isSemantic ? "" : "grey", isSemantic ? "Semantic search" : "Keyword baseline (TF-IDF)"),
    el("span", "meta" + (isSemantic ? "" : " grey"),
      `${block.count} result${block.count === 1 ? "" : "s"}` + (isSemantic ? ` · ${data.took_ms} ms` : "")));
  col.appendChild(head);

  if (block.count === 0) {
    const empty = el("div", "empty");
    empty.insertAdjacentHTML("afterbegin",
      '<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4M8 11h6"/></svg>');
    empty.append(
      el("strong", null, isSemantic ? "Nothing to rank" : "No documents share these words"),
      el("p", null, isSemantic
        ? "Try a longer description with at least one meaningful word."
        : "Keyword search only matches words that appear in the documents, so it returns nothing here. Semantic search can still find the topic."));
    col.appendChild(empty);
  } else {
    block.results.forEach((item, i) => col.appendChild(buildCard(item, i, kind)));
  }
  return col;
}

function render(data) {
  welcomeEl.hidden = true;
  renderUnderstood(data);
  const kinds = ["semantic", "keyword"].filter((kind) => data[kind]);
  resultsEl.className = "results " + (kinds.length === 2 ? "two" : "one");
  resultsEl.replaceChildren(...kinds.map((kind) => buildColumn(kind, data[kind], data)));
}

/* ---------- searching ---------- */
async function runSearch() {
  const query = input.value.trim();
  if (!query) return;
  const myId = ++requestId;
  goButton.classList.add("busy");
  goButton.disabled = true;
  showSkeleton();

  const params = new URLSearchParams({ q: query, top_k: kSelect.value, method });
  history.replaceState(null, "", "?" + new URLSearchParams({ q: query, k: kSelect.value, m: method }));
  try {
    const response = await fetch("/api/search?" + params);
    const data = await response.json();
    if (myId !== requestId) return;                 // a newer search already started
    if (!response.ok) throw new Error(Array.isArray(data.detail) ? data.detail[0].msg : data.detail);
    render(data);
  } catch (error) {
    if (myId === requestId) showError("Search failed: " + (error.message || error));
  } finally {
    if (myId === requestId) { goButton.classList.remove("busy"); goButton.disabled = false; }
  }
}

form.addEventListener("submit", (event) => { event.preventDefault(); runSearch(); });
$("examples").addEventListener("click", (event) => {
  const chip = event.target.closest(".chip");
  if (!chip) return;
  input.value = chip.textContent;
  runSearch();
});

/* ---------- start ---------- */
(function init() {
  const params = new URLSearchParams(location.search);
  if (["compare", "semantic", "keyword"].includes(params.get("m"))) {
    method = params.get("m");
    seg.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.method === method));
  }
  if (params.get("k") && [...kSelect.options].some((o) => o.value === params.get("k"))) kSelect.value = params.get("k");
  document.fonts && document.fonts.ready ? document.fonts.ready.then(moveThumb) : moveThumb();
  moveThumb();
  loadStats();
  if (params.get("q")) { input.value = params.get("q"); runSearch(); }
  else input.focus();
})();
