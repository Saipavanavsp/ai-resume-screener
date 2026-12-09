import type { CandidateDetail, CandidateSummary, Health, Job, UploadResult } from "./types";

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("Can't reach the screening server. Check that the API is running on port 8000.");
  }
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(detail);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  health: () => request<Health>("/api/health"),
  listJobs: () => request<Job[]>("/api/jobs"),
  getJob: (id: number) => request<Job>(`/api/jobs/${id}`),
  createJob: (body: {
    title: string;
    description: string;
    required_skills?: string[];
    min_years_experience?: number;
  }) => request<Job>("/api/jobs", json(body)),
  deleteJob: (id: number) => request<void>(`/api/jobs/${id}`, { method: "DELETE" }),
  listCandidates: (jobId: number) => request<CandidateSummary[]>(`/api/jobs/${jobId}/candidates`),
  getCandidate: (id: number) => request<CandidateDetail>(`/api/candidates/${id}`),
  retryCandidate: (id: number) => request<CandidateSummary>(`/api/candidates/${id}/retry`, { method: "POST" }),
  deleteCandidate: (id: number) => request<void>(`/api/candidates/${id}`, { method: "DELETE" }),
  upload: (jobId: number, files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return request<UploadResult[]>(`/api/jobs/${jobId}/resumes`, { method: "POST", body: form });
  },
  exportUrl: (jobId: number) => `/api/jobs/${jobId}/export.csv`,
};
