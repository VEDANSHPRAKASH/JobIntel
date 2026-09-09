import { useState } from "react";
import { api } from "../lib/api.js";

export default function ResumeMatcher() {
  const [resume, setResume] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleMatch(e) {
    e.preventDefault();
    if (!resume.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.matchResume(resume, 10);
      setResults(data);
    } catch (e2) {
      setError(e2.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <p className="panel-title">Match your resume against ingested postings</p>
        <form onSubmit={handleMatch}>
          <textarea
            placeholder="Paste your resume text here…"
            value={resume}
            onChange={(e) => setResume(e.target.value)}
          />
          <button className="btn" type="submit" style={{ marginTop: 12 }} disabled={loading || !resume.trim()}>
            {loading ? "Matching…" : "Find best-fit roles"}
          </button>
        </form>
      </div>

      {error && (
        <div className="panel">
          <p className="empty-state" style={{ padding: 0 }}>{error}</p>
        </div>
      )}

      {results && (
        <div className="panel">
          <p className="panel-title">Ranked matches ({results.length})</p>
          {results.length === 0 && (
            <div className="empty-state">No postings to match against yet — run an ingestion from the Dashboard tab first.</div>
          )}
          {results.map((r) => (
            <div className="job-row" key={r.job_id}>
              <div style={{ flex: 1 }}>
                <div className="job-title">{r.title}</div>
                <div className="job-meta">{r.company}</div>
                <div style={{ marginTop: 6 }}>
                  {r.matched_skills.map((s) => <span className="tag tag-match" key={`m-${s}`}>{s}</span>)}
                  {r.missing_skills.map((s) => <span className="tag tag-missing" key={`x-${s}`}>{s}</span>)}
                </div>
              </div>
              <div className="score-pill">{(r.score * 100).toFixed(0)}%</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
