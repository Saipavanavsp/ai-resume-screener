import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "./api";
import { useResource } from "./hooks";
import type { Health, Job } from "./types";
import NewJob from "./components/NewJob";
import JobView from "./components/JobView";

export default function App() {
  const location = useLocation();
  const jobs = useResource(() => api.listJobs(), [location.pathname]);
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  return (
    <div className="shell">
      <aside className="rail" aria-label="Roles">
        <Link to="/" className="brand">
          <span className="brand-mark" aria-hidden />
          Shortlist
        </Link>
        <Link to="/jobs/new" className="btn btn-ink rail-new">
          Open a role
        </Link>
        <nav className="rail-jobs">
          {jobs.data?.length === 0 && <p className="rail-empty">No roles yet.</p>}
          {jobs.data?.map((j) => <RailItem key={j.id} job={j} />)}
        </nav>
        <ModeBadge health={health} />
      </aside>

      <main className="main">
        {jobs.error && <p className="banner banner-error">{jobs.error}</p>}
        <Routes>
          <Route path="/" element={<Home jobs={jobs.data} />} />
          <Route path="/jobs/new" element={<NewJob />} />
          <Route path="/jobs/:jobId/*" element={<JobView onChange={jobs.refresh} />} />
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
  return (
    <p className="mode mode-live">
      Screening with {health.model}
    </p>
  );
}

function Home({ jobs }: { jobs: Job[] | null }) {
  if (jobs === null) return null;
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
        explains why.
      </p>
      {jobs.length === 0 ? (
        <Link to="/jobs/new" className="btn btn-highlight">
          Open your first role
        </Link>
      ) : (
        <p className="home-hint">Pick a role on the left, or open a new one.</p>
      )}
    </section>
  );
}
