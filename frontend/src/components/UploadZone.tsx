import { DragEvent, useRef, useState } from "react";
import { api } from "../api";
import type { UploadResult } from "../types";

export default function UploadZone({ jobId, onUploaded, compact }: {
  jobId: number;
  onUploaded: () => void;
  compact: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [rejected, setRejected] = useState<UploadResult[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function send(files: File[]) {
    if (!files.length) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.upload(jobId, files);
      setRejected(res.filter((r) => !r.accepted));
      onUploaded();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  function drop(e: DragEvent) {
    e.preventDefault();
    setOver(false);
    send(Array.from(e.dataTransfer.files));
  }

  return (
    <div>
      <div
        className={`drop ${over ? "drop-over" : ""} ${compact ? "drop-compact" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={drop}
      >
        <p className="drop-text">
          {busy ? "Uploading…" : compact ? "Drop more resumes here, or" : "Drop the resume pile here, or"}{" "}
          {!busy && (
            <button type="button" className="link" onClick={() => input.current?.click()}>
              choose PDFs
            </button>
          )}
        </p>
        {!compact && <p className="muted small">PDF only, up to 5 MB each, 50 at a time.</p>}
        <input ref={input} type="file" accept="application/pdf,.pdf" multiple hidden
               onChange={(e) => send(Array.from(e.target.files ?? []))} />
      </div>
      {error && <p className="banner banner-error">{error}</p>}
      {rejected.length > 0 && (
        <div className="banner banner-error">
          Not uploaded:
          <ul>{rejected.map((r) => <li key={r.file_name}>{r.file_name}: {r.error}</li>)}</ul>
        </div>
      )}
    </div>
  );
}
