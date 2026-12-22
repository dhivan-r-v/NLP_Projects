// The address bar holds the state, so results can be bookmarked and the
// browser's back button works:
//   /?product=3   /?q=running+shoes&n=20   /?department=Music

export function currentRoute() {
  const params = new URLSearchParams(location.search);
  const limit = [10, 20, 50].includes(Number(params.get("n"))) ? Number(params.get("n")) : 10;
  if (params.has("product")) return { view: "similar", id: params.get("product"), limit };
  if (params.get("q")?.trim()) return { view: "search", query: params.get("q").trim(), limit };
  return { view: "browse", department: params.get("department") };
}

export function urlFor(params) {
  const query = new URLSearchParams(params).toString();
  return query ? `/?${query}` : "/";
}

let onChange = () => {};

export function navigate(url) {
  history.pushState(null, "", url);
  onChange({ fromLink: true });
}

export function startRouter(callback) {
  onChange = callback;
  addEventListener("popstate", () => onChange({ fromLink: false }));
  document.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-link]");
    const newTab = event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0;
    if (!link || newTab) return;
    event.preventDefault();
    navigate(link.getAttribute("href"));
  });
  onChange({ fromLink: false });
}
