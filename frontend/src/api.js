// api.js  -  one small helper to talk to the backend.
// It throws a readable error if something is wrong, so the page can show it.
export async function get(path) {
  let response;
  try {
    response = await fetch(path);
  } catch {
    throw new Error("Cannot reach the backend. Is it running?  (cd backend && npm start)");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}
