import { Link, useSearchParams } from "react-router-dom";
import { api, type Stats } from "../api";
import { useResource } from "../hooks";
import type { Job } from "../types";

export function yearsLabel(job: Pick<Job, "min_years_experience" | "max_years_experience">) {
  const lo = job.min_years_experience;
  const hi = job.max_years_experience;
  if (hi == null) return `${lo}+ yrs`;
  return lo === 0 ? `0–${hi} yrs` : `${lo}–${hi} yrs`;
}

export function JobMeta({ job }: { job: Job }) {
  return (
    <span className="job-meta">
      {job.company && <Link to={`/jobs?company_id=${job.company.id}`}>{job.company.name}</Link>}
      {job.location && <span>{job.location}</span>}
      {job.work_mode && job.work_mode !== "Remote" && <span>{job.work_mode}</span>}
    </span>
  );
}

export default function JobBoard({ stats }: { stats: Stats | null }) {
  const [params, setParams] = useSearchParams();
  const filters = {
    q: params.get("q") ?? undefined,
    category: params.get("category") ?? undefined,
    level: params.get("level") ?? undefined,
    work_mode: params.get("work_mode") ?? undefined,
    company_id: params.get("company_id") ? Number(params.get("company_id")) : undefined,
  };
  const key = params.toString();
  const jobs = useResource(() => api.listJobs(filters), [key]);
  const company = useResource(
    () => (filters.company_id ? api.getCompany(filters.company_id) : Promise.resolve(null)),
    [filters.company_id],
  );

  function set(name: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    setParams(next, { replace: true });
  }

  const list = jobs.data ?? [];

  return (
    <div className="board">
      <header className="page-head">
        <h1>{company.data ? `Roles at ${company.data.name}` : "Job board"}</h1>
        <p className="muted">
          {company.data
            ? `${company.data.industry}, ${company.data.headquarters}. ${company.data.description}`
            : "Every open role across all companies. Open one to see the best-matching applicants."}
        </p>
      </header>

      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="filter-search">
          <span className="sr-only">Search roles</span>
          <input
            type="search"
            placeholder="Search title, company or skill"
            defaultValue={filters.q}
            onChange={(e) => set("q", e.target.value)}
          />
        </label>
        <Select label="Category" value={filters.category} options={stats?.categories} onChange={(v) => set("category", v)} />
        <Select label="Level" value={filters.level} options={stats?.levels} onChange={(v) => set("level", v)} />
        <Select label="Work mode" value={filters.work_mode} options={stats?.work_modes} onChange={(v) => set("work_mode", v)} />
        {(key || filters.company_id) && (
          <button type="button" className="link" onClick={() => setParams({}, { replace: true })}>
            Clear filters
          </button>
        )}
      </form>

      {jobs.error && <p className="banner banner-error">{jobs.error}</p>}
      {jobs.data && (
        <p className="result-count muted small" role="status">
          {list.length} role{list.length === 1 ? "" : "s"}
        </p>
      )}
      {jobs.data && list.length === 0 && (
        <p className="empty">
          No roles match these filters. <button className="link" onClick={() => setParams({})}>Show all roles</button>
        </p>
      )}

      <ol className="joblist">
        {list.map((j) => (
          <li key={j.id}>
            <Link to={`/jobs/${j.id}`} className="jobrow">
              <span className="jobrow-main">
                <span className="jobrow-title">{j.title}</span>
                <span className="jobrow-sub">
                  {j.company?.name ?? "Ad-hoc role"}
                  {j.location ? `, ${j.location}` : ""}
                  {j.work_mode && j.work_mode !== "Remote" ? ` (${j.work_mode})` : ""}
                </span>
              </span>
              <span className="jobrow-skills">
                {j.required_skills.slice(0, 5).map((s) => (
                  <span key={s} className="tag">{s}</span>
                ))}
              </span>
              <span className="jobrow-level">
                {j.level ?? ""}
                <span className="muted small">{yearsLabel(j)}</span>
              </span>
            </Link>
          </li>
        ))}
      </ol>
    </div>
  );
}

function Select({ label, value, options, onChange }: {
  label: string;
  value?: string;
  options?: { name: string; count: number }[];
  onChange: (v: string) => void;
}) {
  return (
    <label className="filter-select">
      <span className="sr-only">{label}</span>
      <select value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="">{`Any ${label.toLowerCase()}`}</option>
        {options?.map((o) => (
          <option key={o.name} value={o.name}>
            {o.name} ({o.count})
          </option>
        ))}
      </select>
    </label>
  );
}
