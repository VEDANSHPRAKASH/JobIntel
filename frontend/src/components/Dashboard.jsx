import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { api } from "../lib/api.js";

const PIE_COLORS = ["#f2b84b", "#4fd1c5", "#7c8cf8", "#e56b6f", "#9aa0a6", "#c084fc"];

export default function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [skills, setSkills] = useState([]);
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [ingesting, setIngesting] = useState(false);
  const [error, setError] = useState(null);

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [ov, sk, rl] = await Promise.all([
        api.overview(), api.skillsTrend(), api.roleDistribution(),
      ]);
      setOverview(ov);
      setSkills(sk);
      setRoles(rl);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadAll(); }, []);

  async function handleIngest() {
    setIngesting(true);
    try {
      await api.runIngest();
      await loadAll();
    } catch (e) {
      setError(e.message);
    } finally {
      setIngesting(false);
    }
  }

  if (loading) return <div className="empty-state">Loading market data…</div>;
  if (error) return <ErrorPanel message={error} onRetry={loadAll} />;

  const noData = !overview || overview.total_jobs === 0;

  return (
    <div>
      <div className="grid-kpis">
        <Kpi label="Jobs tracked" value={overview.total_jobs} accent />
        <Kpi label="Companies" value={overview.total_companies} />
        <Kpi label="Remote share" value={`${overview.remote_pct}%`} />
        <Kpi
          label="Last ingested"
          value={overview.last_ingested_at ? new Date(overview.last_ingested_at).toLocaleString() : "never"}
          small
        />
      </div>

      {noData ? (
        <div className="panel">
          <p className="panel-title">No jobs ingested yet</p>
          <p style={{ color: "var(--text-dim)", fontSize: 13.5, marginBottom: 14 }}>
            Pull live postings from RemoteOK and Arbeitnow to populate the dashboard.
          </p>
          <button className="btn" onClick={handleIngest} disabled={ingesting}>
            {ingesting ? "Ingesting…" : "Run ingestion now"}
          </button>
        </div>
      ) : (
        <>
          <div className="grid-two">
            <div className="panel">
              <p className="panel-title">Most requested skills</p>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={skills} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2a2f35" horizontal={false} />
                  <XAxis type="number" tick={{ fill: "#9aa0a6", fontSize: 11 }} />
                  <YAxis dataKey="skill" type="category" width={100} tick={{ fill: "#e8e6e1", fontSize: 11.5 }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Bar dataKey="job_count" fill="#f2b84b" radius={[0, 3, 3, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="panel">
              <p className="panel-title">Roles by category</p>
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie data={roles} dataKey="job_count" nameKey="role_category" innerRadius={55} outerRadius={95} paddingAngle={2}>
                    {roles.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 11.5, color: "#9aa0a6" }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel">
            <p className="panel-title">Sources</p>
            <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
              {Object.entries(overview.sources).map(([source, count]) => (
                <div key={source}>
                  <div className="mono" style={{ fontSize: 20, color: "var(--accent)" }}>{count}</div>
                  <div style={{ fontSize: 12.5, color: "var(--text-dim)" }}>{source}</div>
                </div>
              ))}
            </div>
            <button className="btn-ghost" style={{ marginTop: 16 }} onClick={handleIngest} disabled={ingesting}>
              {ingesting ? "Ingesting…" : "Pull latest postings"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}

function Kpi({ label, value, accent, small }) {
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className={`kpi-value ${accent ? "accent" : ""}`} style={small ? { fontSize: 14 } : undefined}>
        {value}
      </div>
    </div>
  );
}

function ErrorPanel({ message, onRetry }) {
  return (
    <div className="panel">
      <p className="panel-title">Couldn't load market data</p>
      <p style={{ color: "var(--text-dim)", fontSize: 13.5, marginBottom: 14 }}>{message}</p>
      <button className="btn-ghost" onClick={onRetry}>Retry</button>
    </div>
  );
}

const tooltipStyle = { background: "#161a1e", border: "1px solid #2a2f35", fontSize: 12.5, borderRadius: 4 };
