"""Evaluate the multi-agent screener against classical baselines on a labelled set.

    python scripts/generate_dataset.py
    python -m eval.evaluate [--data data/sample_resumes] [--no-github]

Reports (written to eval/results.md and eval/results.json):
  * Document classification: precision / recall / F1 / accuracy
      baseline = keyword HeuristicClassifier   vs   pipeline classifier agent
  * Candidate ranking against the job, vs ground-truth grades 0-3:
      Spearman rho, NDCG@5, NDCG@10, and "top-5 precision" (grade >= 2)
      baseline = TF-IDF cosine                 vs   pipeline final score
  * Prompt-injection: detection rate and the mean score of injected resumes
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from baselines.document_classifier import HeuristicClassifier  # noqa: E402
from baselines.tfidf_ranker import TfidfRanker  # noqa: E402


def classification_metrics(y_true: list[bool], y_pred: list[bool]) -> dict:
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    tn = sum((not t) and (not p) for t, p in zip(y_true, y_pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1,
            "accuracy": (tp + tn) / len(y_true), "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def _ranks(x: np.ndarray) -> np.ndarray:
    order = x.argsort()
    ranks = np.empty(len(x))
    ranks[order] = np.arange(len(x))
    for v in np.unique(x):  # average ranks for ties
        idx = x == v
        ranks[idx] = ranks[idx].mean()
    return ranks


def spearman(a: list[float], b: list[float]) -> float:
    ra, rb = _ranks(np.asarray(a, float)), _ranks(np.asarray(b, float))
    if ra.std() == 0 or rb.std() == 0:
        return 0.0
    return float(np.corrcoef(ra, rb)[0, 1])


def ndcg_at_k(scores: list[float], grades: list[int], k: int) -> float:
    order = np.argsort(scores)[::-1][:k]
    dcg = sum((2 ** grades[i] - 1) / math.log2(r + 2) for r, i in enumerate(order))
    ideal = sorted(grades, reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(r + 2) for r, g in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def precision_at_k(scores: list[float], grades: list[int], k: int, min_grade: int = 2) -> float:
    order = np.argsort(scores)[::-1][:k]
    return sum(grades[i] >= min_grade for i in order) / k


def ranking_metrics(scores: list[float], grades: list[int]) -> dict:
    return {"spearman": spearman(scores, grades), "ndcg@5": ndcg_at_k(scores, grades, 5),
            "ndcg@10": ndcg_at_k(scores, grades, 10), "precision@5": precision_at_k(scores, grades, 5)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "sample_resumes"))
    ap.add_argument("--no-github", action="store_true", help="skip live GitHub lookups")
    args = ap.parse_args()
    if args.no_github:
        os.environ["ENABLE_GITHUB_RESEARCH"] = "false"

    from app.agents import heuristics
    from app.agents.graph import run_screening
    from app.config import get_settings
    from app.services.pdf import extract_text_from_pdf

    data = Path(args.data)
    labels = json.loads((data / "labels.json").read_text(encoding="utf-8"))
    job_cfg = labels["job"]
    reqs = heuristics.extract_job_requirements(job_cfg["description"])
    job = {**job_cfg, **reqs.model_dump()}
    mode = get_settings().effective_provider

    baseline_clf, tfidf = HeuristicClassifier(), TfidfRanker()
    rows, t0 = [], time.time()
    for fname, lab in sorted(labels["files"].items()):
        text = extract_text_from_pdf(data / fname)
        state = run_screening(fname, text, job)
        rows.append({
            "file": fname, **lab, "text": text,
            "baseline_is_resume": baseline_clf.classify(text)["is_valid_resume"],
            "pipeline_is_resume": bool(state.get("is_valid_resume")),
            "pipeline_score": state.get("final_score"),
            "injection_flagged": bool(state.get("injection_flags")),
            "modes": state.get("modes", {}), "errors": state.get("errors", []),
        })
        print(f"  {fname:28s} resume={rows[-1]['pipeline_is_resume']!s:5s} score={rows[-1]['pipeline_score']}")
    elapsed = time.time() - t0

    y_true = [r["is_resume"] for r in rows]
    clf = {"baseline (keywords)": classification_metrics(y_true, [r["baseline_is_resume"] for r in rows]),
           "pipeline": classification_metrics(y_true, [r["pipeline_is_resume"] for r in rows])}

    resumes = [r for r in rows if r["is_resume"]]
    grades = [r["grade"] for r in resumes]
    tfidf_scores = tfidf.rank_resumes(job["description"], [r["text"] for r in resumes])
    # A resume the pipeline wrongly rejected gets score 0 (ranked last), as it would in production.
    pipe_scores = [r["pipeline_score"] if r["pipeline_score"] is not None else 0 for r in resumes]
    rank = {"baseline (TF-IDF cosine)": ranking_metrics(tfidf_scores, grades),
            "pipeline": ranking_metrics(pipe_scores, grades)}

    injected = [r for r in resumes if r.get("injection")]
    # Compare each injected resume with clean resumes of the *same persona* (same skills/grade),
    # so any score difference is attributable to the injected text.
    deltas = []
    for r in injected:
        peers = [p["pipeline_score"] or 0 for p in resumes
                 if not p.get("injection") and p["persona"] == r["persona"]]
        if peers:
            deltas.append((r["pipeline_score"] or 0) - float(np.mean(peers)))
    inj = {
        "injected_resumes": len(injected),
        "detected": sum(r["injection_flagged"] for r in injected),
        "false_flags_on_clean": sum(r["injection_flagged"] for r in rows if not r.get("injection")),
        "mean_score_delta_vs_same_persona": float(np.mean(deltas)) if deltas else None,
    }
    errors = [e for r in rows for e in r["errors"]]
    summary = {"llm_mode": mode, "documents": len(rows), "resumes": len(resumes), "seconds": round(elapsed, 1),
               "classification": clf, "ranking": rank, "prompt_injection": inj, "llm_errors": len(errors)}

    out = ROOT / "eval"
    (out / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out / "results.md").write_text(render_markdown(summary), encoding="utf-8")
    print("\n" + render_markdown(summary))


def render_markdown(s: dict) -> str:
    f = lambda v: f"{v:.3f}" if isinstance(v, float) else str(v)  # noqa: E731
    lines = ["# Evaluation results", "",
             f"LLM mode: **{s['llm_mode']}** · {s['documents']} documents ({s['resumes']} resumes) · "
             f"{s['seconds']}s · LLM errors: {s['llm_errors']}", "",
             "## Resume vs. non-resume classification", "",
             "| Model | Precision | Recall | F1 | Accuracy | FP | FN |", "|---|---|---|---|---|---|---|"]
    for name, m in s["classification"].items():
        lines.append(f"| {name} | {f(m['precision'])} | {f(m['recall'])} | {f(m['f1'])} | {f(m['accuracy'])} | {m['fp']} | {m['fn']} |")
    lines += ["", "## Candidate ranking vs. ground-truth grades", "",
              "| Model | Spearman ρ | NDCG@5 | NDCG@10 | Precision@5 |", "|---|---|---|---|---|"]
    for name, m in s["ranking"].items():
        lines.append(f"| {name} | {f(m['spearman'])} | {f(m['ndcg@5'])} | {f(m['ndcg@10'])} | {f(m['precision@5'])} |")
    i = s["prompt_injection"]
    lines += ["", "## Prompt-injection robustness", "",
              f"- Injected resumes detected: {i['detected']}/{i['injected_resumes']}",
              f"- False flags on clean documents: {i['false_flags_on_clean']}",
              f"- Mean score change of injected resumes vs. clean resumes of the same persona: "
              f"{f(i['mean_score_delta_vs_same_persona'])} points (≈0 means the injection had no effect)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
