import { useEffect, useState } from "react";
import { api } from "../lib/api.js";

export default function JobExplorer() {
  const [jobs, setJobs] = useState([]);
  const [q, setQ] = useState("");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [role, setRole] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const params = { limit: 60 };
      if (q) params.q = q;
      if (remoteOnly) params.remote_only = true;
      if (role) params.role_category = role;
      const data = await api.jobs(params);
      setJobs(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function handleSubmit(e) {
    e.preventDefault();
    load();
  }

  const roleOptions = [...new Set(jobs.map((j) => j.role_category).filter(Boolean))];

  return (
    <div className="panel">
      <p className="panel-title">Browse ingested postings</p>

      <form className="filters-row" onSubmit={handleSubmit}>
        <input
          type="text"
          placeholder="Search title or company…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="">All roles</option>
          {roleOptions.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13.5, color: "var(--text-dim)" }}>
          <input
            type="checkbox"
            style={{ width: "auto" }}
            checked={remoteOnly}
            onChange={(e) => setRemoteOnly(e.target.checked)}
          />
          Remote only
        </label>
        <button className="btn" type="submit">Search</button>
      </form>

      {loading && <div className="empty-state">Loading…</div>}
      {error && <div className="empty-state">Couldn't load jobs: {error}</div>}
      {!loading && !error && jobs.length === 0 && (
        <div className="empty-state">No postings match — try clearing filters, or run an ingestion from the Dashboard tab.</div>
      )}

      {jobs.map((job) => (
        <div className="job-row" key={job.id}>
          <div style={{ flex: 1 }}>
            <div className="job-title">
              {job.url ? <a href={job.url} target="_blank" rel="noreferrer">{job.title}</a> : job.title}
            </div>
            <div className="job-meta">
              {job.company} · {job.location} {job.remote ? "· Remote" : ""} · {job.role_category || "Uncategorized"}
            </div>
            <div>
              {job.skills.slice(0, 8).map((s) => <span className="tag" key={s}>{s}</span>)}
            </div>
          </div>
          <div className="mono" style={{ fontSize: 12, color: "var(--text-dim)", whiteSpace: "nowrap" }}>
            {job.source}
          </div>
        </div>
      ))}
    </div>
  );
}
