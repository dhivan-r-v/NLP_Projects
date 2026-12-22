import { api } from "../api.js";
import { productCard } from "../components/product.js";
import { el } from "../dom.js";
import { formatNumber } from "../format.js";
import { urlFor } from "../router.js";

const PAGE_SIZE = 24;

function departmentList(departments, current) {
  const item = (label, count, url, selected) => el("li", {},
    el("a", { href: url, "data-link": true, "aria-current": selected ? "true" : null },
      el("span", {}, label), el("span", { class: "count" }, formatNumber(count))));
  const total = departments.reduce((sum, department) => sum + department.count, 0);
  return el("nav", { "aria-label": "Departments" },
    el("h2", {}, "Departments"),
    el("ul", { class: "departments" },
      item("All products", total, "/", !current),
      departments.map(({ name, count }) => item(name, count, urlFor({ department: name }), name === current))));
}

export async function browseView({ department }, signal) {
  const load = (offset, abort) => api.products({ department, offset, limit: PAGE_SIZE }, abort);
  const [departments, first] = await Promise.all([api.departments(signal), load(0, signal)]);

  const grid = el("ul", { class: "grid" }, first.products.map((product) => productCard(product)));
  const more = el("button", { class: "more", type: "button", hidden: first.total <= PAGE_SIZE }, "Show more");
  more.addEventListener("click", async () => {
    more.disabled = true;
    try {
      const next = await load(grid.children.length);
      grid.append(...next.products.map((product) => productCard(product)));
      more.hidden = grid.children.length >= next.total;
      more.textContent = "Show more";
    } catch {
      more.textContent = "Could not load more. Try again";
    }
    more.disabled = false;
  });

  return {
    title: department ?? "All products",
    panel: departmentList(departments, department),
    content: [
      el("div", { class: "content-head" }, el("div", {},
        el("h1", {}, department ?? "All products"),
        el("p", {}, first.total
          ? "Most reviewed first. Choose a product to see the ones most like it."
          : "There are no products in this department."))),
      grid,
      more,
    ],
  };
}
