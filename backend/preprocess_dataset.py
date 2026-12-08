from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
SOURCE_PATH = BASE_DIR / "data" / "community.csv"
OUTPUT_PATH = BASE_DIR / "data" / "faq_dataset.csv"
REQUIRED_COLUMNS = {"title", "question", "answer", "answer_type", "source"}
USABLE_ANSWER_TYPES = {"accepted", "reasonable"}
BLOCK_TAGS = {
    "blockquote", "br", "dd", "div", "dl", "dt", "h1", "h2", "h3", "h4",
    "h5", "h6", "li", "ol", "p", "pre", "table", "td", "th", "tr", "ul",
}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignored_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.ignored_tags.append(tag)
        elif not self.ignored_tags and tag in BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self.ignored_tags:
            if tag == self.ignored_tags[-1]:
                self.ignored_tags.pop()
        elif tag in BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.ignored_tags:
            self.parts.append(data)


def clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    parser = _TextExtractor()
    parser.feed(str(value))
    parser.close()
    text = "".join(parser.parts)
    for _ in range(3):
        if not re.search(r"</?[A-Za-z][^>]*>", text):
            break
        parser = _TextExtractor()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    return re.sub(r"\s+", " ", text).strip()


def _question_key(question: str) -> str:
    return " ".join(re.findall(r"\w+", question.casefold()))


def clean_faq_frame(frame: pd.DataFrame) -> pd.DataFrame:
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        raise ValueError(
            "Source dataset is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    seen_questions: set[str] = set()
    cleaned: list[dict[str, str]] = []
    for row in frame[["title", "question", "answer", "answer_type", "source"]].to_dict(
        orient="records"
    ):
        answer_type = clean_text(row["answer_type"]).casefold()
        title = clean_text(row["title"])
        body = clean_text(row["question"])
        answer = clean_text(row["answer"])
        source = clean_text(row["source"])
        if (
            answer_type not in USABLE_ANSWER_TYPES
            or not title
            or not body
            or not answer
            or not source
        ):
            continue

        question = f"{title} {body}"
        if not question or not answer:
            continue
        if not re.search(r"[^\W_]", question, flags=re.UNICODE):
            continue
        if not re.search(r"[^\W_]", answer, flags=re.UNICODE):
            continue

        key = _question_key(question)
        if not key or key in seen_questions:
            continue
        seen_questions.add(key)
        cleaned.append({"Question": question, "Answer": answer})

    return pd.DataFrame(cleaned, columns=["Question", "Answer"])


def preprocess_dataset(
    source_path: Path = SOURCE_PATH,
    output_path: Path = OUTPUT_PATH,
) -> pd.DataFrame:
    frame = pd.read_csv(source_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    cleaned = clean_faq_frame(frame)
    if cleaned.empty:
        raise ValueError("No usable FAQ question-answer pairs were found.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_path, index=False, encoding="utf-8")
    return cleaned


if __name__ == "__main__":
    result = preprocess_dataset()
    print(f"Saved {len(result)} FAQ pairs to {OUTPUT_PATH}")
