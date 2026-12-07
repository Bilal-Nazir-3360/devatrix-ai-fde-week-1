import csv
import json
import sys
import time

from src.extractor import extract

FIELDS = ["service", "project_type", "budget", "currency", "deadline"]


def run(approach, split):
    # 1. Read the CSV and keep only the rows for this split (dev or eval)
    with open("data/inquiries.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == split]

    results = []
    for row in rows:
        print("Row", row["id"], "...")
        result = extract(row["text"], approach)

        item = {
            "id": row["id"],
            "text": row["text"],
            "error": result["error"],
            "seconds": result["seconds"],
            "raw": result["raw"],
        }

        if result["record"] is None:
            # The extraction failed, so a human must look at it
            item["record"] = None
            item["missing_fields"] = FIELDS
            item["needs_review"] = True
        else:
            data = result["record"].model_dump()
            # Fields that are None were not found in the message
            missing = [name for name in FIELDS if data[name] is None]
            item["record"] = data
            item["missing_fields"] = missing
            item["needs_review"] = len(missing) > 0

        results.append(item)
        time.sleep(5)  # pause so we stay under the free tier limit

    # 2. Save everything to the results folder
    filename = "results/" + approach + "_" + split + ".json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print("Saved", len(results), "records to", filename)


if __name__ == "__main__":
    ok = (
        len(sys.argv) == 3
        and sys.argv[1] in ("simple", "guided")
        and sys.argv[2] in ("dev", "eval")
    )
    if not ok:
        raise SystemExit("Usage: python -m src.run <simple|guided> <dev|eval>")
    run(sys.argv[1], sys.argv[2])