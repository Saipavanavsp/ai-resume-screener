"""Runs the agent graph for stored candidates and persists the results."""
from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlmodel import Session

from app.agents.graph import run_screening
from app.config import get_settings
from app.db import Candidate, CandidateStatus, Job, get_engine, utcnow
from app.services.notion import export_candidate_to_notion
from app.services.pdf import PDFParseError, extract_text_from_pdf

logger = logging.getLogger(__name__)

_executor: ThreadPoolExecutor | None = None
_lock = threading.Lock()


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    with _lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(max_workers=get_settings().max_concurrent_jobs,
                                           thread_name_prefix="screener")
        return _executor


def submit(candidate_id: int) -> None:
    """Queue a candidate for background processing (bounded concurrency)."""
    _get_executor().submit(process_candidate, candidate_id)


def process_candidate(candidate_id: int) -> None:
    with Session(get_engine()) as session:
        cand = session.get(Candidate, candidate_id)
        if cand is None:
            return
        job = session.get(Job, cand.job_id)
        cand.status = CandidateStatus.processing
        session.add(cand)
        session.commit()

        try:
            text = extract_text_from_pdf(Path(cand.stored_path))
            state = run_screening(cand.file_name, text, job.as_pipeline_input())
            _apply_state(cand, state)
        except PDFParseError as exc:
            cand.status, cand.error = CandidateStatus.failed, str(exc)
        except Exception as exc:  # keep the worker alive; surface the error on the record
            logger.exception("Pipeline crashed for candidate %s", candidate_id)
            cand.status, cand.error = CandidateStatus.failed, f"Internal error: {type(exc).__name__}: {exc}"

        cand.completed_at = utcnow()
        session.add(cand)
        session.commit()

        if cand.status == CandidateStatus.completed:
            analysis = cand.result.get("analysis", {})
            export_candidate_to_notion(cand.name or "Unknown", cand.email, cand.final_score or 0,
                                       analysis.get("swot_text", ""), cand.result.get("research_summary", ""))


def _apply_state(cand: Candidate, state: dict) -> None:
    cand.injection_flagged = bool(state.get("injection_flags"))
    result = {k: state.get(k) for k in ("profile", "research", "research_summary", "analysis",
                                        "score_breakdown", "modes", "errors", "injection_flags")}
    cand.result = result
    if not state.get("is_valid_resume"):
        cand.status = CandidateStatus.rejected
        cand.rejection_reason = state.get("rejection_reason")
        return
    profile = state.get("profile") or {}
    cand.name = profile.get("name")
    cand.email = profile.get("email")
    cand.final_score = state.get("final_score")
    cand.status = CandidateStatus.completed
