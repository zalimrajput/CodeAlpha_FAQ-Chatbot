# CodeAlpha FAQ Chatbot

A community FAQ chatbot with a Next.js chat interface and a Python FastAPI backend. It finds the closest question in a prepared FAQ dataset using TF-IDF and cosine similarity, and returns its answer when the match meets the configured threshold. It does not use an LLM, external AI API, or database.

## Features

- Search a local collection of community question-and-answer pairs.
- Show the closest matching FAQ and the answer, or a no-match response when the score is below the threshold.
- Configure the match threshold and allowed frontend origins with environment variables.
- Validate chat requests and expose a health-check endpoint.

## Requirements

- Python 3.10 or later
- Node.js 20.9 or later
- npm (included with Node.js)

## Project structure

```text
backend/
  data/
    community.csv       # Source dataset used by preprocessing
    faq_dataset.csv     # Cleaned dataset loaded by the API
  tests/
  faq.py                # FAQ loading, tokenization, and similarity matching
  main.py               # FastAPI application
  preprocess_dataset.py # Source-data cleaning script
  requirements.txt
  requirements-dev.txt
frontend/
  app/                  # Next.js page and styles
  lib/api.ts            # Backend API client
  package.json
```

Both CSVs under `backend/data/` are committed to Git, so the backend can run without regenerating them. If you modify `community.csv`, rerun `python preprocess_dataset.py` to regenerate `faq_dataset.csv`.

## Setup

### Prepare the FAQ dataset

From the project root, create the backend environment and install its dependencies:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If `faq_dataset.csv` is not already available, put the source dataset at `backend/data/community.csv` and run:

```powershell
python preprocess_dataset.py
```

The preprocessing script keeps rows whose `answer_type` is `accepted` or `reasonable` and whose `source` is non-empty, then strips HTML from each field, drops rows with empty title/question/answer, and removes duplicate questions. It writes `faq_dataset.csv` with `Question` (title + question body) and `Answer` (the original answer) columns.

### Configure the backend (optional)

From the project root, copy the example settings file:

```powershell
Copy-Item backend\.env.example backend\.env
```

Available settings:

| Variable | Default | Description |
| --- | --- | --- |
| `FAQ_SIMILARITY_THRESHOLD` | `0.3` | Minimum cosine similarity required to return an FAQ answer; must be between `0` and `1`. |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated frontend origins allowed by the API. |

### Threshold selection

The default threshold is `0.3`, selected as a more selective starting point after checking the current 642-row FAQ dataset with three stored-question queries, three hand-written paraphrases, and five unrelated or near-topic questions. All three paraphrases matched their intended FAQ (scores: `0.3445`, `0.3393`, and `0.3062`), while all five negative examples fell below `0.3`; one near-topic negative scored `0.2711` and would have been accepted at `0.2`. A trial threshold of `0.85` rejected all three paraphrases, so it was too strict for this sample.

This is a small, manually selected smoke test, not a representative held-out evaluation or a guarantee of relevance. Cosine similarity is a ranking score, not a confidence percentage. Expand the labeled test set with real original questions, paraphrases, and hard negatives before choosing a production threshold; tune the value in `backend/.env` for your data.

### Install frontend dependencies

In a new terminal at the project root:

```powershell
cd frontend
npm ci
```

The frontend uses `http://127.0.0.1:8000` by default for the API. To use a different backend URL, create `frontend\.env.local` with:

```dotenv
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

## Run locally

Start the backend in one terminal:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python main.py
```

Start the frontend in a second terminal:

```powershell
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The API listens at [http://127.0.0.1:8000](http://127.0.0.1:8000); interactive API documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## How it works

```mermaid
flowchart TD
    subgraph Preparation["Dataset preparation (run when needed)"]
        A["community.csv"] --> B["Clean and validate rows"]
        B --> C["Keep accepted/reasonable answers"]
        C --> D["Remove HTML and duplicate questions"]
        D --> E["faq_dataset.csv"]
    end

    subgraph Runtime["Application runtime"]
        E --> F["FastAPI loads FAQ pairs at startup"]
        F --> G["Tokenize FAQ questions and build TF-IDF vectors"]
        H["User asks a question in Next.js"] --> I["POST /chat"]
        I --> J["Tokenize query and build TF-IDF vector"]
        G --> K["Calculate cosine similarity"]
        J --> K
        K --> L{"Best score meets threshold?"}
        L -->|Yes| M["Return matched FAQ answer"]
        L -->|No| N["Return no-match response"]
        M --> O["Display answer and matched question"]
        N --> P["Display no-match feedback"]
    end
```

The API reads `faq_dataset.csv` at startup, vectorizes the FAQ questions, and compares each submitted question to them. `POST /chat` returns the answer and matched question only when the best score meets the configured threshold. Otherwise, it returns a no-match message.

## API

### `GET /health`

Returns the API status and number of loaded FAQs:

```json
{
  "status": "ok",
  "faq_count": 123
}
```

### `POST /chat`

Request:

```json
{
  "question": "Can pets catch the common cold?"
}
```

Response:

```json
{
  "answer": "Answer text from the closest FAQ.",
  "matched": true,
  "matched_question": "The matching FAQ question.",
  "similarity": 0.42
}
```

Questions must contain non-whitespace text and be no longer than 1,000 characters. If no FAQ meets the threshold, `matched` is `false`, `matched_question` is `null`, and the response contains a fallback answer.

## Tests and checks

Run the backend tests from the project root:

```powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest
```

Run frontend lint and production build from the project root:

```powershell
cd frontend
npm run lint
npm run build
```
