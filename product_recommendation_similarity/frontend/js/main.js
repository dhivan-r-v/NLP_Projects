import { setupSearchBox } from "./components/searchBox.js";
import { el } from "./dom.js";
import { currentRoute, startRouter } from "./router.js";
import { browseView } from "./views/browse.js";
import { searchView } from "./views/search.js";
import { similarView } from "./views/similar.js";

const views = { browse: browseView, similar: similarView, search: searchView };
const page = document.getElementById("page");
const panel = document.getElementById("panel");
const content = document.getElementById("content");
const searchBox = setupSearchBox();
let request;

function errorView(error) {
  return {
    title: "Something went wrong",
    panel: "",
    content: [el("div", { class: "message" },
      el("h1", {}, "This page could not be loaded"),
      el("p", {}, error.message),
      el("p", {}, el("a", { href: "/", "data-link": true }, "Browse all products")))],
  };
}

async function render({ fromLink }) {
  request?.abort(); // a newer click replaces a slower, older one
  request = new AbortController();
  const { signal } = request;
  const route = currentRoute();
  searchBox.setText(route.query ?? "");
  page.classList.add("is-loading");

  let view;
  try {
    view = await views[route.view](route, signal);
  } catch (error) {
    if (signal.aborted) return;
    view = errorView(error);
  }
  if (signal.aborted) return;

  document.title = `${view.title} | Kaadugal`;
  panel.replaceChildren(el("div", { class: "panel-inner" }, view.panel));
  content.replaceChildren(...view.content);
  page.classList.remove("is-loading");
  if (fromLink) {
    scrollTo(0, 0);
    content.focus({ preventScroll: true });
  }
}

startRouter(render);
