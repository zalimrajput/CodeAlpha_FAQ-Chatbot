from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from faq import FAQ_DATASET_PATH, FAQMatcher
from preprocess_dataset import clean_faq_frame


@pytest.fixture(scope="module")
def client():
    with TestClient(main.app) as test_client:
        yield test_client


def test_clean_faq_frame_strips_markup_deduplicates_and_keeps_reasonable_answers() -> None:
    frame = pd.DataFrame(
        [
            {
                "title": "How does <b>photosynthesis</b> work?",
                "question": "Plants turn light into stored energy &lt;em&gt;quickly&lt;/em&gt;.",
                "answer": "<p>Chlorophyll absorbs light.</p>  <p>It powers sugar production.</p>",
                "answer_type": "Accepted",
                "source": "general",
            },
            {
                "title": "HOW DOES PHOTOSYNTHESIS WORK",
                "question": "Plants turn light into stored energy &lt;em&gt;quickly&lt;/em&gt;.",
                "answer": "A duplicate should not replace the first entry.",
                "answer_type": "Reasonable",
                "source": "general",
            },
            {
                "title": "Discard this",
                "question": "This has an unusable answer type.",
                "answer": "Not accepted.",
                "answer_type": "Wrong",
                "source": "general",
            },
            {
                "title": "Blank answer",
                "question": "This answer is missing.",
                "answer": "  ",
                "answer_type": "Reasonable",
                "source": "general",
            },
            {
                "title": "Missing source",
                "question": "This source is missing.",
                "answer": "It should be discarded.",
                "answer_type": "Accepted",
                "source": "",
            },
        ]
    )

    result = clean_faq_frame(frame)

    assert list(result.columns) == ["Question", "Answer"]
    assert len(result) == 1
    assert result.iloc[0]["Question"] == "How does photosynthesis work? Plants turn light into stored energy quickly."
    assert result.iloc[0]["Answer"] == "Chlorophyll absorbs light. It powers sugar production."


def test_chat_returns_matching_faq(client: TestClient) -> None:
    response = client.post(
        "/chat",
        json={"question": "Can pets catch the cold?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["matched"] is True
    assert payload["similarity"] >= 0.3
    assert payload["matched_question"].startswith("Can pets catch the cold?")
    assert payload["answer"].startswith("Yes they can.")


def test_default_threshold_matches_paraphrases_and_rejects_unrelated_questions() -> None:
    frame = pd.read_csv(FAQ_DATASET_PATH, dtype=str, keep_default_na=False)
    matcher = FAQMatcher(frame["Question"].tolist(), frame["Answer"].tolist())

    original = matcher.find_answer("Can pets catch the cold?")
    assert original.matched is True
    assert original.matched_question is not None
    assert original.matched_question.startswith("Can pets catch the cold?")

    paraphrases = [
        ("Can pets catch human colds?", "Can pets catch the cold?"),
        ("How do bats tolerate their coronaviruses?", "How do bats survive their own coronaviruses?"),
        ("Will an air purifier protect me from viruses?", "Air purifier agains bacteria and viruses?"),
    ]
    for query, expected_question in paraphrases:
        result = matcher.find_answer(query)
        assert result.matched is True
        assert result.matched_question is not None
        assert result.matched_question.startswith(expected_question)

    assert matcher.find_answer("Can antibiotics cure a bacterial ear infection?").matched is False
    assert matcher.find_answer("What is the capital of France?").matched is False


def test_chat_rejects_unrelated_questions_and_blank_input(client: TestClient) -> None:
    matcher = FAQMatcher(
        ["How does photosynthesis work?"],
        ["Chlorophyll absorbs light."],
        threshold=0.2,
    )
    assert matcher.find_answer("quantum spacecraft recipe").matched is False

    unrelated = client.post("/chat", json={"question": "quantum spacecraft recipe"})
    assert unrelated.status_code == 200
    assert unrelated.json()["matched"] is False
    assert unrelated.json()["matched_question"] is None

    blank = client.post("/chat", json={"question": "   "})

    assert blank.status_code == 422
