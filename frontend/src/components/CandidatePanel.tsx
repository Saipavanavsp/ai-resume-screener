import { useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useResource } from "../hooks";
import SkillStrip from "./SkillStrip";
import { Score } from "./JobView";

const COMPONENT_LABELS: Record<string, string> = {
  judge: "AI judgement of overall fit",
  skill_coverage: "Required skills covered",
  semantic: "Wording overlap with the job description",
  github: "Skills backed by GitHub work",
};

export default function CandidatePanel({ onDeleted }: { onDeleted: () => void }) {
  const id = Number(useParams().candidateId);
  const navigate = useNavigate();
  const { data: c, error } = useResource(() => api.getCandidate(id), [id]);
  const close = () => navigate("..", { relative: "path" });

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && navigate("..", { relative: "path" });
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigate]);

  async function remove() {
    if (!c || !confirm(`Remove ${c.name || c.file_name} from this role?`)) return;
    await api.deleteCandidate(c.id);
    onDeleted();
    close();
  }

  const r = c?.result;
  const a = r?.analysis;
  const bd = r?.score_breakdown;
  const p = r?.profile;
  const gh = r?.research;
  const heuristic = r?.modes && Object.values(r.modes).includes("heuristic");

  return (
    <>
      <Link to=".." relative="path" className="scrim" aria-label="Close candidate" />
      <aside className="panel" role="dialog" aria-modal="true" aria-label="Candidate details">
        <Link to=".." relative="path" className="panel-close" aria-label="Close">×</Link>
        {error && <p className="banner banner-error">{error}</p>}
        {c && (
          <>
            <header className="panel-head">
              <div>
                <h2>{c.name || "Unnamed candidate"}</h2>
                <p className="muted small">
                  {[c.email, p?.phone, p && p.total_years_experience > 0 ? `${p.total_years_experience} yrs experience` : null]
                    .filter(Boolean).join(" / ")}
                </p>
              </div>
              {c.final_score !== null && <Score value={c.final_score} />}
            </header>

            {c.injection_flagged && (
              <p className="banner banner-warn">
                This resume contains text aimed at the AI screener ("{r?.injection_flags?.[0]}"). It was treated as
                plain text and did not change the score.
              </p>
            )}
            {heuristic && (
              <p className="banner">
                Scored with offline heuristics, not an LLM{r?.errors?.length ? ` (${r.errors[0]})` : ""}.
              </p>
            )}

            {a?.summary && <p className="verdict">{a.summary}</p>}

            {bd && (
              <section>
                <h3>Required skills</h3>
                <SkillStrip skills={bd.skills} />
                {bd.skills.nice_to_have_matched.length > 0 && (
                  <p className="muted small">Bonus skills: {bd.skills.nice_to_have_matched.join(", ")}</p>
                )}
              </section>
            )}

            {bd && (
              <section>
                <h3>How the score was built</h3>
                <dl className="bars">
                  {Object.entries(bd.components).map(([k, v]) => (
                    <div key={k} className="bar">
                      <dt>
                        {COMPONENT_LABELS[k] ?? k}
                        <span className="muted"> · weight {Math.round((bd.weights[k] ?? 0) * 100)}%</span>
                      </dt>
                      <dd>
                        <span className="bar-track"><span className="bar-fill" style={{ width: `${v}%` }} /></span>
                        <span className="bar-val">{Math.round(v)}</span>
                      </dd>
                    </div>
                  ))}
                </dl>
              </section>
            )}

            {a && (
              <section className="swot">
                <SwotList title="Strengths" items={a.strengths} />
                <SwotList title="Weaknesses" items={a.weaknesses} />
                <SwotList title="Opportunities" items={a.opportunities} />
                <SwotList title="Risks" items={a.threats} />
              </section>
            )}

            <section>
              <h3>GitHub check</h3>
              {gh?.status === "ok" ? (
                <>
                  <p>
                    <a href={gh.profile_url} target="_blank" rel="noreferrer">@{p?.github_username}</a>:{" "}
                    {gh.original_repos} original repos, mostly {gh.top_languages?.join(", ") || "unknown languages"}
                    {gh.days_since_last_push != null && `, last pushed ${gh.days_since_last_push} days ago`}.
                  </p>
                  <p className="small">
                    Backed by code: {gh.verified_skills?.join(", ") || "none"}.{" "}
                    <span className="muted">No public evidence: {gh.unverified_skills?.join(", ") || "none"}.</span>
                  </p>
                </>
              ) : (
                <p className="muted">{gh?.note ?? "Not checked."}</p>
              )}
            </section>

            {p && (
              <section>
                <h3>Extracted profile</h3>
                {p.experience_summary && <p>{p.experience_summary}</p>}
                <p className="small"><strong>All skills:</strong> {p.skills.join(", ") || "none found"}</p>
                {p.education.length > 0 && <p className="small"><strong>Education:</strong> {p.education.join("; ")}</p>}
              </section>
            )}

            <footer className="panel-foot">
              <span className="muted small">{c.file_name}</span>
              <button className="link link-danger" onClick={remove}>Remove candidate</button>
            </footer>
          </>
        )}
      </aside>
    </>
  );
}

function SwotList({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h4>{title}</h4>
      {items.length ? <ul>{items.map((s) => <li key={s}>{s}</li>)}</ul> : <p className="muted small">None noted.</p>}
    </div>
  );
}
