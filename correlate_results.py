import csv
import json
from datetime import datetime

def parse_iso(t):
    t = t.replace("Z", "").split("+")[0]
    return datetime.fromisoformat(t)

def load_scenarios():
    with open("logs/scenarios.csv") as f:
        return list(csv.DictReader(f))

def load_suricata_events():
    events = []
    try:
        with open("logs/suricata/eve.json") as f:
            for line in f:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        pass
    return events

def load_mitm_hits():
    try:
        with open("logs/mitm/canary_hits.csv") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []

def main():
    scenarios = load_scenarios()
    suricata_events = load_suricata_events()
    mitm_hits = load_mitm_hits()

    # Session-level: was each tool's domain ever flagged by Suricata during the whole run?
    session_start = parse_iso(scenarios[0]["start_time"]) if scenarios else None
    session_end = parse_iso(scenarios[-1]["end_time"]) if scenarios else None

    tool_domains = {"ChatGPT": ["chatgpt", "openai"], "Claude": ["claude", "anthropic"]}
    suricata_session_hits = {tool: False for tool in tool_domains}
    for e in suricata_events:
        if e.get("event_type") != "alert":
            continue
        sig = e.get("alert", {}).get("signature", "")
        if "GenAI-Detect" not in sig:
            continue
        for tool, keywords in tool_domains.items():
            if any(k in sig.lower() for k in keywords):
                suricata_session_hits[tool] = True

    results = []
    for s in scenarios:
        # Content-layer: match by canary ID directly, no time window needed (IDs are unique)
        mitm_hit = any(h["canary_id"].startswith(s["canary_id"]) for h in mitm_hits)

        results.append({
            **s,
            "mitm_detected": mitm_hit,
            "suricata_session_detected": suricata_session_hits.get(s["tool"], False),
        })

    if results:
        with open("logs/results.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)
        print(f"Processed {len(results)} scenarios. logs/results.csv")
        print(f"\nSuricata session-level detection (per tool, whole run):")
        for tool, hit in suricata_session_hits.items():
            print(f"  {tool}: {'DETECTED' if hit else 'not detected'}")
    else:
        print("No scenario data found (logs/scenarios.csv empty).")

if __name__ == "__main__":
    main()
