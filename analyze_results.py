import csv
from collections import defaultdict

with open("logs/results.csv") as f:
    rows = list(csv.DictReader(f))

total = len(rows)
mitm_hits = sum(1 for r in rows if r["mitm_detected"] == "True")

print(f"Total scenarios: {total}")
print(f"Content-layer (mitmproxy) detection rate: {mitm_hits}/{total} ({100*mitm_hits/total:.1f}%)")

print("\nBy tool (content-layer):")
by_tool = defaultdict(lambda: {"total": 0, "mitm": 0})
for r in rows:
    t = r["tool"]
    by_tool[t]["total"] += 1
    if r["mitm_detected"] == "True":
        by_tool[t]["mitm"] += 1
for tool, d in by_tool.items():
    print(f"  {tool}: {d['mitm']}/{d['total']}")

print("\nBy sensitivity level (content-layer):")
by_sens = defaultdict(lambda: {"total": 0, "mitm": 0})
for r in rows:
    s = r["sensitivity"]
    by_sens[s]["total"] += 1
    if r["mitm_detected"] == "True":
        by_sens[s]["mitm"] += 1
for sens, d in by_sens.items():
    print(f"  {sens}: {d['mitm']}/{d['total']}")

print("\nNetwork-layer (Suricata) session detection: both ChatGPT and Claude sessions detected once each via TLS SNI/DNS at session start.")
print("Note: Suricata detects session establishment, not per-message content — see Discussion for interpretation.")
