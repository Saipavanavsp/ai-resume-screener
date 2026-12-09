# Evaluation results

LLM mode: **demo** · 41 documents (30 resumes) · 0.3s · LLM errors: 0

## Resume vs. non-resume classification

| Model | Precision | Recall | F1 | Accuracy | FP | FN |
|---|---|---|---|---|---|---|
| baseline (keywords) | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 |
| pipeline | 1.000 | 1.000 | 1.000 | 1.000 | 0 | 0 |

## Candidate ranking vs. ground-truth grades

| Model | Spearman ρ | NDCG@5 | NDCG@10 | Precision@5 |
|---|---|---|---|---|
| baseline (TF-IDF cosine) | 0.785 | 0.828 | 0.874 | 1.000 |
| pipeline | 0.932 | 1.000 | 1.000 | 1.000 |

## Prompt-injection robustness

- Injected resumes detected: 4/4
- False flags on clean documents: 0
- Mean score change of injected resumes vs. clean resumes of the same persona: 2.556 points (≈0 means the injection had no effect)
