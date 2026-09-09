# JobIntel — Job Market Intelligence Platform

A ground-up, more advanced reimagining of [codebasics/job-scrapper](https://github.com/codebasics/job-scrapper),
built as a portfolio project. It keeps the ideas that were genuinely good in the original
(two-phase-style resilient ingestion, a layered skill-extraction engine, an analytics dashboard)
and rebuilds the rest: multi-source ingestion instead of single-platform HTML scraping, a
hybrid ML skill extractor instead of pure regex, a trained role classifier, and two features the
original didn't have at all — semantic resume-to-job matching and a RAG-based market Q&A.

## Why this is a rebuild, not a clone

| | Original (job-scrapper) | JobIntel |
|---|---|---|
| Data source | LinkedIn only, via Playwright HTML scraping + saved login cookies | RemoteOK + Arbeitnow public JSON APIs — no login, no ToS-risk scraping, easy to add a third source |
| Skill extraction | Regex only (977 patterns) | Source tags → regex taxonomy → semantic embedding fallback (catches skills regex misses) |
| Role labeling | Manual role list matching | Weak-supervised **trained** classifier (TF-IDF + Logistic Regression) |
| Resilience | Checkpoint file + adaptive concurrency | DB-backed ingestion-run ledger (queryable history) + async adaptive rate limiter with circuit breaker |
| Analytics | Streamlit + static notebooks | FastAPI + React/Recharts dashboard, live-queried |
| Resume tie-in | None | **Resume ⇄ Job semantic matcher** with skill-gap output |
| Market insight | Chart browsing only | **RAG Q&A**: FAISS retrieval over postings + optional Claude synthesis |

## Architecture

```
                         ┌──────────────────────────┐
                         │   React Frontend (Vite)  │
                         │  Dashboard / Explorer /  │
                         │  Resume Match / Market QA│
                         └────────────┬─────────────┘
                                      │ REST (JSON)
                         ┌────────────▼──────────────┐
                         │      FastAPI Backend      │
                         │  routes: jobs, analytics, │
                         │  ingest, match, qa        │
                         └──┬───────────┬───────────┬┘
                            │           │           │
                 ┌──────────▼────┐ ┌─────▼───────┐ ┌▼─────────────┐
                 │  Ingestion    │ │  ML Layer   │ │  SQLite DB   │
                 │  Orchestrator │ │             │ │  jobs,       │
                 │               │ │ SkillExtractor│ job_skills,  │
                 │ RateLimiter   │ │ RoleClassifier│ ingestion_runs│
                 │ (circuit      │ │ ResumeMatcher │              │
                 │  breaker)     │ │ MarketQA      │              │
                 │ Checkpointing │ │ (embeddings + │              │
                 │               │ │  FAISS index) │              │
                 └───┬───────┬───┘ └─────────────┘ └──────────────┘
                     │       │
              ┌──────▼───┐ ┌──▼────────┐
              │ RemoteOK │ │ Arbeitnow │
              │ (public  │ │ (public   │
              │  API)    │ │  API)     │
              └──────────┘ └───────────┘
```

### Ingestion pipeline

1. **Source adapters** (`app/scraper/sources/`) each yield a normalized `RawJob` — adding a
   new board is one new adapter class, nothing else changes.
2. Every request goes through an **adaptive rate limiter**: delay grows on failures, shrinks
   on success, and a circuit breaker pauses the whole source for 30s after 5 consecutive
   failures instead of hammering a struggling API.
3. **Checkpointing** is a DB table (`ingestion_runs`), not a JSON file — every run's cursor,
   fetch/new/skip counts, and status are queryable after the fact, and a crashed run resumes
   from its last committed cursor.
4. Each new job passes through the **3-layer skill extractor** and the **role classifier**
   before being written, so `jobs` and `job_skills` are ready for analytics immediately.

### Hybrid skill extraction (`app/ml/skill_extractor.py`)

1. **Source tags** — trust the poster's own tags when the API provides them (free, accurate).
2. **Regex taxonomy** — ~180-skill curated JSON, same cost/accuracy tradeoff the original
   project made deliberately (regex ≫ NLP on speed, close enough on accuracy for structured
   postings).
3. **Semantic fallback** — only triggers when a posting has a long description but regex found
   fewer than 3 skills. Chunks the description, embeds each chunk, and compares to embeddings
   of every taxonomy skill name — catches paraphrased skills ("container orchestration" ⇒
   Kubernetes) without hand-writing a regex for every phrasing. Runs on <20% of postings in
   practice, so it barely touches average ingestion cost.

### ML models

- **Role classifier**: weak-labeled from keyword heuristics (`ROLE_KEYWORDS`), then a
  TF-IDF + Logistic Regression model is trained on top so it generalizes past the exact
  keywords. Retrain anytime with `python -m scripts.train_role_classifier` as more data
  accumulates.
- **Resume matcher**: embeds the resume and every open job with the same backend, ranks by
  cosine similarity via a FAISS index, then diffs the top matches' skill sets against the
  resume's own extracted skills to produce a concrete matched/missing skill list — not just a
  score.
- **Market Q&A (RAG)**: embeds and indexes recent postings, retrieves the top-k most relevant
  to a free-text question, and either synthesizes a grounded answer via the Claude API (if
  `ANTHROPIC_API_KEY` is set) or falls back to an extractive summary — so the feature works
  with zero external dependency out of the box.

### Graceful ML degradation

`app/ml/embeddings.py` tries `sentence-transformers` first and transparently falls back to a
TF-IDF vectorizer if the package or its model weights aren't available (e.g. no internet on
first run). Every feature built on embeddings — semantic skill matching, resume matching,
market Q&A retrieval — keeps working either way, just with lexical instead of semantic
similarity in the fallback case. `app/ml/vector_store.py` does the same thing for FAISS vs.
plain numpy brute-force search.

## Project structure

```
jobintel/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app
│   │   ├── core/                      # config, scheduler
│   │   ├── db/                        # SQLAlchemy models + session
│   │   ├── scraper/
│   │   │   ├── sources/               # remoteok.py, arbeitnow.py, base_source.py
│   │   │   ├── rate_limiter.py        # adaptive limiter + circuit breaker
│   │   │   ├── checkpoint.py          # DB-backed resumable ingestion
│   │   │   └── orchestrator.py        # ties it all together
│   │   ├── ml/
│   │   │   ├── skills_taxonomy.json   # curated skill regex patterns
│   │   │   ├── skill_extractor.py     # 3-layer hybrid extraction
│   │   │   ├── role_classifier.py     # weak-label + trained classifier
│   │   │   ├── embeddings.py          # ST + TF-IDF fallback
│   │   │   ├── vector_store.py        # FAISS + numpy fallback
│   │   │   ├── resume_matcher.py
│   │   │   └── market_qa.py           # RAG Q&A
│   │   └── api/                       # FastAPI routers
│   ├── scripts/train_role_classifier.py
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx, App.css, index.css
    │   ├── lib/api.js
    │   └── components/
    │       ├── Dashboard.jsx
    │       ├── JobExplorer.jsx
    │       ├── ResumeMatcher.jsx
    │       └── MarketQA.jsx
    └── package.json
```

## Running it

### Backend

```bash
cd backend
python -m venv myenv
source myenv/bin/activate        # Windows: myenv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # optional: add ANTHROPIC_API_KEY for synthesized Q&A
uvicorn app.main:app --reload --port 8000
```

First launch creates `data/jobintel.db` automatically. Trigger an ingestion once the server's
up:

```bash
curl -X POST http://localhost:8000/api/ingest/run
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The dashboard starts empty — click **"Run ingestion now"** to
pull live postings from RemoteOK and Arbeitnow.

### Training the role classifier

```bash
cd backend
python -m scripts.train_role_classifier
```

Needs ~30+ ingested jobs before the fit is meaningful; run a couple of ingestions first.

## API reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/jobs` | GET | Search/filter postings (`q`, `role_category`, `remote_only`, `skill`) |
| `/api/analytics/overview` | GET | KPI summary |
| `/api/analytics/skills-trend` | GET | Top requested skills |
| `/api/analytics/roles` | GET | Role category distribution |
| `/api/ingest/run` | POST | Trigger ingestion (`?source=remoteok\|arbeitnow`, or both) |
| `/api/match/resume` | POST | `{resume_text, top_k}` → ranked job matches + skill gaps |
| `/api/qa` | POST | `{question}` → RAG-retrieved, grounded answer |

Full interactive docs at `http://localhost:8000/docs` (FastAPI's built-in Swagger UI).

## Notes on data sourcing

The original project scraped LinkedIn HTML with saved login cookies, which sits in a legal
gray area against LinkedIn's terms of service and breaks every time their markup changes.
RemoteOK and Arbeitnow both publish free, key-free JSON APIs specifically for this kind of
use — same idea (aggregate job postings), cleaner execution.

## Suggested resume bullets

- Built **JobIntel**, a full-stack job-market intelligence platform (FastAPI + React) ingesting
  live postings from multiple public job-board APIs through a resilient, checkpointed pipeline
  with an adaptive rate limiter and circuit breaker.
- Designed a hybrid 3-layer skill-extraction engine (source tags → regex taxonomy → semantic
  embedding fallback) and a weak-supervised role classifier (TF-IDF + Logistic Regression)
  trained on scraped postings.
- Implemented a semantic resume-to-job matcher (sentence embeddings + FAISS cosine similarity)
  that ranks postings and surfaces concrete matched/missing skill gaps.
- Built a retrieval-augmented market Q&A feature (FAISS retrieval + Claude API synthesis, with
  a dependency-free extractive fallback) letting users ask free-text questions about current
  job-market demand grounded in real postings.
