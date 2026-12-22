import { el } from "../dom.js";
import { formatPrice, formatRating } from "../format.js";
import { urlFor } from "../router.js";

export function photo(product) {
  const box = el("div", { class: "photo" });
  box.append(el("img", {
    src: product.image,
    alt: "",
    loading: "lazy",
    referrerpolicy: "no-referrer",
    onerror: () => box.replaceChildren("No photo"),
  }));
  return box;
}

export function price({ price: now, list_price: before }) {
  if (now === null) return el("p", { class: "price none" }, "Price not listed");
  const discounted = before !== null && before > now;
  return el("p", { class: "price" },
    formatPrice(now),
    discounted ? el("s", { "aria-label": `was ${formatPrice(before)}` }, formatPrice(before)) : null);
}

export function productCard(product, rank = null) {
  return el("li", {},
    el("a", { class: "product", href: urlFor({ product: product.id }), "data-link": true },
      rank === null ? null : el("div", { class: "match" },
        el("span", { class: "rank" }, String(rank)),
        el("span", { class: "score" }, `Similarity ${product.similarity.toFixed(3)}`)),
      photo(product),
      el("p", { class: "name", title: product.name }, product.name),
      price(product),
      el("p", { class: "meta" }, [product.category, formatRating(product)].filter(Boolean).join(" · "))));
}
