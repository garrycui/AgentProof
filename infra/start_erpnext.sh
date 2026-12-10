#!/usr/bin/env bash
# Starts ERPNext v16 locally (about 7.7 GB image, first start roughly 10 minutes).
# Requires Docker. UNTESTED as a single script; the steps match what was run by hand.
set -euo pipefail
cd "$(dirname "$0")"
[ -d frappe_docker ] || git clone --depth 1 https://github.com/frappe/frappe_docker
cd frappe_docker
docker compose -f pwd.yml up -d
echo "Waiting for http://localhost:8080 (this can take 10+ minutes on first start)..."
until curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/api/method/ping | grep -q 200; do sleep 15; done
echo "ERPNext is up at http://localhost:8080 (Administrator / admin). Next: python3 ../setup_erpnext.py"
