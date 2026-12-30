#!/usr/bin/env bash
# Wait until the site serves the given commit. Fails if the VM is up but stays on another commit; only
# warns if the site is unreachable, because the VM is off overnight and deploys on its next boot.
# Usage: wait-for-deploy.sh <site-url> <commit>
set -euo pipefail
site=$1 sha=$2
deadline=$((SECONDS + ${WAIT_SECONDS:-1200}))
while :; do
  live=$(curl --silent --fail --max-time 10 "$site/version.txt?$sha" || true)
  if [ "$live" = "$sha" ]; then
    echo "Live: $sha"
    exit 0
  fi
  [ "$SECONDS" -ge "$deadline" ] && break
  sleep 15 # poll interval
done
if [[ $live =~ ^[0-9a-f]{40}$ ]]; then
  echo "::error::The site still serves $live. On the VM: journalctl -u teamsheet-deploy.service"
  exit 1
fi
echo "::warning::Released, but the site did not report a version (VM off or auto-deploy not installed)."
