import { Link, useNavigate } from "react-router-dom";
import { useRef, useState } from "react";
import { api } from "../api";
import { useResource } from "../hooks";
import Score from "./Score";

export default function Applicants({ onChange }: { onChange: () => void }) {
  const navigate = useNavigate();
  const applicants = useResource(() => api.listApplicants(1), []);
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function add(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const a = await api.uploadApplicant(file);
      onChange();
      navigate(`/applicants/${a.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  const list = applicants.data ?? [];

  return (
    <div className="board">
      <header className="page-head page-head-row">
        <div>
          <h1>Applicants</h1>
          <p className="muted">
            {list.length} resumes in the talent pool, each matched against every open role.
          </p>
        </div>
        <button className="btn btn-ink" onClick={() => input.current?.click()} disabled={busy}>
          {busy ? "Reading resume…" : "Add a resume"}
        </button>
        <input ref={input} type="file" accept="application/pdf,.pdf" hidden
               onChange={(e) => add(e.target.files?.[0])} />
      </header>
      {error && <p className="banner banner-error">{error}</p>}
      {applicants.error && <p className="banner banner-error">{applicants.error}</p>}

      <ol className="people">
        {list.map((a) => {
          const best = a.top_matches[0];
          return (
            <li key={a.id}>
              <Link to={`/applicants/${a.id}`} className="person">
                <span className="person-who">
                  <span className="person-name">{a.name}</span>
                  <span className="person-head">{a.headline}</span>
                  <span className="muted small">
                    {a.years_experience > 0 ? `${a.years_experience} yrs` : "Fresher"}
                    {a.location ? `, ${a.location}` : ""}
                  </span>
                </span>
                <span className="person-skills">
                  {a.skills.slice(0, 6).map((s) => <span key={s} className="tag">{s}</span>)}
                </span>
                {best && (
                  <span className="person-best">
                    <span className="muted small">Best fit</span>
                    <span className="person-best-title">{best.job.title}</span>
                    <span className="muted small">{best.job.company?.name}</span>
                  </span>
                )}
                {best && <Score value={best.score} label="Match" />}
              </Link>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
