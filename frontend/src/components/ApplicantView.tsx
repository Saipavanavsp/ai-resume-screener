import { Link, useNavigate, useParams } from "react-router-dom";
import { useState } from "react";
import { api } from "../api";
import { useResource } from "../hooks";
import type { JobMatch } from "../types";
import Score from "./Score";
import SkillStrip from "./SkillStrip";
import { yearsLabel } from "./JobBoard";

export default function ApplicantView({ onChange }: { onChange: () => void }) {
  const id = Number(useParams().applicantId);
  const navigate = useNavigate();
  const [category, setCategory] = useState("");
  const applicant = useResource(() => api.getApplicant(id), [id]);
  const top = useResource(() => api.applicantMatches(id, 60), [id]);
  const matches = useResource(
    () => (category ? api.applicantMatches(id, 15, category) : Promise.resolve(null)),
    [id, category],
  );

  const a = applicant.data;
  if (applicant.error) return <p className="banner banner-error">{applicant.error}</p>;
  if (!a) return null;

  // Category filter options: the categories present in this applicant's 60 best matches.
  const categories = [...new Set((top.data ?? []).map((m) => m.job.category).filter(Boolean))] as string[];
  const shown = category ? matches.data ?? [] : (top.data ?? []).slice(0, 15);
  const p = a.profile;

  async function remove() {
    if (!confirm(`Remove ${a!.name} from the talent pool?`)) return;
    await api.deleteApplicant(a!.id);
    onChange();
    navigate("/applicants");
  }

  return (
    <div className="applicant">
      <header className="page-head page-head-row">
        <div>
          <h1>{a.name}</h1>
          <p className="applicant-headline">{a.headline}</p>
          <p className="muted small">
            {[a.years_experience > 0 ? `${a.years_experience} yrs experience` : "Fresher", a.location, a.email, a.phone]
              .filter(Boolean).join(" / ")}
          </p>
        </div>
        <a className="btn btn-quiet" href={api.applicantPdfUrl(a.id)} target="_blank" rel="noreferrer">
          Open resume PDF
        </a>
      </header>

      <div className="applicant-grid">
        <section aria-labelledby="fits-h" className="fits">
          <div className="fits-head">
            <h2 id="fits-h" className="section-h">Jobs that fit this resume</h2>
            <label className="filter-select">
              <span className="sr-only">Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">Best across all categories</option>
                {categories.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </label>
          </div>
          {(top.error || matches.error) && <p className="banner banner-error">{top.error || matches.error}</p>}
          <ol className="fitlist">
            {shown.map((m, i) => <FitRow key={m.job.id} rank={i + 1} match={m} applicantId={a.id} onScreened={onChange} />)}
          </ol>
          <p className="legend" aria-hidden>
            <span className="skill skill-matched">has it</span>
            <span className="skill skill-partial">related</span>
            <span className="skill skill-missing">missing</span>
          </p>
        </section>

        <aside className="profile" aria-label="Resume">
          {(p.summary || p.experience_summary) && <p>{p.summary || p.experience_summary}</p>}
          <h3>Skills</h3>
          <p className="tags">{a.skills.map((s) => <span key={s} className="tag">{s}</span>)}</p>
          {p.experience && p.experience.length > 0 && (
            <>
              <h3>Experience</h3>
              <ul className="plain">
                {p.experience.map((e, i) => (
                  <li key={i}>
                    <strong>{e.title}</strong>{e.company ? `, ${e.company}` : ""}
                    {e.period && <span className="muted small"> ({e.period})</span>}
                  </li>
                ))}
              </ul>
            </>
          )}
          {p.education && p.education.length > 0 && (
            <>
              <h3>Education</h3>
              <ul className="plain">{p.education.map((e) => <li key={e}>{e}</li>)}</ul>
            </>
          )}
          {p.certifications && p.certifications.length > 0 && (
            <>
              <h3>Certifications</h3>
              <ul className="plain">{p.certifications.map((c) => <li key={c}>{c}</li>)}</ul>
            </>
          )}
          <button className="link link-danger small" onClick={remove}>Remove from talent pool</button>
        </aside>
      </div>
    </div>
  );
}

function FitRow({ rank, match, applicantId, onScreened }: {
  rank: number;
  match: JobMatch;
  applicantId: number;
  onScreened: () => void;
}) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const j = match.job;

  async function screen() {
    setBusy(true);
    setError(null);
    try {
      const cand = await api.screenApplicant(j.id, applicantId);
      onScreened();
      navigate(`/jobs/${j.id}/c/${cand.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setBusy(false);
    }
  }

  return (
    <li className="fit">
      <span className="row-rank">{rank}</span>
      <div className="fit-body">
        <Link to={`/jobs/${j.id}`} className="fit-title">{j.title}</Link>
        <span className="fit-sub">
          {j.company?.name}, {j.location}. {j.level} ({yearsLabel(j)}): <span className="muted">{match.experience_note.split("(")[1]?.replace(")", "") ?? ""}</span>
        </span>
        <SkillStrip skills={match.skills} compact />
        {error && <span className="banner banner-error">{error}</span>}
      </div>
      <div className="fit-side">
        <Score value={match.score} label="Match" />
        <button className="link small" onClick={screen} disabled={busy}>
          {busy ? "Screening…" : "Screen for this role"}
        </button>
      </div>
    </li>
  );
}
