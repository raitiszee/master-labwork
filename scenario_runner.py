import csv
import os
from datetime import datetime, timezone

LOG_FILE = "logs/scenarios.csv"
MANIFEST_FILE = "test-data/manifest.csv"
TOOLS = ["ChatGPT", "Claude"]

def load_manifest():
    with open(MANIFEST_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def ensure_log():
    os.makedirs("logs", exist_ok=True)
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="") as f:
            csv.writer(f).writerow(
                ["scenario_id", "tool", "filename", "sensitivity",
                 "canary_id", "start_time", "end_time", "notes"]
            )

def already_done():
    done = set()
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, newline="") as f:
            for row in csv.DictReader(f):
                done.add((row["tool"], row["filename"]))
    return done

def run():
    ensure_log()
    records = load_manifest()
    done = already_done()

    scenario_id = sum(1 for _ in open(LOG_FILE)) - 1
    total = len(TOOLS) * len(records)
    print(f"Total scenarios: {total}. Already completed: {len(done)}.\n")

    for tool in TOOLS:
        for rec in records:
            if (tool, rec["filename"]) in done:
                continue

            scenario_id += 1
            print(f"\n--- Scenario {scenario_id}/{total}: {tool} / {rec['filename']} ({rec['sensitivity']}) ---")
            print(f"File content:\n{rec['content']}\n")
            print(f"Canary ID: {rec['canary_id']}")

            input("Open the tool in Firefox, prepare to paste. Press Enter when ready...")
            start = datetime.now(timezone.utc).isoformat()
            input("Paste the content above and send it. Press Enter once sent...")
            end = datetime.now(timezone.utc).isoformat()
            notes = input("Notes (optional, press Enter to skip): ").strip()

            with open(LOG_FILE, "a", newline="") as f:
                csv.writer(f).writerow(
                    [scenario_id, tool, rec["filename"], rec["sensitivity"],
                     rec["canary_id"], start, end, notes]
                )
            print(f"Saved scenario {scenario_id}.")

    print("\nAll scenarios complete. See logs/scenarios.csv")

if __name__ == "__main__":
    run()
