#!/usr/bin/env bash
# Starts ERPNext v16 locally and waits until the site is ready.
# Requires Docker and git. The first start downloads several GB of images.
set -euo pipefail
cd "$(dirname "$0")"

# Pinned so every run gets the same compose file and ERPNext image.
FRAPPE_DOCKER_REF=5f553cca6b45e22c375e52dd7826e1b8a5252e86

if [ ! -d frappe_docker ]; then
  git init -q frappe_docker
  git -C frappe_docker remote add origin https://github.com/frappe/frappe_docker
fi
if [ "$(git -C frappe_docker rev-parse -q --verify HEAD || true)" != "$FRAPPE_DOCKER_REF" ]; then
  git -C frappe_docker fetch -q --depth 1 origin "$FRAPPE_DOCKER_REF"
  git -C frappe_docker checkout -q "$FRAPPE_DOCKER_REF"
fi

compose() { docker compose -f frappe_docker/pwd.yml -f compose.override.yml "$@"; }

compose up -d

echo "Waiting for site creation (can take 10+ minutes on first start)..."
status=$(docker wait "$(compose ps -aq create-site)")
if [ "$status" != "0" ]; then
  compose logs --tail 50 create-site
  echo "Site creation failed (exit $status)." >&2
  exit 1
fi

for _ in $(seq 60); do
  if curl -fs -o /dev/null http://127.0.0.1:8080/api/method/ping; then
    echo "ERPNext is up at http://localhost:8080 (Administrator / admin)."
    echo "Next: python infra/setup_erpnext.py"
    exit 0
  fi
  sleep 5
done
echo "ERPNext did not answer on port 8080 within 5 minutes." >&2
exit 1
