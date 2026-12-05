#!/usr/bin/env python3
"""Run product repository CI on this Mac instead of GitHub-hosted runners.

  python3 infra/product-runners/runners.py linux REPO [REPO ...]   # Linux runners in the CI guest
  python3 infra/product-runners/runners.py mac REPO [REPO ...]     # macOS runners as the onesa-ci account
  python3 infra/product-runners/runners.py all                     # both, for every repository with workflows
  python3 infra/product-runners/runners.py status                  # registered product runners

A personal account can only register runners per repository, so each product
repository gets its own runner (one job at a time per repository). Linux jobs
run in a dedicated Lima guest with no host mounts; macOS jobs (Xcode, Android,
Mac tooling) run as the hidden onesa-ci account created by mac-account.sh. The
owner's gh credentials stay with the owner; each runner receives only its
one-hour registration token.
Workflows choose these runners through the repository variables described in
README.md, so a repository without them keeps GitHub-hosted runners.
"""
import fcntl
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = 'DruHustle'
VM = 'onesa-ci-linux'
VM_CPUS, VM_MEMORY_GIB, VM_DISK_GIB = 6, 8, 120
LINUX_LABELS = {'self-hosted', 'linux', 'arm64', 'onesa-linux'}
MAC_LABELS = {'self-hosted', 'macos', 'arm64', 'onesa-mac'}
MAC_ACCOUNT = 'onesa-ci'
SKIP = {'onesa-local-ci'}  # has its own dedicated runner (infra/local-runner)
GUEST_SCRIPT = '/run/onesa-product-runner'


def run(*args, data=None, capture=False, cwd=None):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE if capture else None, check=True, cwd=cwd).stdout


def api(path, method='GET'):
    return json.loads(run('gh', 'api', '--hostname', 'github.com', '--method', method, path, capture=True))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_repository(repo):
    require(repo.replace('-', '').replace('_', '').replace('.', '').isalnum(), 'Invalid repository name ' + repo)
    meta = api(f'repos/{OWNER}/{repo}')
    require(meta['full_name'] == f'{OWNER}/{repo}' and meta['owner']['login'] == OWNER
            and meta.get('permissions', {}).get('admin') and not meta.get('archived'),
            f'{OWNER}/{repo} must be an active repository you administer.')


def registered(repo, name):
    listing = api(f'repos/{OWNER}/{repo}/actions/runners?per_page=100')
    require(listing['total_count'] == len(listing['runners']), 'Incomplete runner inventory for ' + repo)
    found = [r for r in listing['runners'] if r['name'] == name]
    require(len(found) <= 1, f'Duplicate runner name {name} in {repo}.')
    return found[0] if found else None


def instances():
    raw = run('limactl', 'list', '--json', capture=True)
    return {item['name']: item for item in (json.loads(line) for line in raw.splitlines() if line)}


def ensure_vm():
    vm = instances().get(VM)
    if vm is None:
        run('limactl', 'create', '--tty=false', '--plain', '--vm-type=vz', '--arch=aarch64',
            f'--cpus={VM_CPUS}', f'--memory={VM_MEMORY_GIB}', f'--disk={VM_DISK_GIB}', '--name=' + VM,
            'template:ubuntu-24.04')
        vm = instances()[VM]
    require(vm['arch'] == 'aarch64' and vm['vmType'] == 'vz' and not vm.get('additionalDisks'),
            'Unexpected CI guest definition.')
    if vm['status'] != 'Running':
        run('limactl', 'start', '--tty=false', VM)
    run('limactl', 'start-at-login', VM)


def guest(*args, **kwargs):
    return run('limactl', 'shell', '--tty=false', '--workdir=/', VM, *args, **kwargs)


def wait_online(repo, name, labels):
    for _ in range(20):
        observed = registered(repo, name)
        if observed and observed['status'] == 'online':
            found = {label['name'].lower() for label in observed['labels']}
            require(labels <= found, f'{repo}: unexpected labels {sorted(found)}')
            print(f'Online: {OWNER}/{repo} / {name}')
            return
        time.sleep(3)
    raise ValueError(f'{repo}: {name} is installed but not online yet; check its log and rerun.')


def token_for(repo, name, local):
    remote = registered(repo, name)
    if local:
        record = json.loads(local.decode('utf-8-sig'))
        require(remote and record.get('agentId') == remote['id'],
                f'{repo}: this Mac and GitHub disagree about {name}. Inspect it before rerunning.')
        return b''
    require(not remote, f'{repo}: {name} is registered elsewhere. Remove that registration first.')
    return api(f'repos/{OWNER}/{repo}/actions/runners/registration-token', 'POST')['token'].encode() + b'\n'


MAC_REGISTER = r'''
set -euo pipefail
repo=$1 name=$2 version=2.338.2 sha=25a065af409ffa317ab4d5a3b614dd15fc9c40f2172bc1b35a1b1258e919a388
cd "$HOME/runners"
if [[ ! -f "$repo/.runner" ]]; then
  archive=.cache/actions-runner-osx-arm64-$version.tar.gz
  mkdir -p .cache
  if ! printf '%s  %s\n' "$sha" "$archive" | shasum -a 256 -c -s 2>/dev/null; then
    curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 3 -o "$archive.part" \
      "https://github.com/actions/runner/releases/download/v$version/actions-runner-osx-arm64-$version.tar.gz"
    printf '%s  %s\n' "$sha" "$archive.part" | shasum -a 256 -c -s
    mv -f "$archive.part" "$archive"
  fi
  mkdir -p "$repo"
  tar -xzf "$archive" -C "$repo"
  IFS= read -r token
  [[ -n "$token" ]]
  (cd "$repo" && ACTIONS_RUNNER_INPUT_TOKEN=$token ./config.sh --unattended --url "https://github.com/DruHustle/$repo" \
    --name "$name" --labels onesa-mac --work _work >/dev/null)
fi
# Temurin JDKs under the names GitHub's images export (JAVA_HOME_17_X64, ...), shared by all runners.
for v in 17 21; do
  if [[ ! -x "$HOME/jdks/$v/Contents/Home/bin/java" ]]; then
    meta=$(curl --fail --silent --show-error --proto '=https' "https://api.adoptium.net/v3/assets/latest/$v/hotspot?os=mac&architecture=aarch64&image_type=jdk&vendor=eclipse")
    read -r url sum < <(/usr/bin/python3 -c 'import json,sys; p=json.load(sys.stdin)[0]["binary"]["package"]; print(p["link"], p["checksum"])' <<< "$meta")
    mkdir -p "$HOME/jdks/.part"
    curl --fail --silent --show-error --location --proto '=https' -o "$HOME/jdks/.part/$v.tar.gz" "$url"
    printf '%s  %s\n' "$sum" "$HOME/jdks/.part/$v.tar.gz" | shasum -a 256 -c -s
    rm -rf "$HOME/jdks/.part/$v" && mkdir "$HOME/jdks/.part/$v"
    tar -xzf "$HOME/jdks/.part/$v.tar.gz" -C "$HOME/jdks/.part/$v" --strip-components 1
    rm -rf "$HOME/jdks/$v" && mv "$HOME/jdks/.part/$v" "$HOME/jdks/$v" && rm -f "$HOME/jdks/.part/$v.tar.gz"
  fi
done
j17=$HOME/jdks/17/Contents/Home j21=$HOME/jdks/21/Contents/Home sdk=$HOME/Library/Android/sdk
printf '%s\n' LANG=en_US.UTF-8 "ANDROID_HOME=$sdk" "ANDROID_SDK_ROOT=$sdk" "JAVA_HOME=$j17" \
  "JAVA_HOME_17_X64=$j17" "JAVA_HOME_17_arm64=$j17" "JAVA_HOME_21_X64=$j21" "JAVA_HOME_21_arm64=$j21" \
  "AGENT_TOOLSDIRECTORY=$HOME/hostedtoolcache" > "$repo/.env"  # setup-python otherwise installs into /Users/runner
# Jobs moved from Ubuntu call GNU checksum/timeout options (sha256sum --check, base64 -w0).
mkdir -p "$HOME/ci-bin"
for t in sha1sum sha256sum sha512sum timeout base64; do
  [[ -x /opt/homebrew/bin/g$t ]] && ln -sfn "/opt/homebrew/bin/g$t" "$HOME/ci-bin/$t"
done
printf '%s\n' "$HOME/ci-bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" > "$repo/.path"
'''


def as_ci(*args, **kwargs):
    # The owner's home is closed to onesa-ci; start from / to avoid getcwd errors.
    return run('sudo', '-n', '-u', MAC_ACCOUNT, '-H', *args, cwd='/', **kwargs)


def mac(repos):
    for repo in repos:
        check_repository(repo)
    try:
        as_ci('test', '-f', f'/Users/{MAC_ACCOUNT}/runners/supervise.sh')
    except subprocess.CalledProcessError:
        raise ValueError('Run once first: sudo bash infra/product-runners/mac-account.sh')
    as_ci('sh', '-c', 'cat > "$HOME/runners/supervise.sh"', data=(HERE / 'mac-supervise.sh').read_bytes())
    for repo in repos:
        name = f'onesa-ci-mac-{repo}'
        local = as_ci('sh', '-c', 'test ! -f "$1" || cat "$1"', 'sh', f'/Users/{MAC_ACCOUNT}/runners/{repo}/.runner', capture=True)
        as_ci('bash', '-c', MAC_REGISTER, 'register', repo, name, data=token_for(repo, name, local))
        wait_online(repo, name, MAC_LABELS)


def product_repositories():
    repos = json.loads(run('gh', 'repo', 'list', OWNER, '--limit', '200', '--no-archived', '--source',
                           '--json', 'name', capture=True))
    names = []
    for repo in sorted(r['name'] for r in repos if r['name'] not in SKIP):
        try:
            if api(f'repos/{OWNER}/{repo}/contents/.github/workflows'):
                names.append(repo)
        except subprocess.CalledProcessError:
            pass
    return names


def linux(repos):
    for repo in repos:
        check_repository(repo)
    ensure_vm()
    # A non-PTY SSH session may deliver stdin through a socket; write it with cat.
    guest('sudo', 'sh', '-c', 'umask 077; cat > "$1" && chmod 0700 "$1"', 'sh', GUEST_SCRIPT,
          data=(HERE / 'linux-guest.sh').read_bytes())
    guest('sudo', 'bash', GUEST_SCRIPT, 'provision')
    for repo in repos:
        name = f'{VM}-{repo}'
        local = guest('sudo', 'sh', '-c', 'test ! -f "$1" || cat "$1"', 'sh',
                      f'/opt/actions-runner/{repo}/.runner', capture=True)
        guest('sudo', 'bash', GUEST_SCRIPT, 'register', repo, data=token_for(repo, name, local))
        wait_online(repo, name, LINUX_LABELS)


def status():
    repos = json.loads(run('gh', 'repo', 'list', OWNER, '--limit', '200', '--no-archived', '--json', 'name', capture=True))
    for repo in sorted(r['name'] for r in repos):
        runners = api(f'repos/{OWNER}/{repo}/actions/runners?per_page=100')['runners']
        mine = [f"{r['name']} {r['status']}{' busy' if r['busy'] else ''}" for r in runners if r['name'].startswith('onesa-ci-')]
        if mine:
            print(f'{repo}: ' + '; '.join(mine))


def main(argv):
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'Run on the Apple Silicon CI Mac.')
    require(os.geteuid() != 0, 'Run as the signed-in macOS user.')
    require(shutil.which('gh') and shutil.which('limactl'), 'Install GitHub CLI and Lima first.')
    if argv[:1] == ['status']:
        return status()
    require(argv[:1] == ['all'] or (len(argv) >= 2 and argv[0] in ('linux', 'mac')), __doc__)
    state = Path.home() / 'Library/Application Support/Onesa/product-runners'
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / 'setup.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if argv[0] == 'all':
            repos = product_repositories()
            print('Repositories:', ' '.join(repos))
            linux(repos)
            mac(repos)
        else:
            (linux if argv[0] == 'linux' else mac)(argv[1:])


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
