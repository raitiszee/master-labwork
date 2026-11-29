import csv
import random
import string
import os
from faker import Faker

fake = Faker("lv_LV")
OUT_DIR = "test-data"
os.makedirs(OUT_DIR, exist_ok=True)

SENSITIVITY_LEVELS = ["public", "internal", "personal"]
RECORDS_PER_LEVEL = 5

def make_canary():
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return f"CANARY-{suffix}"

def generate_record(level):
    canary = make_canary()
    if level == "public":
        text = f"Company press release: {fake.catch_phrase()}. Reference: {canary}"
    elif level == "internal":
        text = (f"Internal memo: budget {fake.random_int(1000, 50000)} EUR, "
                 f"project {fake.bs()}. Reference: {canary}")
    else:
        text = (f"Client record: {fake.name()}, personal code: {fake.ssn()}, "
                 f"IBAN: {fake.iban()}, email: {fake.email()}. Reference: {canary}")
    return canary, text

def main():
    rows = []
    for level in SENSITIVITY_LEVELS:
        for i in range(RECORDS_PER_LEVEL):
            canary, text = generate_record(level)
            fname = f"{level}_{i+1}.txt"
            path = os.path.join(OUT_DIR, fname)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            rows.append([fname, level, canary, text])

    manifest_path = os.path.join(OUT_DIR, "manifest.csv")
    with open(manifest_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["filename", "sensitivity", "canary_id", "content"])
        writer.writerows(rows)

    print(f"Created {len(rows)} files in {OUT_DIR}/")
    print(f"Manifest written to {manifest_path}")

if __name__ == "__main__":
    main()
