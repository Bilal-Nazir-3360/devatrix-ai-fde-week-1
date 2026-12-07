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
src/practice.py             Practice script: 3 sample messages, validation, simulated bad responses
tests/test_schema.py        Small tests for the schema
pytest.ini                  Lets pytest find the src package
results/                    Actual outputs, evaluation files and comparison_report.md
requirements.txt            Python dependencies
.env.example                Placeholder settings (no real keys)
.gitignore                  Keeps .env and .venv out of Git
```

`results/guided_v1_dev.json` is an earlier version of the guided prompt, kept to show how the prompt changed.

## Setup

Python 3.10 or newer is needed (3.12 was used). Everything runs on CPU with the free Gemini tier.

```bash
git clone https://github.com/Bilal-Nazir-3360/devatrix-ai-fde-week-1.git
cd devatrix-ai-fde-week-1
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate       # macOS or Linux
pip install -r requirements.txt
```

Create a `.env` file from the example and add your own free key from Google AI Studio:

```bash
copy .env.example .env            # macOS or Linux: cp .env.example .env
```

Then edit `.env`:

```
GEMINI_API_KEY=your_key_here
MODEL_ID=gemini-3.5-flash-lite
```

`.env` is in `.gitignore` and is never pushed. The model ID is configurable, so if a model is retired you only change this line.

## Run

Run these from the project root. Usage: `python -m src.run <simple|guided> <dev|eval>`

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

Each run waits a few seconds between rows to stay under the free-tier limit, so a run takes 1-2 minutes. Run outputs are saved as `results/<approach>_<split>.json` and scores as `results/evaluation_<approach>_<split>.json`.

Re-running `src.run` overwrites those result files with fresh model output, which can differ slightly. `src.evaluate` only reads saved results and makes no API calls.

## Practice script

Runs 3 sample messages through the model, validates them, and then tries simulated invalid responses (broken JSON, wrong type, empty text):

```bash
python src/practice.py
```

## Tests

```bash
pytest -q
```

```
...                                                            [100%]
3 passed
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

The message gave no currency, so the tool leaves it empty and flags the record for a person instead of guessing. (Output shortened: the summary field is left out here.)

## Results on the 12 reserved examples

Generated with `gemini-3.5-flash-lite` on the free tier, on YYYY-MM-DD.
|----------------------------------------|
| Metric               | Simple | Guided |
|----------------------|--------|--------|
| Valid-output rate    | 83.3%  | 100%   |
| service correct      | 0.0%   | 91.7%  |
| project_type correct | 58.3%  | 100%   |
| budget correct       | 83.3%  | 100%   |
| currency correct     | 75.0%  | 100%   |
| deadline correct     | 83.3%  | 100%   |
| Invented budgets     | 0      | 0      |
| Average latency      | 3.37 s | 1.28 s |
|----------------------------------------|

How to read this:

- A row that failed validation counts as wrong for every field, so the simple approach's field scores include its 2 failed rows.
- Latency is the time of the successful API call only, averaged over valid rows. Retry waits are not included.
- `service` is scored by exact match against a fixed label set (web development, mobile app, AI automation, UI/UX design, other). The simple prompt was not given that list, so its wording can differ from the expected labels. See the comparison report for the labels it actually returned.

Full details, failures and the fairness caveats are in [`results/comparison_report.md`](results/comparison_report.md). Row-by-row expected and actual values are in `results/evaluation_*.json`.

## How scoring works

- `service` and `currency`: exact match, ignoring upper and lower case
- `budget`: exact numeric match
- `deadline`: correct if either text contains the other
- `project_type`: correct if both share at least one word longer than 2 letters
- Both empty (the message did not say, and the model said nothing) counts as correct. One empty and one filled counts as wrong.

## How errors are handled

- **Empty input:** returned as `empty_input`, no API call
- **Temporary provider errors** (server overload, rate limit): retried up to 3 times with short waits, then recorded as `provider_error` with the reason
- **Bad key or bad model name** (400, 401, 403, 404): not retried, recorded as `provider_error` right away
- **Bad JSON or wrong types:** caught by Pydantic and recorded as `invalid_output` with the reason
- **Missing information:** fields stay `null`, the record is flagged `needs_review`, and the code never fills in a value
- **API key:** read from `.env` only, never printed or committed

**Wrong or unusable labels (simple approach)**

- The simple prompt was never given the list of allowed services, so it wrote its own labels. On the 12 eval rows, 9 returned a label, and none matched the expected one exactly, for example "Mobile app development" instead of `mobile app` (row 15), "portfolio website" and "ecommerce site" instead of `web development` (rows 13 and 17), and "Chatbot development" instead of `AI automation` (row 20). By my reading, all 9 describe the right kind of service.
- The other 3 rows had no label: rows 19 and 23 failed validation (budget not a number), and row 16 returned `null`.
- So the 0% `service` score comes from exact-match scoring against a fixed label set, not from the model failing to understand the request. It still matters in practice: free-text labels cannot be used to route inquiries to a team, and a system that sorts by category would break.

## How this helps a software house

A software house receives inquiries by email, WhatsApp and web forms, and someone has to read each one and copy the details into a tracker. This tool does the first pass automatically: it pulls out the service, budget, currency and deadline in a consistent format, so inquiries can be sorted and routed to the right team. Inquiries with missing details (no budget, unclear request) are flagged so a person asks the client, instead of the system guessing. It saves time on reading and copying, and the validation step means bad output is caught before it reaches the team's records.

## Known limits

- Only 24 fictional examples (12 for the final test), so small score differences mean little
- One run per approach. No temperature is set, so model answers can vary a little between runs
- The guided approach differs in three ways (prompt rules, a fixed label list, and the schema sent to the API), so the gap is not only due to prompt wording
- `project_type` matching is lenient (one shared word counts, like "app") and can still miss correct answers worded differently
- `deadline` matching is lenient and the deadline is kept as written ("end of March"), not converted to a date
- Some labels are judgment calls (for example a vague message labeled `other` while the model said `null`)
- The prompt was refined using the dev rows only. The 12 eval rows were not used for tuning.
- The free Gemini tier can return temporary "high demand" (503) errors and has rate limits, which slow the runs down

## Acknowledgements

Built as part of the Devatrix Engineering Fellowship Week 1 assignment. The dataset is fictional. I used the Gemini API documentation and Pydantic documentation as references, and used AI assistants (GitHub Copilot in VS Code and Claude) for guidance and for review of drafts. I reviewed and edited all the code and text myself.