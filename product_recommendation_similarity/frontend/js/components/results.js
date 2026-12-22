import { el } from "../dom.js";
import { navigate, urlFor } from "../router.js";
import { productCard } from "./product.js";

function countPicker(limit, params) {
  const select = el("select", { id: "result-count", onchange: () => navigate(urlFor({ ...params, n: select.value })) },
    [10, 20, 50].map((n) => el("option", { value: n, selected: n === limit }, String(n))));
  return el("div", { class: "count-picker" }, el("label", { for: "result-count" }, "Show"), select);
}

export function rankedResults({ title, note, results, limit, params }) {
  return [
    el("div", { class: "content-head" },
      el("div", {}, el("h1", {}, title), el("p", {}, note)),
      countPicker(limit, params)),
    el("ol", { class: "grid" }, results.map((product, i) => productCard(product, i + 1))),
  ];
}
