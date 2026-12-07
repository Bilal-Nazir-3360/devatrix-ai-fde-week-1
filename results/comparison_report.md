# Comparison Report: Simple Prompt vs Schema-Guided Prompt

## 1. Setup

- **Task:** extract service, project type, budget, currency, deadline and summary from business messages.
- **Model:** set in `.env` as `MODEL_ID` (`gemini-3.5-flash-lite`).
- **Data:** 24 fictional inquiries in `data/inquiries.csv`. Rows 1-12 are `dev` (used to try and fix prompts). Rows 13-24 are `eval` (run once at the end, never used for tuning).
- **Simple approach:** a short prompt that asks for the fields as JSON. No rules, no category list, no schema sent to the API.
- **Guided approach:** a prompt with rules (allowed services, budget as a plain number, `null` when a value is missing, never invent a budget) **and** the Pydantic schema sent to the API as the response schema.
- **Validation:** every answer is checked with Pydantic. Failures are counted, not hidden.
- **Scoring:** compared with expected values I wrote by hand.
  - `service`, `currency`: exact match (case ignored)
  - `budget`: same number
  - `deadline`: one text contains the other
  - `project_type`: at least one shared word
  - An empty expected value means "not stated", so the model must answer `null`
  - If an output fails validation, all its fields count as wrong

**Fairness note.** The guided approach differs from the simple one in two ways: the rules in the prompt and the schema enforced by the API. So the gap below cannot be credited to prompt wording alone. The simple prompt also never listed the allowed service categories, which is the main reason its `service` score is 0%.

## 2. Main result: 12 reserved eval examples

| Metric | Simple | Guided |
|---|---|---|
| Valid-output rate | 83.3% (10/12) | 100% (12/12) |
| service correct | 0.0% | 91.7% |
| project_type correct | 58.3% | 100% |
| budget correct | 83.3% | 100% |
| currency correct | 75.0% | 100% |
| deadline correct | 83.3% | 100% |
| Invented budgets | 0 | 0 |
| Provider errors | 0 | 0 |
| Average latency (valid calls) | 3.37 s | 1.28 s |

## 3. Dev results (used while improving the prompts)

| Metric | Simple | Guided v1 | Guided v2 (final) |
|---|---|---|---|
| Valid-output rate | 83.3% (10/12) | 100% | 100% |
| service | 0.0% | 100% | 91.7% |
| project_type | 50.0% | 75.0% | 83.3% |
| budget | 83.3% | 100% | 100% |
| currency | 83.3% | 100% | 100% |
| deadline | 58.3% | 91.7% | 100% |
| Invented budgets | 0 | 0 | 0 |
| Average latency | 0.93 s | 1.13 s | 1.04 s |

## 4. Failures

**Invalid outputs (simple approach)**

- Dev row 6: `service` came back as a list (`["logo design", "UI design"]`) instead of one text value (`string_type`).
- Dev row 9: the budget was not a number (`float_parsing`).
- Eval rows 19 and 23: the budget was not a number (`float_parsing`).
- The guided approach had no invalid outputs on dev or eval.

**Invented information (simple approach)**

- Dev rows 7 and 12: the message had no year, but the model wrote `2024-09-01` and `2023-11-30`.
- Eval row 17: the message said "2 lakh" with no currency, and the model answered `INR`.
- No approach invented a budget.

**Wrong or unusable labels (simple approach)**

- The model made up its own service labels, for example "Online store development", "chatbot" and "portfolio website", instead of one fixed category. This is why `service` scored 0%, and it would break any system that routes inquiries by category.

**Guided approach misses**

- Eval row 16 (vague message): `service` was `null`, expected `other`. Both answers are defensible because the message does not mention any service.
- Dev row 10 ("redesign of our website look and feel"): the model said `web development`, expected `UI/UX design`. The label is ambiguous.
- Dev rows 4 and 11 (vague messages): after the v2 prompt, the model guessed a `project_type` ("company software", "shop technology stuff") where I expected it to be empty.

**Provider errors (process note)**

- My first dev runs hit free-tier rate limits: 5 of 12 simple rows and 1 of 12 guided rows failed with `provider_error`. These are not model mistakes. I added up to 3 retries with waiting and a 5 second pause between rows. The final runs on dev and eval had no provider errors.

## 5. Prompt changes (guided v1 to v2)

- Added a rule that `project_type` should be a short 2-5 word description.
- Added a rule that "no rush" or "no deadline" means `null`.
- The example in the prompt is not from my data.
- Effect on dev: `project_type` 75.0% to 83.3% and `deadline` 91.7% to 100%, but `service` dropped from 100% to 91.7% (row 10). The v2 prompt was then run once on eval without further changes.

## 6. Missing information and human review

`run.py` marks a record `needs_review = true` when any field is `null`, and lists the missing fields. A missing budget is never filled in by the code. Failed extractions are marked for review with all fields missing.

## 7. Limits of this comparison

- Only 12 eval examples, so one row is worth 8.3 percentage points. Small gaps mean little.
- One run per approach. Model answers vary between runs, and latency depends on my internet and the free tier.
- `project_type` is scored by shared words, so correct synonyms can be marked wrong (for example "e-commerce website" vs "online store").
- The dataset is fictional, and I wrote the expected values myself, so some labels are judgment calls (rows 10 and 16).
- Latency is the average over successful calls only.

## 8. Conclusion

The schema-guided approach produced valid, consistently labeled output on all 24 rows, while the simple approach produced unusable values on some rows (text budgets, a list for service, invented years and a guessed currency). For a software house that wants to route inquiries automatically, the guided approach is clearly safer. Rows with missing information should still go to a person, which the review flag does.