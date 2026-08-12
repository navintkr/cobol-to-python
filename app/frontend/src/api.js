// Tiny fetch wrapper. Same-origin: the SPA is served by the FastAPI app,
// so API calls are relative ('/api/...').
const base = import.meta.env.VITE_API_BASE ?? ''

async function request(path, options = {}) {
  const res = await fetch(base + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      detail = (await res.json()).detail ?? detail
    } catch {
      /* ignore */
    }
    throw new Error(detail)
  }
  return res.status === 204 ? null : res.json()
}

export const api = {
  listParts: () => request('/api/parts'),
  getPart: (n) => request(`/api/parts/${n}`),
  addPart: (part) => request('/api/parts', { method: 'POST', body: JSON.stringify(part) }),
  issue: (n, quantity, reference) =>
    request(`/api/parts/${n}/issue`, {
      method: 'POST',
      body: JSON.stringify({ quantity, reference }),
    }),
  receive: (n, quantity, reference) =>
    request(`/api/parts/${n}/receive`, {
      method: 'POST',
      body: JSON.stringify({ quantity, reference }),
    }),
  reorderReport: () => request('/api/parts/reorder-report'),
}
