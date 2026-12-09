export type CandidateStatus = "queued" | "processing" | "completed" | "rejected" | "failed";

export interface Job {
  id: number;
  title: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  min_years_experience: number;
  created_at: string;
  counts: Record<CandidateStatus, number>;
}

export interface CandidateSummary {
  id: number;
  job_id: number;
  file_name: string;
  status: CandidateStatus;
  name: string | null;
  email: string | null;
  final_score: number | null;
  rejection_reason: string | null;
  error: string | null;
  injection_flagged: boolean;
  created_at: string;
  completed_at: string | null;
  skill_match: SkillBreakdown | null;
}

export interface SkillBreakdown {
  matched: string[];
  partial: string[];
  missing: string[];
  nice_to_have_matched: string[];
  coverage: number;
}

export interface CandidateResult {
  profile?: {
    name: string;
    email: string | null;
    phone: string | null;
    github_username: string | null;
    skills: string[];
    total_years_experience: number;
    experience: { title: string; company: string; years: number }[];
    education: string[];
    experience_summary: string;
  };
  research?: {
    status: "ok" | "skipped" | "not_found" | "error";
    note?: string;
    profile_url?: string;
    original_repos?: number;
    top_languages?: string[];
    verified_skills?: string[];
    unverified_skills?: string[];
    days_since_last_push?: number | null;
    top_repos?: { name: string; stars: number; url: string }[];
  };
  research_summary?: string;
  analysis?: {
    score: number;
    strengths: string[];
    weaknesses: string[];
    opportunities: string[];
    threats: string[];
    summary: string;
  };
  score_breakdown?: {
    components: Record<string, number>;
    weights: Record<string, number>;
    skills: SkillBreakdown;
  };
  modes?: Record<string, "llm" | "heuristic">;
  errors?: string[];
  injection_flags?: string[];
}

export interface CandidateDetail extends CandidateSummary {
  result: CandidateResult;
}

export interface UploadResult {
  file_name: string;
  accepted: boolean;
  candidate_id: number | null;
  error: string | null;
}

export interface Health {
  status: string;
  llm_provider: string;
  llm_mode: string;
  model: string | null;
}
