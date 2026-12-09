"""Load the demo catalogue into the database and optionally write a Markdown report.

    python scripts/seed_demo_data.py                 # seed if empty
    python scripts/seed_demo_data.py --reset         # wipe demo data and seed again
    python scripts/seed_demo_data.py --report docs/demo_data.md
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlmodel import Session, select  # noqa: E402

from app.db import Applicant, Company, Job, get_engine, init_db  # noqa: E402
from app.seed.loader import seed_demo_data  # noqa: E402
from app.seed.roles import LEVELS  # noqa: E402
from app.services.matching import job_like, person_like, rank_jobs_for_people  # noqa: E402


def write_report(session: Session, path: Path) -> None:
    companies = {c.id: c for c in session.exec(select(Company)).all()}
    jobs = list(session.exec(select(Job).where(Job.company_id != None)).all())  # noqa: E711
    by_id = {j.id: j for j in jobs}
    applicants = list(session.exec(select(Applicant).where(Applicant.source == "seed").order_by(Applicant.id)).all())
    grid = rank_jobs_for_people([person_like(a) for a in applicants], [job_like(j) for j in jobs], 3)

    cats = Counter(j.category for j in jobs)
    levels = Counter(j.level for j in jobs)
    lines = [
        "# Demo data", "",
        f"{len(companies)} fictional companies, {len(jobs)} open roles and {len(applicants)} applicants with resumes, "
        "all stored in the database by `scripts/seed_demo_data.py`. Every name, company and resume is invented.", "",
        "## Roles by category", "", "| Category | Roles |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in sorted(cats.items(), key=lambda kv: -kv[1])], "",
        "## Roles by level", "", "| Level | Experience | Roles |", "|---|---|---|",
        *[f"| {lv} | {lo:g}{'+' if hi is None else f'–{hi:g}'} yrs | {levels.get(lv, 0)} |"
          for lv, (lo, hi) in LEVELS.items()], "",
        "## Each applicant's three best-matching roles", "",
        "Ranked against all roles by skills (with synonyms and related skills), experience for the level, "
        "nice-to-have skills and wording overlap.", "",
        "| Applicant | Experience | #1 match | #2 match | #3 match |", "|---|---|---|---|---|",
    ]
    for a in applicants:
        cells = []
        for m in grid[a.id]:
            j = by_id[m["job_id"]]
            cells.append(f"**{m['score']}** {j.title}, {companies[j.company_id].name}")
        y = a.years_experience or 0
        yrs = "fresher" if not y else f"{y:g} yr" + ("" if y == 1 else "s")
        lines.append(f"| {a.name} ({a.headline}) | {yrs} | " + " | ".join(cells) + " |")
    lines += ["", "## Companies", "", "| Company | Industry | HQ | Open roles |", "|---|---|---|---|"]
    per_company = Counter(j.company_id for j in jobs)
    for c in sorted(companies.values(), key=lambda c: c.name):
        lines.append(f"| {c.name} | {c.industry} | {c.headquarters} | {per_company[c.id]} |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report written to {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reset", action="store_true", help="delete existing demo data first")
    ap.add_argument("--report", type=Path, help="write a Markdown summary to this path")
    args = ap.parse_args()

    init_db()
    with Session(get_engine()) as s:
        r = seed_demo_data(s, reset=args.reset)
        state = "created" if r.created else "already present"
        print(f"Demo data {state}: {r.companies} companies, {r.jobs} roles, {r.applicants} applicants "
              f"in {get_engine().url}")
        if args.report:
            write_report(s, args.report)


if __name__ == "__main__":
    main()
