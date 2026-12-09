import { Link, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useResource } from "../hooks";
import type { CandidateSummary } from "../types";
import UploadZone from "./UploadZone";
import SkillStrip from "./SkillStrip";
import CandidatePanel from "./CandidatePanel";

const isPending = (c: CandidateSummary) => c.status === "queued" || c.status === "processing";

export default function JobView({ onChange }: { onChange: () => void }) {
  const jobId = Number(useParams().jobId);
  const navigate = useNavigate();
  const job = useResource(() => api.getJob(jobId), [jobId]);
  const cands = useResource(
    () => api.listCandidates(jobId),
    [jobId],
    (list) => list.some(isPending),
  );

  if (job.error) return <p className="banner banner-error">{job.error}</p>;
  if (!job.data) return null;
  const j = job.data;
  const list = cands.data ?? [];
  const ranked = list.filter((c) => c.status === "completed");
  const pending = list.filter(isPending);
  const filtered = list.filter((c) => c.status === "rejected" || c.status === "failed");

  async function afterUpload() {
    // restart polling and refresh rail counts
    const d = await cands.refresh();
    if (d?.some(isPending)) pollUntilDone();
    onChange();
  }

  function pollUntilDone() {
    const t = setInterval(async () => {
      const d = await cands.refresh();
      if (!d?.some(isPending)) {
        clearInterval(t);
        onChange();
      }
    }, 1500);
  }

  async function deleteRole() {
    if (!confirm(`Delete "${j.title}" and all ${list.length} uploaded resumes? This can't be undone.`)) return;
    await api.deleteJob(j.id);
    onChange();
    navigate("/");
  }

  return (
    <div className="job">
      <header className="job-head">
        <div>
          <h1>{j.title}</h1>
          <p className="job-reqs">
            Needs {j.required_skills.join(", ") || "no specific skills"}
            {j.min_years_experience > 0 && `, ${j.min_years_experience}+ years`}
            {j.nice_to_have_skills.length > 0 && (
              <span className="muted">. Bonus: {j.nice_to_have_skills.join(", ")}</span>
            )}
          </p>
        </div>
        <div className="job-actions">
          {ranked.length > 0 && (
            <a className="btn btn-quiet" href={api.exportUrl(j.id)}>
              Download CSV
            </a>
          )}
          <button className="btn btn-quiet btn-danger" onClick={deleteRole}>
            Delete role
          </button>
        </div>
      </header>

      <UploadZone jobId={j.id} onUploaded={afterUpload} compact={list.length > 0} />

      {pending.length > 0 && (
        <p className="progress" role="status">
          <span className="progress-dot" aria-hidden /> Screening {pending.length} resume{pending.length > 1 && "s"}…
        </p>
      )}

      {ranked.length > 0 && (
        <section aria-labelledby="shortlist-h">
          <h2 id="shortlist-h" className="section-h">
            Shortlist <span className="muted">{ranked.length} ranked by fit</span>
          </h2>
          <ol className="shortlist">
            {ranked.map((c, i) => (
              <li key={c.id}>
                <Link to={`c/${c.id}`} className="row">
                  <span className="row-rank">{i + 1}</span>
                  <span className="row-who">
                    <span className="row-name">{c.name || "Unnamed candidate"}</span>
                    <span className="row-file">{c.file_name}</span>
                    {c.injection_flagged && <span className="flag">Tried to instruct the AI</span>}
                  </span>
                  <span className="row-skills">
                    {c.skill_match && <SkillStrip skills={c.skill_match} compact />}
                  </span>
                  <Score value={c.final_score ?? 0} />
                </Link>
              </li>
            ))}
          </ol>
          <Legend />
        </section>
      )}

      {filtered.length > 0 && (
        <details className="filtered">
          <summary>
            {filtered.length} file{filtered.length > 1 && "s"} set aside
          </summary>
          <ul>
            {filtered.map((c) => (
              <li key={c.id}>
                <span className="row-file">{c.file_name}</span>
                <span className="muted">
                  {c.status === "failed" ? c.error : c.rejection_reason}
                </span>
                {c.status === "failed" && (
                  <button className="link" onClick={async () => { await api.retryCandidate(c.id); afterUpload(); }}>
                    Try again
                  </button>
                )}
              </li>
            ))}
          </ul>
        </details>
      )}

      <Routes>
        <Route path="c/:candidateId" element={<CandidatePanel onDeleted={afterUpload} />} />
      </Routes>
    </div>
  );
}

export function Score({ value }: { value: number }) {
  const tier = value >= 75 ? "high" : value >= 50 ? "mid" : "low";
  return (
    <span className={`score score-${tier}`} aria-label={`Score ${value} out of 100`}>
      {value}
    </span>
  );
}

function Legend() {
  return (
    <p className="legend" aria-hidden>
      <span className="skill skill-matched">has it</span>
      <span className="skill skill-partial">related</span>
      <span className="skill skill-missing">missing</span>
    </p>
  );
}
