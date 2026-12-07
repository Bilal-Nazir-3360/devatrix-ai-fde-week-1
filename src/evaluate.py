import csv
import json
import sys

FIELDS = ["service", "project_type", "budget", "currency", "deadline"]


def empty_to_none(text):
    text = text.strip()
    if text == "":
        return None
    return text


def load_expected(split):
    expected = {}
    with open("data/inquiries.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["split"] != split:
                continue
            budget = empty_to_none(row["expected_budget"])
            expected[row["id"]] = {
                "service": empty_to_none(row["expected_service"]),
                "project_type": empty_to_none(row["expected_project_type"]),
                "budget": float(budget) if budget else None,
                "currency": empty_to_none(row["expected_currency"]),
                "deadline": empty_to_none(row["expected_deadline"]),
            }
    return expected


def is_correct(field, expected, actual):
    # Both empty means the model correctly said "not stated"
    if expected is None and actual is None:
        return True
    # One empty and one not means wrong
    if expected is None or actual is None:
        return False

    if field == "budget":
        return float(expected) == float(actual)

    e = str(expected).lower().strip()
    a = str(actual).lower().strip()

    if field in ["service", "currency"]:
        return e == a                      # must match exactly
    if field == "deadline":
        return e in a or a in e            # small wording differences are ok
    if field == "project_type":
        e_words = set(w for w in e.split() if len(w) > 2)
        a_words = set(w for w in a.split() if len(w) > 2)
        return len(e_words & a_words) > 0  # at least one shared word
    return False


def evaluate(approach, split):
    expected = load_expected(split)
    with open("results/" + approach + "_" + split + ".json", encoding="utf-8") as f:
        results = json.load(f)

    correct = {name: 0 for name in FIELDS}
    valid_count = 0
    provider_errors = 0
    invented_budgets = 0
    seconds_list = []
    failures = []
    details = []

    for item in results:
        exp = expected[item["id"]]
        record = item["record"]

        if item["error"] is None:
            valid_count += 1
            seconds_list.append(item["seconds"])
        elif item["error"].startswith("provider_error"):
            provider_errors += 1
            failures.append("Row " + item["id"] + ": " + item["error"])
        else:
            failures.append("Row " + item["id"] + ": " + item["error"])

        row_detail = {"id": item["id"], "error": item["error"], "fields": {}}
        for name in FIELDS:
            actual = record[name] if record else None
            ok = record is not None and is_correct(name, exp[name], actual)
            if ok:
                correct[name] += 1
            row_detail["fields"][name] = {
                "expected": exp[name], "actual": actual, "correct": ok,
            }

        # The most important rule: never invent a budget
        if record and exp["budget"] is None and record["budget"] is not None:
            invented_budgets += 1
        details.append(row_detail)

    total = len(results)
    summary = {
        "approach": approach,
        "split": split,
        "total_rows": total,
        "valid_outputs": valid_count,
        "valid_output_rate": round(valid_count / total * 100, 1),
        "provider_errors": provider_errors,
        "field_correctness": {
            name: round(correct[name] / total * 100, 1) for name in FIELDS
        },
        "invented_budgets": invented_budgets,
        "average_seconds": round(sum(seconds_list) / len(seconds_list), 2) if seconds_list else 0,
        "failures": failures,
    }

    # Print a readable summary
    print("\n" + approach.upper() + " on " + split)
    print("Valid outputs:", valid_count, "of", total, "(" + str(summary["valid_output_rate"]) + "%)")
    print("Provider errors:", provider_errors)
    for name in FIELDS:
        print("  " + name + ":", summary["field_correctness"][name], "%")
    print("Invented budgets:", invented_budgets)
    print("Average seconds:", summary["average_seconds"])
    for line in failures:
        print("  FAIL ->", line)

    # Save the summary and the row-by-row details
    filename = "results/evaluation_" + approach + "_" + split + ".json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "details": details}, f, indent=2, ensure_ascii=False)
    print("Saved", filename)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python -m src.evaluate <approach> <split>, for example: guided eval")
    evaluate(sys.argv[1], sys.argv[2])