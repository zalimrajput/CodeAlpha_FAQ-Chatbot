from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import pandas as pd
from nltk import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


FAQ_DATASET_PATH: Final[Path] = Path(__file__).resolve().parent / "data" / "faq_dataset.csv"
DEFAULT_SIMILARITY_THRESHOLD: Final[float] = 0.2
STOP_WORDS: Final[frozenset[str]] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "because", "been", "being",
        "but", "by", "can", "could", "did", "do", "does", "doing", "for", "from",
        "had", "has", "have", "having", "he", "her", "hers", "him", "his", "i",
        "if", "in", "into", "is", "it", "its", "me", "my", "of", "on", "or",
        "our", "ours", "she", "so", "such", "than", "that", "their", "theirs",
        "them", "then", "there", "these", "they", "this", "those", "through", "to",
        "was", "we", "were", "will", "with", "you", "your",
    }
)


def tokenize_text(text: str) -> list[str]:
    """Lowercase and tokenize while retaining question words and negations."""
    tokens = word_tokenize(text.lower(), preserve_line=True)
    return [
        token
        for token in tokens
        if token.isalnum() and token not in STOP_WORDS
    ]


@dataclass(frozen=True)
class FAQMatch:
    answer: str | None
    matched_question: str | None
    similarity: float
    matched: bool


class FAQMatcher:
    def __init__(
        self,
        questions: list[str],
        answers: list[str],
        threshold: float = DEFAULT_SIMILARITY_THRESHOLD,
    ) -> None:
        if not 0 <= threshold <= 1:
            raise ValueError("Similarity threshold must be between 0 and 1.")
        if not questions or len(questions) != len(answers):
            raise ValueError("The FAQ dataset must contain matching questions and answers.")

        self.questions = questions
        self.answers = answers
        self.threshold = threshold
        self.vectorizer = TfidfVectorizer(
            tokenizer=tokenize_text,
            token_pattern=None,
            lowercase=False,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self.question_vectors = self.vectorizer.fit_transform(questions)

    @classmethod
    def from_csv(cls, dataset_path: Path = FAQ_DATASET_PATH) -> FAQMatcher:
        if not dataset_path.is_file():
            raise FileNotFoundError(
                f"FAQ dataset not found at {dataset_path}. "
                "Run `python preprocess_dataset.py` from the backend folder first."
            )

        frame = pd.read_csv(dataset_path, dtype=str, keep_default_na=False)
        if not {"Question", "Answer"}.issubset(frame.columns):
            raise ValueError("The FAQ dataset must contain Question and Answer columns.")

        frame = frame[["Question", "Answer"]].apply(lambda column: column.str.strip())
        frame = frame[(frame["Question"] != "") & (frame["Answer"] != "")]
        if frame.empty:
            raise ValueError("The FAQ dataset does not contain any usable question-answer pairs.")

        threshold = float(
            os.environ.get("FAQ_SIMILARITY_THRESHOLD", DEFAULT_SIMILARITY_THRESHOLD)
        )
        return cls(
            frame["Question"].tolist(),
            frame["Answer"].tolist(),
            threshold=threshold,
        )

    def find_answer(self, question: str) -> FAQMatch:
        query_vector = self.vectorizer.transform([question])
        if query_vector.nnz == 0:
            return FAQMatch(None, None, 0.0, False)

        scores = cosine_similarity(query_vector, self.question_vectors).ravel()
        best_index = int(scores.argmax())
        best_score = float(scores[best_index])
        if best_score < self.threshold:
            return FAQMatch(None, None, best_score, False)

        return FAQMatch(
            self.answers[best_index],
            self.questions[best_index],
            best_score,
            True,
        )
