import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { api, type Stats } from "./api";
import { useResource } from "./hooks";
import type { Health, Job } from "./types";
import NewJob from "./components/NewJob";
import JobView from "./components/JobView";
import JobBoard from "./components/JobBoard";
import Companies from "./components/Companies";
import Applicants from "./components/Applicants";
import ApplicantView from "./components/ApplicantView";

export default function App() {
  const location = useLocation();
  const screening = useResource(() => api.listJobs({ screening: true }), [location.pathname]);
  const stats = useResource(() => api.stats(), [location.pathname]);
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  const refresh = () => {
    screening.refresh();
    stats.refresh();
  };

  return (
    <div className="shell">
      <aside className="rail" aria-label="Main">
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden />
          Shortlist
        </Link>
        <nav className="rail-nav">
          <NavLink to="/jobs" className="rail-link">
            Job board <span className="rail-count">{stats.data?.jobs ?? ""}</span>
          </NavLink>
          <NavLink to="/companies" className="rail-link">
            Companies <span className="rail-count">{stats.data?.companies ?? ""}</span>
          </NavLink>
          <NavLink to="/applicants" className="rail-link">
            Applicants <span className="rail-count">{stats.data?.applicants ?? ""}</span>
          </NavLink>
        </nav>
        <Link to="/jobs/new" className="btn btn-ink rail-new">
          Open a role
        </Link>
        <div className="rail-jobs">
          {(screening.data?.length ?? 0) > 0 && <p className="rail-label">Screening now</p>}
          {screening.data?.map((j) => <RailItem key={j.id} job={j} />)}
        </div>
        <ModeBadge health={health} />
      </aside>

      <main className="main">
        {screening.error && <p className="banner banner-error">{screening.error}</p>}
        <Routes>
          <Route path="/" element={<Home stats={stats.data} onSeeded={refresh} />} />
          <Route path="/jobs" element={<JobBoard stats={stats.data} />} />
          <Route path="/jobs/new" element={<NewJob />} />
          <Route path="/jobs/:jobId/*" element={<JobView onChange={refresh} />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/applicants" element={<Applicants onChange={refresh} />} />
          <Route path="/applicants/:applicantId" element={<ApplicantView onChange={refresh} />} />
        </Routes>
      </main>
    </div>
  );
}

function RailItem({ job }: { job: Job }) {
  const screened = job.counts.completed;
  const pending = job.counts.queued + job.counts.processing;
  return (
    <NavLink to={`/jobs/${job.id}`} className="rail-item">
      <span className="rail-title">{job.title}</span>
      <span className="rail-meta">
        {job.company ? `${job.company.name}, ` : ""}
        {screened} screened{pending > 0 && `, ${pending} in progress`}
      </span>
    </NavLink>
  );
}

function ModeBadge({ health }: { health: Health | null }) {
  if (!health) return <p className="mode mode-off">Server offline</p>;
  if (health.llm_mode === "demo")
    return (
      <p className="mode" title="No LLM API key configured: scores come from offline heuristics.">
        Demo mode: offline heuristics
      </p>
    );
  return <p className="mode mode-live">Screening with {health.model}</p>;
}

function Home({ stats, onSeeded }: { stats: Stats | null; onSeeded: () => void }) {
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (stats === null) return null;
  const empty = stats.jobs === 0 && stats.applicants === 0;

  async function seed() {
    setSeeding(true);
    setError(null);
    try {
      await api.seedDemo();
      onSeeded();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSeeding(false);
    }
  }

  return (
    <section className="home">
      <h1 className="home-title">
        Read every resume.
        <br />
        Interview the right five.
      </h1>
      <p className="home-lede">
        Describe a role, drop in a stack of PDFs, and four agents sort it out: one throws away what isn't a
        resume, one pulls out skills and experience, one checks their GitHub, and one scores the fit and
        explains why. Every resume in the talent pool is also matched against every open role.
      </p>
      {empty ? (
        <>
          <button className="btn btn-highlight" onClick={seed} disabled={seeding}>
            {seeding ? "Loading demo data…" : "Load demo data"}
          </button>
          <p className="muted small home-note">
            Adds 60 fictional companies, 200 open roles and 20 applicants with resumes.
          </p>
          {error && <p className="banner banner-error">{error}</p>}
        </>
      ) : (
        <dl className="tally">
          <Link to="/jobs" className="tally-item">
            <dt>Open roles</dt>
            <dd>{stats.jobs}</dd>
          </Link>
          <Link to="/companies" className="tally-item">
            <dt>Companies hiring</dt>
            <dd>{stats.companies}</dd>
          </Link>
          <Link to="/applicants" className="tally-item">
            <dt>Resumes in the pool</dt>
            <dd>{stats.applicants}</dd>
          </Link>
        </dl>
      )}
    </section>
  );
}
