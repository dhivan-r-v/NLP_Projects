import { api } from "../api.js";
import { photo, price } from "../components/product.js";
import { rankedResults } from "../components/results.js";
import { el } from "../dom.js";
import { formatRating } from "../format.js";

function productPanel(product) {
  const facts = [
    ["Department", product.department],
    ["Category", product.category],
    ["Rating", formatRating(product)],
    ["Product ID", String(product.id)],
  ].filter(([, value]) => value);
  return el("div", { class: "panel-product" },
    photo(product),
    el("div", {},
      el("h2", {}, product.name),
      price(product),
      el("dl", { class: "facts" }, facts.map(([term, value]) => [el("dt", {}, term), el("dd", {}, value)]).flat()),
      el("a", { class: "outlink", href: product.link, target: "_blank", rel: "noopener noreferrer" }, "View on Amazon")));
}

export async function similarView({ id, limit }, signal) {
  const { product, results } = await api.similar(id, limit, signal);
  return {
    title: product.name,
    panel: productPanel(product),
    content: rankedResults({
      title: "Most similar products",
      note: "Ranked by closeness of meaning. 1.000 is the highest possible score.",
      results,
      limit,
      params: { product: product.id },
    }),
  };
}
