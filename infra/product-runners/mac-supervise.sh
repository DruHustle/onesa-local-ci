#!/bin/bash
# Runs as onesa-ci under the eu.onesa.ci-runners LaunchDaemon. Keeps one
# GitHub Actions runner process alive per configured directory in ~/runners
# and picks up newly registered runners without admin rights.
# (macOS /bin/bash is 3.2: no associative arrays.)
set -u
cd "$HOME/runners"
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
export LANG=en_US.UTF-8
mkdir -p .pids .logs
stop() {
  for f in .pids/*; do [[ -f "$f" ]] && kill -TERM "$(cat "$f")" 2>/dev/null; done
  wait
  exit 0
}
trap stop TERM INT
rm -f .pids/*
while true; do
  for dir in */; do
    repo=${dir%/}
    [[ -f "$repo/.runner" && ! -f "$repo/.disabled" ]] || continue
    pid=$(cat ".pids/$repo" 2>/dev/null)
    if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
      # GitHub's service wrapper applies .path; .env is exported here as well, as svc.sh does.
      (cd "$repo" && { cmp -s bin/runsvc.sh runsvc.sh || install -m 0755 bin/runsvc.sh runsvc.sh; } &&
        set -a && { [[ ! -f .env ]] || . ./.env; } && set +a &&
        exec ./runsvc.sh >> "../.logs/$repo.log" 2>&1) &
      echo $! > ".pids/$repo"
      echo "$(date -u +%FT%TZ) started $repo ($!)"
    fi
  done
  sleep 20 &
  wait $!
done
