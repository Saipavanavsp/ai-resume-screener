export type CandidateStatus = "queued" | "processing" | "completed" | "rejected" | "failed";

export interface CompanyRef {
  id: number;
  name: string;
  industry: string;
  headquarters: string;
}

export interface Company extends CompanyRef {
  employees: number;
  description: string;
  open_roles: number;
  categories: string[];
}

export interface Job {
  id: number;
  title: string;
  description: string;
  required_skills: string[];
  nice_to_have_skills: string[];
  min_years_experience: number;
  max_years_experience: number | null;
  category: string | null;
  level: string | null;
  location: string | null;
  work_mode: string | null;
  company: CompanyRef | null;
  created_at: string;
  counts: Record<CandidateStatus, number>;
}

export interface MatchBreakdown {
  score: number;
  components: { skills: number; experience: number; nice_to_have: number; semantic: number };
  skills: SkillBreakdown;
  experience_note: string;
}

export interface JobMatch extends MatchBreakdown {
  job: Job;
}

export interface ApplicantRef {
  id: number;
  name: string;
  headline: string;
  years_experience: number;
  location: string | null;
}

export interface TalentMatch extends MatchBreakdown {
  applicant: ApplicantRef;
  candidate_id: number | null;
  candidate_status: CandidateStatus | null;
}

export interface Applicant extends ApplicantRef {
  email: string | null;
  skills: string[];
  source: "seed" | "upload";
  created_at: string;
  top_matches: JobMatch[];
}

export interface ApplicantDetail extends Applicant {
  phone: string | null;
  resume_text: string;
  file_name: string;
  has_pdf: boolean;
  profile: {
    summary?: string;
    experience_summary?: string;
    education?: string[];
    experience?: { title: string; company: string; period?: string; years?: number }[];
    certifications?: string[];
  };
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
  applicant_id: number | null;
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
