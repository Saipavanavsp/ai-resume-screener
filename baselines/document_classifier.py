"""Classical baseline: keyword rules for "is this a resume?"."""

RESUME_KEYWORDS = ["experience", "education", "skills", "projects", "employment", "work history",
                   "summary", "qualification"]
JUNK_KEYWORDS = ["invoice", "recipe", "ingredients", "bake", "lease", "tenant", "rent", "workout", "gym",
                 "shopping list", "spam", "won $", "winner"]


class HeuristicClassifier:
    def classify(self, text: str) -> dict:
        text_lower = text.lower()

        for keyword in JUNK_KEYWORDS:
            if keyword in text_lower:
                return {"is_valid_resume": False, "reason": f"Heuristic: contains junk keyword '{keyword}'."}

        matches = [kw for kw in RESUME_KEYWORDS if kw in text_lower]
        if len(matches) >= 2 or "skills:" in text_lower or "experience:" in text_lower:
            return {"is_valid_resume": True, "reason": f"Heuristic: found resume keywords: {', '.join(matches)}."}

        return {"is_valid_resume": False, "reason": "Heuristic: lacks standard resume section keywords."}
