import type {
  Applicant, ApplicantDetail, CandidateDetail, CandidateSummary, Company, Health, Job, JobMatch, TalentMatch,
  UploadResult,
} from "./types";

export interface JobFilters {
  q?: string;
  category?: string;
  level?: string;
  work_mode?: string;
  company_id?: number;
  screening?: boolean;
}

export interface Facet {
  name: string;
  count: number;
}

export interface Stats {
  jobs: number;
  companies: number;
  applicants: number;
  screenings: number;
  categories: Facet[];
  levels: Facet[];
  work_modes: Facet[];
}

const qs = (params: object) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== undefined && v !== "" && p.set(k, String(v)));
  const s = p.toString();
  return s ? `?${s}` : "";
};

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
  stats: () => request<Stats>("/api/stats"),
  listJobs: (filters: JobFilters = {}) => request<Job[]>(`/api/jobs${qs(filters)}`),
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
  talent: (jobId: number, limit = 5) => request<TalentMatch[]>(`/api/jobs/${jobId}/talent?limit=${limit}`),
  screenApplicant: (jobId: number, applicantId: number) =>
    request<CandidateSummary>(`/api/jobs/${jobId}/applicants/${applicantId}/screen`, { method: "POST" }),
  listCompanies: () => request<Company[]>("/api/companies"),
  getCompany: (id: number) => request<Company>(`/api/companies/${id}`),
  listApplicants: (top = 3) => request<Applicant[]>(`/api/applicants?top=${top}`),
  getApplicant: (id: number) => request<ApplicantDetail>(`/api/applicants/${id}`),
  applicantMatches: (id: number, limit = 20, category?: string) =>
    request<JobMatch[]>(`/api/applicants/${id}/matches${qs({ limit, category })}`),
  applicantPdfUrl: (id: number) => `/api/applicants/${id}/resume.pdf`,
  uploadApplicant: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ApplicantDetail>("/api/applicants", { method: "POST", body: form });
  },
  deleteApplicant: (id: number) => request<void>(`/api/applicants/${id}`, { method: "DELETE" }),
  seedDemo: () => request<{ created: boolean; companies: number; jobs: number; applicants: number }>(
    "/api/demo/seed", { method: "POST" }),
};
