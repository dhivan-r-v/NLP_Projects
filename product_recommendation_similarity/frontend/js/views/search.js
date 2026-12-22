import { api } from "../api.js";
import { rankedResults } from "../components/results.js";
import { el } from "../dom.js";

function wordList(title, words, kind) {
  if (!words.length) return null;
  return el("div", {}, el("h2", {}, title),
    el("ul", { class: `words ${kind}` }, words.map((word) => el("li", {}, el("span", {}, word)))));
}

export async function searchView({ query, limit }, signal) {
  const found = await api.search(query, limit, signal);
  const panel = el("div", {},
    el("p", { class: "query" }, query),
    wordList("Words used", found.known_words, "known"),
    wordList("Words the model doesn't know, ignored", found.unknown_words, "unknown"));

  const content = found.results.length
    ? rankedResults({
      title: "Closest products",
      note: "Ranked by closeness of meaning. 1.000 is the highest possible score.",
      results: found.results,
      limit,
      params: { q: query },
    })
    : [el("div", { class: "message" },
      el("h1", {}, "No match for this search"),
      el("p", {}, "The model doesn't know any of these words. Check the spelling, or describe the product with more common words."))];
  return { title: query, panel, content };
}
