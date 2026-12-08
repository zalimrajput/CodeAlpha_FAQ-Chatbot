from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv(Path(__file__).resolve().parent / ".env")

from faq import FAQMatcher


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.matcher = FAQMatcher.from_csv()
    yield


app = FastAPI(
    title="General FAQ Chatbot API",
    description="Finds answers using TF-IDF and cosine similarity over the FAQ dataset.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        question = value.strip()
        if not question:
            raise ValueError("Question must not be blank.")
        return question


class ChatResponse(BaseModel):
    answer: str
    matched: bool
    matched_question: str | None
    similarity: float


class HealthResponse(BaseModel):
    status: str
    faq_count: int


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    matcher: FAQMatcher | None = getattr(app.state, "matcher", None)
    if matcher is None:
        raise HTTPException(status_code=503, detail="FAQ matcher is not ready.")
    return HealthResponse(status="ok", faq_count=len(matcher.questions))


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    matcher: FAQMatcher | None = getattr(app.state, "matcher", None)
    if matcher is None:
        raise HTTPException(status_code=503, detail="FAQ matcher is not ready.")

    match = matcher.find_answer(request.question)
    return ChatResponse(
        answer=(
            match.answer
            if match.matched and match.answer is not None
            else "I couldn't find a sufficiently similar FAQ. Try rephrasing your question."
        ),
        matched=match.matched,
        matched_question=match.matched_question,
        similarity=match.similarity,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
