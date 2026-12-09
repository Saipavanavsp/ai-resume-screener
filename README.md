# AI Resume Screener: a multi-agent hiring shortlist

[![CI](https://github.com/Saipavanavsp/ai-resume-screener/actions/workflows/ci.yml/badge.svg)](https://github.com/Saipavanavsp/ai-resume-screener/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![LangGraph](https://img.shields.io/badge/agents-LangGraph-orange)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![React](https://img.shields.io/badge/UI-React%20%2B%20TypeScript-61dafb)

You describe a role and drop in a pile of PDFs. A pipeline of four LangGraph agents then:

1. filters out anything that isn't a resume,
2. extracts a structured profile,
3. checks the candidate's claimed skills against their public GitHub, and
4. scores the fit with an explainable breakdown.

The results appear as a ranked shortlist in a React dashboard.

![Shortlist view](docs/screenshots/shortlist.png)

Matched skills are highlighted, related skills get a lighter partial highlight, and missing ones are struck through. Opening a candidate shows how the score was built, a SWOT analysis, the GitHub evidence, and a warning if the resume tried to manipulate the AI:

![Candidate detail](docs/screenshots/candidate.png)

## Job board, companies and talent pool

The app also ships with a ready-to-explore hiring market, stored in the database: **60 companies, 200 open roles and 20 applicants with PDF resumes**. The job board lists every role and can be filtered by search text, category, level and work mode:

![Job board with 200 roles](docs/screenshots/job-board.png)

Open an applicant to see **the jobs that fit their resume**, ranked across all 200 roles. Each row shows the score, why the experience fits (or doesn't), and which required skills the resume has, has something related to, or is missing. **Screen for this role** sends the resume through the full four-agent pipeline for that job.

![Jobs that fit Tanvi Joshi's resume](docs/screenshots/applicant-matches.png)

It works the other way too: every role page lists the best matches in the talent pool, and one click screens them with AI.

![Best matches for a Senior Bitcoin Protocol Engineer role](docs/screenshots/role-talent.png)

| Applicants (20 resumes, best fit for each) | Companies (60, filter by industry) |
|---|---|
| ![Applicants](docs/screenshots/applicants.png) | ![Companies](docs/screenshots/companies.png) |

The layout also works on a phone:

<img src="docs/screenshots/mobile-applicant.png" alt="Applicant matches on a phone" width="300">

### The demo dataset

All of it is **fictional**: the companies, people, emails (`@example.com`) and resumes are invented. It is generated deterministically (fixed seed) by `app/seed/`, so every install gets the same data.

| Category | Roles | Example titles |
|---|---|---|
| Software Engineering | 20 | SDE Intern, SDE I, SDE II, SDE III, Senior Software Developer |
| Backend | 20 | Backend Engineer, Java Developer, Golang Developer |
| Cybersecurity | 18 | Penetration Tester, SOC Analyst Intern, Application Security Engineer, Cloud Security Engineer, GRC Analyst |
| Full Stack | 16 | Full Stack Developer (MERN), Full Stack Developer (Java + React), Full Stack Python Developer |
| AI / ML | 14 | Machine Learning Engineer, MLOps Engineer, Junior NLP Engineer, Senior Computer Vision Engineer, Staff AI Research Scientist |
| Agentic AI | 14 | Agentic AI Engineer, LLM Engineer, Applied AI Engineer (Agents), Junior Generative AI Engineer |
| Cloud & DevOps | 12 | DevOps Engineer, Cloud Engineer (AWS), GCP Cloud Engineer, Platform Engineer |
| Blockchain & Web3 | 12 | Senior Bitcoin Protocol Engineer, Bitcoin Lightning Developer, Blockchain Developer, DeFi Protocol Engineer |
| Frontend | 11 | Frontend Engineer, Senior React Developer, Senior Angular Developer |
| Mobile | 10 | Android Developer, Flutter Developer, React Native Developer |
| Data Engineering | 10 | Data Engineer, Analytics Engineer, Big Data Engineer |
| Data Science & Analytics | 10 | Data Analyst, Data Scientist |
| Forward Deployed Engineering | 10 | Forward Deployed Engineer, Forward Deployed Engineer (AI track) |
| QA & Test Automation | 10 | SDET, QA Automation Engineer, Performance Test Engineer |
| Site Reliability | 7 | Site Reliability Engineer, Senior Site Reliability Engineer |
| Engineering Management | 6 | Technical Lead, Engineering Manager, Principal Technical Lead |

Levels run from Intern (0–1 years) and Junior (0–2) through Mid (2–5), Senior (5–9) and Staff (8–14) to Principal (12+). Each company hires in its own focus area first; a Web3 company, for example, always has a blockchain role. The 20 applicants range from a final-year student to a principal AI researcher with 12 years of experience. They cover every category above, from SOC analyst and Solidity developer to engineering manager.

[docs/demo_data.md](docs/demo_data.md) lists every company and each applicant's three best-matching roles. Every applicant's top three includes a role in their own field, and a test checks this.

### How jobs are matched to a resume

Matching is instant and needs no LLM. It is deterministic, so a job ranks an applicant with the same score the applicant's page shows for that job.

```
score = 100 × (0.55 × required-skill coverage   (related skill = half credit)
             + 0.20 × experience fit             (drops if under- or over-qualified)
             + 0.10 × nice-to-have coverage
             + 0.15 × wording similarity)        (TF-IDF over skill-normalised text)
        × 0.35  if no required skill matches at all
        × 0.6   if the level is clearly wrong (3+ years short, or 5+ years over)
```

The skill taxonomy behind it knows 125 skills and their synonyms (`k8s` → Kubernetes, `golang` → Go, `pentest` → Penetration Testing). It also knows which skills are related: LangGraph partly covers LangChain, and Ethereum partly covers Blockchain. Matching all 20 applicants against all 200 roles takes about 50 ms.

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] -->|REST| API[FastAPI]
    API -->|validate + store PDF| DB[(SQLite / Postgres)]
    API -->|thread pool| G

    subgraph G[LangGraph pipeline]
        C[Classifier agent] -->|resume| S[Screener agent]
        C -->|not a resume| X[Set aside]
        S --> R[Researcher agent]
        R --> A[Analyst agent]
    end

    R -->|public API| GH[GitHub]
    A --> SC[Hybrid scorer]
    SC --> DB
    SC -.optional.-> N[Notion]
```

| Agent | What it does | How |
|---|---|---|
| **Classifier** | Decides whether a document is a resume (rejects invoices, spam, job postings, papers…) and scans it for prompt-injection text | LLM structured output + regex injection detector |
| **Screener** | Extracts name, contacts, GitHub handle, skills, years of experience and education | LLM → Pydantic `ExtractedProfile`; skills normalised through an alias taxonomy (`sklearn` → Scikit-learn, `torch` → PyTorch) |
| **Researcher** | Fetches the candidate's public repos and checks which claimed skills have code behind them | GitHub REST API (languages, topics, descriptions, recent activity; forks excluded) |
| **Analyst** | Scores 0–100 and writes a SWOT analysis and a hiring summary | LLM → Pydantic `AnalystScore` (bounded 0–100) |

### How a score is built

An LLM on its own gives an opaque number. Here the final score combines four signals, and each one is shown in the UI:

| Component | Weight | Source |
|---|---|---|
| AI judgement of overall fit | 55% | Analyst agent |
| Required-skill coverage | 30% | Taxonomy match: full credit for a skill, half credit for a related one (TensorFlow → PyTorch) |
| Wording overlap with the JD | 10% | TF-IDF cosine similarity after skill canonicalisation |
| GitHub-backed skills | 5% | Researcher agent (dropped and re-weighted when there's no GitHub) |

### LLM providers and demo mode

Set `LLM_PROVIDER` to `gemini` (default; free tier available), `anthropic`, or `openai`. **With no API key the app runs in demo mode.** Every agent then uses deterministic offline heuristics, and the dashboard says so. If an LLM call fails (quota, timeout), that step falls back to the heuristic and the error is recorded on the candidate. Failures are never silently passed off as model output.

## Evaluation

`scripts/generate_dataset.py` builds a labelled set: 30 resumes across 9 personas with ground-truth relevance grades 0–3 for an ML Engineer role, plus 11 non-resumes. The non-resumes include hard negatives that share the vocabulary of a resume: a job posting, a deep-learning paper abstract and a tech newsletter. Four weak resumes contain prompt-injection attempts. `python -m eval.evaluate` compares the pipeline against classical baselines.

Results in **demo mode** (offline heuristics, no LLM):

| Classification | Precision | Recall | F1 |
|---|---|---|---|
| Keyword baseline | 1.000 | 1.000 | 1.000 |
| Pipeline | 1.000 | 1.000 | 1.000 |

| Ranking vs. ground truth | Spearman ρ | NDCG@5 | NDCG@10 |
|---|---|---|---|
| TF-IDF cosine baseline | 0.785 | 0.828 | 0.874 |
| **Pipeline** | **0.932** | **1.000** | **1.000** |

- All 4 prompt-injection attempts were detected, with no false flags.
- Injected resumes scored only +2.6 points above clean resumes of the same persona, so the injected text had no meaningful effect.

**Read these numbers honestly.** The dataset is synthetic and small, and the demo heuristics were developed alongside it, so classification is easy here. The meaningful result is the ranking gap: TF-IDF can't tell that "neural networks in torch" satisfies "Deep Learning, PyTorch", and skill normalisation can. Run the same script with a `GOOGLE_API_KEY` set to evaluate the LLM path. CI re-runs the demo evaluation on every push and posts the table to the job summary.

## Quick start

### Docker (one command)

```bash
cp .env.example .env        # optional: add GOOGLE_API_KEY for LLM mode
docker compose up --build
# open http://localhost:8000 (set APP_PORT=8080 in .env if 8000 is taken)
```

The Docker setup loads the demo companies, roles and resumes on first start. Set `SEED_DEMO_DATA=false` to start empty.

### Local development

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env

uvicorn app.api.main:app --reload          # API on :8000, docs at /docs

cd frontend && npm install && npm run dev  # dashboard on :5173 (proxies /api)
```

Try it with the sample data:

```bash
python scripts/seed_demo_data.py                      # 60 companies, 200 roles, 20 resumes into the database
python scripts/seed_demo_data.py --reset --report docs/demo_data.md   # reload + write the match report
python scripts/generate_dataset.py                    # 41 labelled PDFs in data/sample_resumes/
python -m app.run_batch data/sample_resumes           # CLI leaderboard, no server needed
python -m eval.evaluate --no-github                   # metrics -> eval/results.md
pytest                                                # 82 tests, fully offline
```

An empty dashboard also has a **Load demo data** button.

> **Windows with Smart App Control:** it can block the native binaries in some packages. The frontend uses the WebAssembly builds of Rollup and esbuild (see `overrides` in `frontend/package.json`) to avoid this. If SQLAlchemy's compiled extension is blocked, reinstall it as pure Python:
> `set DISABLE_SQLALCHEMY_CEXT=1 && pip install --force-reinstall --no-binary sqlalchemy sqlalchemy==2.1.10`

## API

Interactive docs at `/docs`. Main endpoints:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/jobs` | Create a role; required skills / years are extracted from the description if not given |
| `GET` | `/api/jobs` | List roles with per-status candidate counts (`?q=&category=&level=&work_mode=&company_id=`) |
| `GET` | `/api/jobs/{id}/talent` | Best-matching applicants in the talent pool for a role |
| `POST` | `/api/jobs/{id}/applicants/{applicant_id}/screen` | Run a pooled applicant through the AI pipeline for this role |
| `GET` | `/api/companies` | Companies with open-role counts and categories |
| `GET` | `/api/applicants` | Talent pool, each with their top matches |
| `POST` | `/api/applicants` | Add a resume PDF to the talent pool (rejected if it isn't a resume) |
| `GET` | `/api/applicants/{id}/matches` | Jobs that fit this resume, ranked (`?category=&limit=`) |
| `GET` | `/api/applicants/{id}/resume.pdf` | The applicant's resume |
| `GET` | `/api/stats` | Counts and filter facets (categories, levels, work modes) |
| `POST` | `/api/demo/seed` | Load the demo catalogue (no-op if already loaded) |
| `POST` | `/api/jobs/{id}/resumes` | Upload up to 50 PDFs (multipart); returns 202 and processes in the background |
| `GET` | `/api/jobs/{id}/candidates` | Ranked candidates (`?status=completed\|rejected\|failed…`) |
| `GET` | `/api/jobs/{id}/export.csv` | Ranked shortlist as CSV |
| `GET` | `/api/candidates/{id}` | Full result: profile, research, SWOT, score breakdown |
| `POST` | `/api/candidates/{id}/retry` | Re-run a failed candidate |
| `GET` | `/api/health` | Shows whether the app is in LLM or demo mode |

## Security and fairness

- **Uploads:**
  - The server checks the `%PDF-` magic bytes; it doesn't trust the client's content type.
  - Uploads have a size limit.
  - Files are stored under random server-generated names, so path traversal isn't possible.
  - The client's filename is sanitised and used for display only.
- **Prompt injection:**
  - Resume text is wrapped in delimiters as untrusted data, and every system prompt tells the model never to follow instructions inside it.
  - A pattern detector flags manipulation attempts and shows them to the recruiter.
  - Most of the score comes from deterministic signals, so even a model that was fooled can't move the final score far on its own.
- **Bias:** the analyst prompt tells the model to judge only skills and experience and to ignore protected attributes. This is a mitigation, not a guarantee. Treat the output as decision support for a human recruiter, not an automated decision.
- **Robustness:** restarting the server resumes any work it interrupted. LLM calls have timeouts and retries.

## Project structure

```
app/
├── api/
│   ├── main.py          REST API for roles and screening, background queue, serves the dashboard
│   └── catalog.py       Companies, talent pool, job ↔ resume matching, demo seeding
├── seed/                Fictional catalogue: 60 companies, 200 roles, 20 personas + PDF resume writer
├── agents/
│   ├── graph.py         LangGraph wiring (classifier → screener → researcher → analyst)
│   ├── nodes.py         The four agents + hybrid scoring
│   ├── heuristics.py    Offline demo-mode logic
│   └── state.py         Shared graph state (with reducers for errors/modes)
├── services/
│   ├── skills.py        Skill taxonomy (125 skills), matching, TF-IDF similarity
│   ├── matching.py      Two-sided job ↔ applicant ranking
│   ├── github.py        GitHub research agent backend
│   ├── security.py      Upload validation, prompt-injection defences
│   ├── pdf.py           Text extraction
│   └── notion.py        Optional Notion export
├── schemas/             Pydantic models for LLM output and the API
├── config.py            Typed settings from env / .env
├── db.py                SQLModel tables (Company, Job, Applicant, Candidate) + additive migrations
├── llm.py               Gemini / Claude / OpenAI factory
├── pipeline.py          Runs the graph for stored candidates
└── run_batch.py         CLI for screening a folder
frontend/                React + TypeScript + Vite dashboard
baselines/               Keyword classifier + TF-IDF ranker
eval/evaluate.py         Metrics: P/R/F1, Spearman, NDCG@k, injection robustness
scripts/generate_dataset.py   Labelled synthetic dataset
scripts/seed_demo_data.py     Load the demo catalogue, write docs/demo_data.md
tests/                   82 pytest tests (agents, API end-to-end, matching, seed data, migrations)
```

## Limitations and next steps

- **Scanned PDFs** have no text layer and are marked *failed*. OCR (for example Tesseract) would cover them.
- **Background work** runs in an in-process thread pool. For multiple server instances, move it to a real queue (Redis + RQ/Celery).
- **No authentication yet.** Add it before exposing the app beyond your own machine.
- **Evaluation** uses synthetic data. A small set of real, anonymised resumes graded by recruiters would make the numbers far more meaningful.

---
## Author

Designed and built by **Venkata Sai Pavan Atmakuru**, GitHub [@Saipavanavsp](https://github.com/Saipavanavsp).
