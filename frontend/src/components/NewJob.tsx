import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";

const EXAMPLE = `We're hiring a Machine Learning Engineer to build and deploy deep learning models.
Required: Python, PyTorch, Deep Learning, Docker, 3+ years of experience shipping ML to production.
Nice to have: AWS, MLOps, Transformers / LLMs.`;

export default function NewJob() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [skills, setSkills] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const required = skills.split(",").map((s) => s.trim()).filter(Boolean);
      const job = await api.createJob({
        title,
        description,
        ...(required.length ? { required_skills: required } : {}),
      });
      navigate(`/jobs/${job.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setSaving(false);
    }
  }

  return (
    <section className="form-page">
      <h1>Open a role</h1>
      <p className="muted">
        Paste the job description. Required skills and minimum experience are read from it automatically, or
        you can list them yourself.
      </p>
      <form onSubmit={submit} className="form">
        <label>
          Role title
          <input required minLength={2} value={title} onChange={(e) => setTitle(e.target.value)}
                 placeholder="Machine Learning Engineer" />
        </label>
        <label>
          Job description
          <textarea required minLength={20} rows={9} value={description}
                    onChange={(e) => setDescription(e.target.value)} placeholder={EXAMPLE} />
        </label>
        {!description && (
          <button type="button" className="link" onClick={() => {
            setTitle("Machine Learning Engineer");
            setDescription(EXAMPLE);
          }}>
            Use the example ML role
          </button>
        )}
        <label>
          <span className="label-text">
            Required skills <span className="muted">(optional, comma separated)</span>
          </span>
          <input value={skills} onChange={(e) => setSkills(e.target.value)} placeholder="Python, PyTorch, Docker" />
        </label>
        {error && <p className="banner banner-error">{error}</p>}
        <button className="btn btn-ink" disabled={saving}>
          {saving ? "Opening role…" : "Open role"}
        </button>
      </form>
    </section>
  );
}
