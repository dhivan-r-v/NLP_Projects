import { api } from "../api.js";
import { el } from "../dom.js";
import { navigate, urlFor } from "../router.js";
import { photo } from "./product.js";

const TYPING_PAUSE_MS = 180;

export function setupSearchBox() {
  const form = document.getElementById("search-form");
  const input = document.getElementById("search-input");
  const list = document.getElementById("suggestions");
  let products = [];
  let active = -1;
  let timer;
  let request;

  function close() {
    clearTimeout(timer);
    request?.abort();
    products = [];
    active = -1;
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  }

  function setActive(index) {
    active = index;
    [...list.children].forEach((item, i) => item.setAttribute("aria-selected", String(i === active)));
    if (active < 0) {
      input.removeAttribute("aria-activedescendant");
    } else {
      input.setAttribute("aria-activedescendant", `suggestion-${active}`);
      list.children[active].scrollIntoView({ block: "nearest" });
    }
  }

  function choose(product) {
    close();
    input.value = "";
    navigate(urlFor({ product: product.id }));
  }

  async function load() {
    const text = input.value.trim();
    if (!text) return close();
    request?.abort();
    request = new AbortController();
    const { signal } = request;
    try {
      const found = await api.suggestions(text, signal);
      if (signal.aborted) return;
      products = found;
    } catch {
      return; // suggestions are optional; searching still works
    }
    list.replaceChildren(...products.map((product, i) => el("li", {
      id: `suggestion-${i}`,
      role: "option",
      "aria-selected": "false",
      onmousedown: (event) => event.preventDefault(), // keep focus in the input
      onclick: () => choose(product),
    }, photo(product), el("span", { class: "name" }, product.name), el("span", { class: "id" }, `ID ${product.id}`))));
    active = -1;
    list.hidden = products.length === 0;
    input.setAttribute("aria-expanded", String(products.length > 0));
  }

  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(load, TYPING_PAUSE_MS);
  });
  input.addEventListener("blur", close);
  input.addEventListener("keydown", (event) => {
    if (list.hidden) return;
    if (event.key === "ArrowDown") setActive((active + 1) % products.length);
    else if (event.key === "ArrowUp") setActive(active <= 0 ? products.length - 1 : active - 1);
    else if (event.key === "Escape") close();
    else return;
    event.preventDefault();
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (active >= 0) return choose(products[active]);
    const text = input.value.trim();
    close();
    if (text) navigate(urlFor({ q: text }));
  });

  return { setText: (text) => { input.value = text; } };
}
