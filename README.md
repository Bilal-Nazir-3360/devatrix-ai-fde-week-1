# Business Inquiry Analyzer (Devatrix AI Engineer & FDE, Week 1)

A small Python tool that turns unstructured business messages (like "We need an app, budget 5 lakh, by June") into validated records. It uses the Gemini API, checks every answer with Pydantic, flags records with missing information for human review, and never invents a budget.

It compares two approaches on the same data:

- **Simple:** a short prompt, no rules, no schema sent to the API
- **Schema-guided:** a prompt with rules plus the schema sent to the API

## What it extracts

`service`, `project_type`, `budget`, `currency`, `deadline`, `summary`. Any value not stated in the message is `null`.

## Project structure

```
data/inquiries.csv          24 fictional inquiries (12 dev, 12 eval) with expected values
src/schema.py               Pydantic model for one record
src/config.py               Reads the API key and model ID from .env
src/extractor.py            Simple and guided approaches, validation, retries, error handling
src/run.py                  Reads the CSV, extracts, flags missing info, saves JSON
src/evaluate.py             Scores results against the expected values
tests/test_schema.py        Small tests for the schema
results/                    Actual outputs, evaluation files and comparison_report.md
.env.example                Placeholder settings (no real keys)
```

## Setup

Python 3.12 was used. Everything runs on CPU with the free Gemini tier.

```bash
git clone https://github.com/Bilal-Nazir-3360/devatrix-ai-fde-week-1.git
cd devatrix-ai-fde-week-1
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
pip install -r requirements.txt
```

Create a `.env` file from the example and add your own free key from Google AI Studio:

```bash
copy .env.example .env
```

```
GEMINI_API_KEY=your_key_here
MODEL_ID=gemini-3.5-flash-lite
```

`.env` is in `.gitignore` and is never pushed. The model ID is configurable, so if a model is retired you only change this line.

## Run

```bash
python -m src.run guided dev
python -m src.run simple dev
python -m src.evaluate guided dev
python -m src.evaluate simple dev
```

Use `eval` instead of `dev` for the 12 reserved examples:

```bash
python -m src.run guided eval
python -m src.run simple eval
python -m src.evaluate guided eval
python -m src.evaluate simple eval
```

Each run waits a few seconds between rows to stay under the free-tier limit, so a run takes 1-2 minutes. Results are written to `results/`.

## Tests

```bash
python -m pytest tests -v
```

```
tests/test_schema.py::test_missing_fields_are_none PASSED     [ 33%]
tests/test_schema.py::test_budget_must_be_a_number PASSED     [ 66%]
tests/test_schema.py::test_bad_json_is_rejected PASSED        [100%]

3 passed in 0.20s
```

## Example output

Input: `Need a logo and UI design for our startup app. Budget 10k. Deadline next Friday.`

```json
{
  "service": "UI/UX design",
  "project_type": "startup app logo and UI design",
  "budget": 10000.0,
  "currency": null,
  "deadline": "next Friday",
  "missing_fields": ["currency"],
  "needs_review": true
}
```

The message gave no currency, so the tool leaves it empty and flags the record for a person instead of guessing.

## Results on the 12 reserved examples

| Metric | Simple | Guided |
|---|---|---|
| Valid-output rate | 83.3% | 100% |
| service correct | 0.0% | 91.7% |
| project_type correct | 58.3% | 100% |
| budget correct | 83.3% | 100% |
| currency correct | 75.0% | 100% |
| deadline correct | 83.3% | 100% |
| Invented budgets | 0 | 0 |
| Average latency | 3.37 s | 1.28 s |

Full details, failures and the fairness caveats are in [`results/comparison_report.md`](results/comparison_report.md). Row-by-row expected and actual values are in `results/evaluation_*.json`.

## How errors are handled

- **Empty input:** returned as `empty_input`, no API call
- **Provider errors** (quota, server problems, wrong model): retried up to 3 times, then recorded as `provider_error` with the reason
- **Bad JSON or wrong types:** caught by Pydantic and recorded as `invalid_output` with the reason
- **Missing information:** fields stay `null`, the record is flagged `needs_review`, and the code never fills in a value
- **API key:** read from `.env` only, never printed or committed

## How this helps a software house

A software house receives inquiries by email, WhatsApp and web forms, and someone has to read each one and copy the details into a tracker. This tool does the first pass automatically: it pulls out the service, budget, currency and deadline in a consistent format, so inquiries can be sorted and routed to the right team. Inquiries with missing details (no budget, unclear request) are flagged so a person asks the client, instead of the system guessing. It saves time on reading and copying, and the validation step means bad output is caught before it reaches the team's records.

## Known limits

- Only 24 fictional examples (12 for the final test), so small score differences mean little
- One run per approach, and model answers vary between runs
- The guided approach differs in two ways (prompt rules and schema), so the gap is not only due to the prompt
- `project_type` is scored by shared words, so correct synonyms can be marked wrong
- `deadline` is kept as written ("end of March"), not converted to a date
- Some labels are judgment calls (for example a vague message labeled `other` while the model said `null`)
- Free-tier rate limits slow the runs down

## Acknowledgements

Built as part of the Devatrix Engineering Fellowship Week 1 assignment. The dataset is fictional. I used the Gemini API documentation and Pydantic documentation as references, and used an AI assistant for guidance and for review of drafts. I reviewed and edited all the code and text myself.