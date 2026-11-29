LAB=~/shadow-ai-lab

log() {
  echo "$1,$2,$(date -u +%Y-%m-%dT%H:%M:%S)" >> "$LAB/logs/evasion_log.csv"
  echo "logged: $1 $2"
}

alerts() {
  t=$(grep "^$1,start," "$LAB/logs/evasion_log.csv" | tail -1 | cut -d, -f3)
  e=$(grep "^$1,end," "$LAB/logs/evasion_log.csv" | tail -1 | cut -d, -f3)
  [ -z "$e" ] && e="9999"
  echo "Network events for $1 ($t to $e UTC):"
  tr -d '\000' < "$LAB/logs/suricata/eve.json" | jq -cR --arg t "$t" --arg e "$e" '
    fromjson? | select(.timestamp[0:19] >= $t and .timestamp[0:19] <= $e)
    | select(.event_type == "alert" or .event_type == "tls")
    | [.timestamp[11:19], .event_type, (.alert.signature // "-"), (.tls.sni // .dns.queries[0].rrname // "-")]'
}

hits() {
  grep -a "$1" "$LAB/logs/mitm/canary_hits.csv" || echo "no content-layer hit for $1"
}
