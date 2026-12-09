"""Classical baseline: rank resumes by TF-IDF cosine similarity to the job description."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class TfidfRanker:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words="english")

    def rank_resumes(self, job_description: str, resume_texts: list[str]) -> list[float]:
        """Return one similarity score per resume (same order as the input)."""
        if not resume_texts:
            return []
        matrix = self.vectorizer.fit_transform([job_description, *resume_texts])
        return cosine_similarity(matrix[1:], matrix[0:1]).flatten().tolist()
