const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request('/api/health'),
  metadata: () => request('/api/metadata'),
  analytics: () => request('/api/analytics'),
  evaluation: () => request('/api/evaluation'),
  abTest: () => request('/api/ab-test'),
  products: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    ).toString();
    return request(`/api/products${qs ? `?${qs}` : ''}`);
  },
  recommendByProduct: (payload) =>
    request('/api/recommend', { method: 'POST', body: JSON.stringify(payload) }),
  recommendByProfile: (payload) =>
    request('/api/recommend/profile', { method: 'POST', body: JSON.stringify(payload) }),
  recommendColdStart: (payload) =>
    request('/api/recommend/cold-start', { method: 'POST', body: JSON.stringify(payload) }),
};
