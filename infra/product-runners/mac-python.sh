#!/bin/bash
# Run by the Mac's owner with sudo, once (and again to add versions):
#   sudo bash infra/product-runners/mac-python.sh [3.11 3.12 3.13]
#
# actions/setup-python installs macOS Python with "sudo installer", which the
# onesa-ci account cannot (and should not be able to) run. This installs the
# same official builds (github.com/actions/python-versions) ahead of time into
# onesa-ci's tool cache, so setup-python finds them and installs nothing.
# The framework versions it installs are handed to onesa-ci (so jobs can pip
# install, as on hosted runners), and the installer's /usr/local/bin links are
# removed so the owner's own python3 is unchanged. setup-python on macOS
# ignores AGENT_TOOLSDIRECTORY and always uses /Users/runner/hostedtoolcache
# (the hosted image's path), so that path is linked to onesa-ci's tool cache.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
account=onesa-ci
cache=/Users/$account/hostedtoolcache
versions=("$@")
[[ ${#versions[@]} -gt 0 ]] || versions=(3.11 3.12 3.13)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
framework=/Library/Frameworks/Python.framework/Versions
links_before=$(find /usr/local/bin -maxdepth 1 -lname '*Python.framework*' 2>/dev/null | sort)
curl --fail --silent --show-error --proto '=https' -o "$work/manifest.json" \
  https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json
for minor in "${versions[@]}"; do
  [[ "$minor" =~ ^3\.[0-9]+$ ]] || { echo "Use major.minor, e.g. 3.12" >&2; exit 2; }
  full= url=
  read -r full url < <(/usr/bin/python3 - "$work/manifest.json" "$minor" <<'PY'
import json, sys
for r in json.load(open(sys.argv[1])):
    if r['version'].startswith(sys.argv[2] + '.') and r.get('stable'):
        for f in r['files']:
            if f['platform'] == 'darwin' and f['arch'] == 'arm64' and not f['filename'].endswith('-freethreaded.tar.gz'):
                print(r['version'], f['download_url']); sys.exit()
PY
)
  [[ "$url" == https://github.com/actions/python-versions/releases/download/* ]] ||
    { echo "No macOS arm64 build of Python $minor in actions/python-versions" >&2; exit 3; }
  if [[ -f "$cache/Python/$full/arm64.complete" ]]; then echo "Python $full already installed"; continue; fi
  mkdir -p "$work/$full"
  curl --fail --silent --show-error --location --proto '=https' -o "$work/$full.tgz" "$url"
  tar -xzf "$work/$full.tgz" -C "$work/$full"
  (cd "$work/$full" && AGENT_TOOLSDIRECTORY="$cache" bash ./setup.sh >/dev/null)
  echo "Installed Python $full"
done
for minor in "${versions[@]}"; do
  [[ -d "$framework/$minor" ]] && chown -R "$account:$account" "$framework/$minor"
done
comm -13 <(echo "$links_before") <(find /usr/local/bin -maxdepth 1 -lname '*Python.framework*' 2>/dev/null | sort) |
  while read -r link; do [[ -n "$link" ]] && rm -f "$link"; done
chown -R "$account:$account" "$cache"
hosted=/Users/runner/hostedtoolcache
if [[ ! -e "$hosted" && ! -L "$hosted" ]]; then
  [[ -d /Users/runner ]] || install -d -o root -g wheel -m 0755 /Users/runner
  ln -s "$cache" "$hosted"
fi
[[ "$(readlink "$hosted")" == "$cache" ]] || { echo "$hosted exists and is not a link to $cache" >&2; exit 4; }
echo "Done. Tool cache: $cache/Python"
