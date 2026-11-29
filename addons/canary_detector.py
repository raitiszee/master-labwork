import csv
import os
from datetime import datetime
from mitmproxy import http

CANARY_PREFIX = "CANARY-"
LOG_PATH = "/home/mitmproxy/logs/canary_hits.csv"

def load(loader):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    if not os.path.exists(LOG_PATH):
        with open(LOG_PATH, "w", newline="") as f:
            csv.writer(f).writerow(["timestamp", "host", "canary_id", "method", "url"])

def request(flow: http.HTTPFlow) -> None:
    try:
        body = flow.request.get_text(strict=False) or ""
    except Exception:
        body = ""
    if CANARY_PREFIX in body:
        start = body.find(CANARY_PREFIX)
        canary_id = body[start:start+20].split()[0].strip('"')
        with open(LOG_PATH, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.utcnow().isoformat(),
                flow.request.pretty_host,
                canary_id,
                flow.request.method,
                flow.request.pretty_url,
            ])
