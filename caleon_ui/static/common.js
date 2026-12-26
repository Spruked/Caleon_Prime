// All server text is inserted with textContent, never as HTML.
const $ = (id) => document.getElementById(id);
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}
async function api(path, { body, json, token } = {}) {
  const headers = {};
  if (token) headers["X-Admin-Token"] = token;
  const options = { headers };
  if (body !== undefined || json !== undefined) {
    options.method = "POST";
    headers["X-Caleon"] = "1";
    if (json !== undefined) headers["Content-Type"] = "application/json";
    options.body = json !== undefined ? JSON.stringify(json) : body;
  }
  const response = await fetch(path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `request failed (${response.status})`);
  return data;
}
