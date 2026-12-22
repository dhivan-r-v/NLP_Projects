// Calls to the backend. Every function returns parsed JSON or throws an Error
// whose message can be shown to the user.

async function get(path, params = {}, signal) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined) query.set(key, value);
  }
  let response;
  try {
    response = await fetch(`/api${path}?${query}`, { signal });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("The server is not responding. Check that it is still running, then reload.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof body?.detail === "string" ? body.detail : "This request could not be completed.");
  }
  return body;
}

export const api = {
  departments: (signal) => get("/departments", {}, signal),
  products: ({ department, offset, limit }, signal) => get("/products", { department, offset, limit }, signal),
  similar: (id, limit, signal) => get(`/products/${encodeURIComponent(id)}/similar`, { limit }, signal),
  search: (q, limit, signal) => get("/search", { q, limit }, signal),
  suggestions: (q, signal) => get("/suggestions", { q }, signal),
};
