const BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json();
}

export const api = {
  health: () => request("/health"),
  jobs: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/jobs${qs ? `?${qs}` : ""}`);
  },
  overview: () => request("/analytics/overview"),
  skillsTrend: () => request("/analytics/skills-trend"),
  roleDistribution: () => request("/analytics/roles"),
  runIngest: (source) => request(`/ingest/run${source ? `?source=${source}` : ""}`, { method: "POST" }),
  matchResume: (resumeText, topK = 10) =>
    request("/match/resume", { method: "POST", body: JSON.stringify({ resume_text: resumeText, top_k: topK }) }),
  askMarket: (question) =>
    request("/qa", { method: "POST", body: JSON.stringify({ question }) }),
};
