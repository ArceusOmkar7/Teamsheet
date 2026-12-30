#!/usr/bin/env bash
# Deploy the production branch on the VM; teamsheet-deploy.timer runs this as the teamsheet user.
# Each commit gets its own directory with its own venv and frontend build, so the live site is untouched
# until `current` is switched, and a release that fails its health check is switched back.
#   /opt/teamsheet            git checkout, only used to fetch
#   /opt/teamsheet/data       shared by all releases
#   /opt/teamsheet/releases   one directory per deployed commit
#   /opt/teamsheet/current    symlink to the live release
set -euo pipefail
ROOT=${TEAMSHEET_ROOT:-/opt/teamsheet}
HEALTH_URL=http://127.0.0.1:8000/api/health
HEALTH_SECONDS=300 # model artifacts load at startup

switch_to() {
  ln -sfn "$1" "$ROOT/current.new"
  mv -T "$ROOT/current.new" "$ROOT/current"
  sudo -n /usr/bin/systemctl restart teamsheet-api.service
}

healthy() {
  # Polls the real endpoint every 2 s; past the deadline it is an error.
  curl --silent --show-error --fail --output /dev/null --max-time 60 \
    --retry 1000 --retry-all-errors --retry-delay 2 --retry-max-time "$HEALTH_SECONDS" "$HEALTH_URL"
}

git -C "$ROOT" fetch --quiet origin +refs/heads/production:refs/remotes/origin/production
sha=$(git -C "$ROOT" rev-parse origin/production)
previous=$(readlink "$ROOT/current" || true)
release=$ROOT/releases/$sha

[ "$previous" = "$release" ] && exit 0
if [ "$(cat "$ROOT/releases/failed" 2>/dev/null)" = "$sha" ]; then
  echo "$sha failed its health check before; waiting for a newer commit"
  exit 0
fi

echo "Building $sha"
rm -rf "$release"
mkdir -p "$release"
git -C "$ROOT" archive "$sha" | tar -x -C "$release"
ln -s "$ROOT/data" "$release/data"
"$release/deploy/gcp/install-python.sh" "$release/.venv"
(cd "$release/frontend" && npm ci --no-audit --no-fund && npm run build && rm -rf node_modules)
echo "$sha" > "$release/frontend/dist/version.txt"

echo "Switching to $sha"
switch_to "$release"
if ! healthy; then
  echo "$sha" > "$ROOT/releases/failed"
  if [ -z "$previous" ]; then
    echo "Health check failed and there is no earlier release to return to" >&2
    exit 1
  fi
  echo "Health check failed; returning to $previous" >&2
  switch_to "$previous"
  rm -rf "$release"
  healthy
  exit 1
fi
echo "Deployed $sha"

# Keep the three newest releases; a refresh that is still running may be using the previous one.
ls -1dt "$ROOT"/releases/*/ | tail -n +4 | xargs -r rm -rf
