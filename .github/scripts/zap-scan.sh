#!/usr/bin/env bash
# Attack a running API with OWASP ZAP, signed in as a throwaway user.
# Usage: zap-scan.sh [api-url] [report-folder]. Never point this at production.
set -euo pipefail

target="${1:-http://localhost:8000}"
reports="${2:-zap-reports}"
image="zaproxy/zap-stable:2.17.1@sha256:fe2488fefce791fb4cb8588a19b0a3b055f50c66fb6fb729e0f91e3a2c9d88d8"

mkdir -p "$reports"
chmod 777 "$reports" # ZAP runs as its own user.
rm -f "$reports"/zap-report.*
jar="$(mktemp)"
trap 'rm -f "$jar"' EXIT

curl --fail-with-body --silent --show-error --output /dev/null --cookie-jar "$jar" \
  --json "{\"name\":\"ZAP\",\"email\":\"zap-$(date +%s)@example.com\",\"password\":\"$(openssl rand -hex 16)\"}" \
  "$target/api/v1/auth/register"
cookie="$(awk '$6 == "aljo_session" { print $6 "=" $7 }' "$jar")"

# ZAP calls every endpoint in the schema, and these would end its own session.
curl --fail --silent --show-error "$target/openapi.json" |
  jq --arg url "$target" '.servers = [{url: $url}]
    | del(.paths["/api/v1/auth/logout"], .paths["/api/v1/auth/register"])' \
    >"$reports/openapi.json"

# -I: exit normally on warnings, because the check below decides what fails.
docker run --rm --network host --volume "$(realpath "$reports"):/zap/wrk" \
  --env ZAP_AUTH_HEADER=Cookie --env ZAP_AUTH_HEADER_VALUE="$cookie" \
  "$image" zap-api-scan.py -I -t openapi.json -f openapi -O "$target" \
  -r zap-report.html -J zap-report.json

# A scan that lost its session would have tested little more than the sign-in check.
curl --fail --silent --show-error --output /dev/null --cookie "$cookie" "$target/api/v1/auth/me"

serious="$(jq -r '[.site[].alerts[] | select(.riskcode | tonumber >= 2)]
  | .[] | "\(.riskdesc): \(.name) (\(.count))"' "$reports/zap-report.json")"
if [[ -n "$serious" ]]; then
  echo "ZAP found medium or high risk alerts:"
  echo "$serious"
  exit 1
fi
echo "ZAP found no medium or high risk alerts."
