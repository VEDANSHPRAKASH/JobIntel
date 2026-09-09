import { useState } from "react";
import { api } from "../lib/api.js";

const SUGGESTIONS = [
  "What skills come up most for remote backend roles?",
  "What do data engineering postings ask for beyond SQL?",
  "Which companies are hiring for machine learning roles right now?",
];

export default function MarketQA() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function ask(q) {
    const finalQ = q ?? question;
    if (!finalQ.trim()) return;
    setLoading(true);
    setError(null);
    setQuestion(finalQ);
    try {
      const data = await api.askMarket(finalQ);
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="panel">
        <p className="panel-title">Ask about the current job market</p>
        <form onSubmit={(e) => { e.preventDefault(); ask(); }}>
          <input
            type="text"
            placeholder="e.g. What skills matter most for remote data roles?"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button className="btn" type="submit" style={{ marginTop: 12 }} disabled={loading || !question.trim()}>
            {loading ? "Retrieving & answering…" : "Ask"}
          </button>
        </form>
        <div style={{ marginTop: 14 }}>
          {SUGGESTIONS.map((s) => (
            <button key={s} className="btn-ghost" style={{ marginRight: 8, marginTop: 8 }} onClick={() => ask(s)}>
              {s}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="panel"><p className="empty-state" style={{ padding: 0 }}>{error}</p></div>
      )}

      {result && (
        <div className="panel">
          <span className="qa-mode">{result.mode === "llm" ? "synthesized via Claude" : "extractive summary"}</span>
          <p className="qa-answer">{result.answer}</p>

          {result.sources.length > 0 && (
            <>
              <p className="panel-title" style={{ marginTop: 20 }}>Retrieved from</p>
              {result.sources.map((s, i) => (
                <div key={i} style={{ fontSize: 13, color: "var(--text-dim)", marginBottom: 4 }}>
                  {s.url ? <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a> : s.title} — {s.company}
                </div>
              ))}
            </>
          )}
        </div>
      )}
    </div>
  );
}
