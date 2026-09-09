import { useState } from "react";
import Dashboard from "./components/Dashboard.jsx";
import JobExplorer from "./components/JobExplorer.jsx";
import ResumeMatcher from "./components/ResumeMatcher.jsx";
import MarketQA from "./components/MarketQA.jsx";
import "./App.css";

const TABS = [
  { id: "dashboard", label: "Dashboard" },
  { id: "explorer", label: "Job Explorer" },
  { id: "match", label: "Resume Match" },
  { id: "qa", label: "Market Q&A" },
];

export default function App() {
  const [tab, setTab] = useState("dashboard");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">JI</span>
          <div>
            <h1>JobIntel</h1>
            <p className="subtitle">Job market intelligence, scraped and reasoned over</p>
          </div>
        </div>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.id}
              className={`tab ${tab === t.id ? "tab-active" : ""}`}
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="app-main">
        {tab === "dashboard" && <Dashboard />}
        {tab === "explorer" && <JobExplorer />}
        {tab === "match" && <ResumeMatcher />}
        {tab === "qa" && <MarketQA />}
      </main>
    </div>
  );
}
