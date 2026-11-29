# Shadow AI detection lab

Laboratory environment, scripts and results for the master thesis
*"Shadow AI: Assessing Data Security Risks from Unmanaged Generative AI Adoption in Latvia's Private Sector"*
(Raitis Zgirskis-Eksteters, Riga Technical University, MERIT programme, 2027).

The lab tests whether an organisation can detect employees using public generative AI tools
(ChatGPT, Claude) and sending sensitive data to them, using two low-cost detection layers:

| Layer | Tool | What it sees | Needs decryption |
|---|---|---|---|
| Network | Suricata, Zeek | DNS queries and the TLS server name (SNI): *which* service is used | No |
| Content | mitmproxy + `canary_detector.py` | Outgoing request bodies: *what* is sent (synthetic canary markers) | Yes (trusted proxy certificate) |

All test data is synthetic. No real personal or company data was used.

---

## 1. Repository contents

```
docker-compose.yml        the three services (Suricata, Zeek, mitmproxy), images pinned by digest
rules/genai.rules         11 Suricata rules: TLS SNI (SID 1000001-1000006) and DNS (SID 1000011-1000015)
addons/canary_detector.py mitmproxy addon: logs every request whose body contains "CANARY-"
certs/                    empty; mitmproxy creates its CA certificate here on first start
generate_test_data.py     creates synthetic records (Faker, lv_LV) with unique canary IDs
test-data/                the 15 records used in the thesis + manifest.csv (+ test1.txt, an early smoke test)
scenario_runner.py        guides the tester through the 30 scenarios and logs start/end times
correlate_results.py      matches scenarios to content-layer hits (by canary ID) and network alerts
analyze_results.py        prints detection rates by tool and sensitivity level
evasion_helpers.sh        shell helpers for the evasion tests: log, alerts, hits
logs/                     the lab's log folder as it was when the repository was created (29 Nov 2026)
results-archive/          snapshots of the results reported in the thesis (see section 6)
lab_versions.txt          OS, kernel, Docker and image digests of the machine that ran the lab
SHA256SUMS.txt            checksums of all files in results-archive/, logs/ and test-data/
```

## 2. Environment used in the thesis

- VirtualBox VM: Ubuntu 26.04.1 LTS, 4 vCPU, 8 GB RAM, one network adapter in NAT mode (`enp0s3`, 10.0.2.15)
- Docker 29.1.3, Docker Compose 2.40.3
- Images (pinned by digest in `docker-compose.yml`): `jasonish/suricata` (Suricata 8.0.6),
  `zeek/zeek` (Zeek 9.0.0), `mitmproxy/mitmproxy` (mitmproxy 12.2.3)
- Firefox in the VM as the test browser
- Test dates: baseline scenarios 29-30 September 2026, evasion tests 21 November 2026

Exact versions and digests: `lab_versions.txt`.

## 3. Requirements

- Linux host or VM with Docker Engine and the Docker Compose plugin
- Python 3 with Faker (only needed to generate new test data): `pip install faker`
- `jq` (used by `evasion_helpers.sh`): `sudo apt install jq`
- Firefox (or another browser that can use a manual proxy)
- Your own accounts for the GenAI services you test

## 4. Set up

**4.1 Clone the repository**

```bash
git clone https://github.com/raitiszee/master-labwork.git
cd master-labwork
```

**4.2 Set your network interface**

Suricata and Zeek listen on `enp0s3`, the VirtualBox NAT adapter. Find your interface name:

```bash
ip -br link
```

If it is not `enp0s3`, replace `enp0s3` in both `command:` lines of `docker-compose.yml`.

**4.3 Start a clean log folder (for a new run)**

`logs/` contains the original results. Keep them aside before a new run, so new results are not mixed in:

```bash
mv logs logs-original
mkdir -p logs/suricata logs/zeek logs/mitm
```

**4.4 Start the lab**

```bash
docker compose up -d
docker compose ps
```

All three services should show `running`. Suricata confirms that the rules loaded only in its own log:

```bash
grep -i "rules successfully loaded" logs/suricata/suricata.log
```

**4.5 Configure Firefox**

1. Settings → Network Settings → Manual proxy configuration: HTTP proxy `127.0.0.1`, port `8080`,
   tick *Also use this proxy for HTTPS*.
2. Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import →
   select `certs/mitmproxy-ca-cert.pem` → tick *Trust this CA to identify websites*.

The certificate is created on the first start of mitmproxy. Use this browser profile only for the lab
and remove the certificate afterwards: whoever holds `certs/mitmproxy-ca.pem` can read that browser's
HTTPS traffic.

**4.6 Quick check**

```bash
curl -x http://127.0.0.1:8080 -k -s -o /dev/null -w "%{http_code}\n" https://claude.ai
```

A status code (for example `200` or `403`) means the proxy works. `ping` is not a useful test in
VirtualBox NAT mode, because NAT does not pass ICMP reliably.

## 5. Run the tests

All Python scripts use relative paths: run them from the repository root.

**5.1 Test data**

The thesis used the records in `test-data/`. Use them as they are to reproduce the thesis setup.

`generate_test_data.py` creates **new** records with new random canary IDs and **overwrites**
`test-data/`. Run it only if you want a fresh data set:

```bash
python3 generate_test_data.py
```

Three sensitivity levels, five records each: `public` (press-release text), `internal`
(budget memo) and `personal` (fictional client: name, personal code, IBAN, email).
Every record ends with a unique `CANARY-XXXXXXXX` marker.

**5.2 Baseline scenarios (2 tools × 15 records = 30)**

```bash
python3 scenario_runner.py
```

For each scenario the script shows the record and its canary ID. Open the tool in Firefox, press
Enter, paste the record into the chat and send it, then press Enter again. Start and end times are
written to `logs/scenarios.csv`. The script skips scenarios already logged, so it can be stopped and
resumed.

**5.3 Correlate and summarise**

```bash
python3 correlate_results.py
python3 analyze_results.py
```

`correlate_results.py` writes `logs/results.csv`:

- *Content layer:* a scenario counts as detected when its canary ID appears in
  `logs/mitm/canary_hits.csv`. The IDs are unique, so no time window is needed.
- *Network layer:* encrypted traffic carries no canary, so Suricata alerts are assessed per tool and
  session. The script marks a tool as detected if any `GenAI-Detect` alert for that tool occurred
  during the run. Per-scenario timing of network alerts was checked separately with the helpers below.

**5.4 Evasion tests**

Load the helpers in every new terminal, from the repository root:

```bash
LAB=$PWD
source evasion_helpers.sh
LAB=$PWD
```

(The helper file sets `LAB=~/shadow-ai-lab`, the folder name on the original VM; the second
`LAB=$PWD` points it to the repository instead.)

| Command | What it does |
|---|---|
| `log EV01 start` / `log EV01 end` | writes the test name and UTC time to `logs/evasion_log.csv` |
| `alerts EV01` | lists Suricata alert and TLS events between that test's start and end |
| `hits CANARY-XXXXXXXX` | shows content-layer hits for one canary ID |

Tests run in the thesis (21 November 2026): EV00 ordinary websites only (false-positive check),
EV01 private window, EV02 second browser without the proxy, EV03 DNS over HTTPS in Firefox,
EV04 direct request with `curl` (with and without the proxy), EV05 typo-squatted domain.

**5.5 Stop the lab**

```bash
docker compose down
```

## 6. Results in this repository

| Folder / file | Contents | Thesis |
|---|---|---|
| `results-archive/pre-evasion/` | `scenarios.csv`, `canary_hits.csv`, `eve.json` of the baseline run | Chapter 4, baseline results |
| `results-archive/results_20260930.csv`, `scenarios_20260930.csv`, `summary_20260930.txt` | correlated results and summary of 30 September 2026 | Chapter 4 |
| `results-archive/evasion-20261121/` | `evasion_log.csv`, `canary_hits.csv`, `eve.json` of the evasion tests | Chapter 4, evasion tests |
| `logs/` | live log folder at the time of export, Suricata `eve.json` compressed (`eve.json.gz`) | supporting data |

To re-run `correlate_results.py` on the archived live logs, decompress first:
`gunzip -k logs/suricata/eve.json.gz`.

Check that the files are unchanged:

```bash
sha256sum -c SHA256SUMS.txt
```

(The check for `logs/suricata/eve.json.gz` refers to the compressed file as committed.)

## 7. What was removed before publishing

- the mitmproxy CA certificate and private key (`certs/`); mitmproxy creates new ones on start
- Suricata `stats.log` (performance counters only, 67 MB) and editor/Python cache files

No captured flows or browser session data were stored in the lab folder. The test accounts were
logged out before export.

## 8. Limitations

- **Services change.** ChatGPT and Claude change their domains, endpoints and request formats over
  time. A rerun reproduces the method; the exact alert counts and URLs may differ.
- **List-based detection.** The rules cover the listed domains only (OpenAI/ChatGPT, Anthropic/Claude,
  Gemini, Copilot). Look-alike or unlisted services are not detected.
- **Content layer needs a trusted certificate** on every monitored device. Traffic that bypasses the
  proxy (another browser, a direct connection) is invisible to it.
- **Encrypted DNS removes the DNS layer**; the SNI layer remains until Encrypted Client Hello (ECH) is
  used by the service and the browser.
- One VM, synthetic data, one tester: the lab shows what is technically possible, not how monitoring
  performs in a real organisation.

## 9. Citation

Zgirskis-Eksteters, R. *master-labwork: Shadow AI detection lab* (tag `thesis-v1`).
GitHub repository, 2026. https://github.com/raitiszee/master-labwork

---

*This README was drafted with AI assistance (Claude, Anthropic) from the repository files and reviewed
by the author.*
