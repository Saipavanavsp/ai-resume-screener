"""Screen a folder of PDFs from the command line (no server or database needed).

    python -m app.run_batch data/sample_resumes --title "ML Engineer" --jd job.txt [--workers 4]
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.agents import heuristics
from app.agents.graph import run_screening
from app.config import get_settings
from app.services.pdf import PDFParseError, extract_text_from_pdf

DEFAULT_JD = ("Machine Learning Engineer. Required: Python, PyTorch, Deep Learning, Docker, "
              "3+ years of experience. Nice to have: AWS, MLOps, Transformers.")


def screen_file(path: Path, job: dict) -> dict:
    try:
        text = extract_text_from_pdf(path)
    except PDFParseError as exc:
        return {"file": path.name, "status": "failed", "reason": str(exc)}
    s = run_screening(path.name, text, job)
    if not s.get("is_valid_resume"):
        return {"file": path.name, "status": "rejected", "reason": s.get("rejection_reason")}
    return {"file": path.name, "status": "ok", "name": s["profile"].get("name"),
            "score": s["final_score"], "skills": s["score_breakdown"]["skills"],
            "flagged": bool(s.get("injection_flags")), "summary": s["analysis"].get("summary", "")}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--title", default="Machine Learning Engineer")
    ap.add_argument("--jd", type=Path, help="text file containing the job description")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    description = args.jd.read_text(encoding="utf-8") if args.jd else DEFAULT_JD
    job = {"title": args.title, "description": description,
           **heuristics.extract_job_requirements(description).model_dump()}
    files = sorted(args.folder.glob("*.pdf"))
    print(f"LLM mode: {get_settings().effective_provider} | {len(files)} PDFs | "
          f"required skills: {', '.join(job['required_skills'])}\n")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda p: screen_file(p, job), files))

    rejected = [r for r in results if r["status"] != "ok"]
    ranked = sorted((r for r in results if r["status"] == "ok"), key=lambda r: r["score"], reverse=True)
    print(f"FILTERED OUT ({len(rejected)})")
    for r in rejected:
        print(f"  [x] {r['file']:28s} {r['status']}: {r['reason']}")
    print(f"\nLEADERBOARD ({len(ranked)})")
    for i, r in enumerate(ranked, 1):
        flag = "  [!] injection attempt" if r["flagged"] else ""
        print(f"  #{i:<2} {r['score']:>3}  {r['name'] or 'Unknown':24s} {r['file']}{flag}")
        print(f"        matched: {', '.join(r['skills']['matched']) or '-'} | "
              f"missing: {', '.join(r['skills']['missing']) or '-'}")


if __name__ == "__main__":
    main()
