#!/usr/bin/env bash
# Runs as root inside the dedicated product CI guest (Ubuntu 24.04 ARM64, no host
# mounts). "provision" installs the tools GitHub's Ubuntu images provide that the
# product workflows use; "register REPO" adds one repository-scoped runner and
# reads its registration token from stdin. Both are safe to rerun.
#
# The guest is the trust boundary: the runner account has passwordless sudo and
# Docker access inside it, as on GitHub-hosted Ubuntu, and nothing from the Mac
# (files, keys, credentials) is shared with it.
#
# Hosted jobs each get a whole machine, so workflows bind fixed ports
# (127.0.0.1:5432, :3100, ...) and fixed Compose project names. Each repository's
# runner therefore gets its own network namespace (NAT through the guest) and its
# own Docker engine, so jobs from different repositories cannot collide.
set -euo pipefail
umask 022
exec 9>/run/lock/onesa-product-runners.lock
flock 9
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_ID" == 24.04 && $(uname -m) == aarch64 ]]
if findmnt -rn -t virtiofs,9p,fuse.sshfs,nfs,nfs4,cifs | grep -q .; then
  echo 'A host or network filesystem is mounted in the CI guest' >&2
  exit 1
fi

owner=DruHustle
account=runner
root=/opt/actions-runner
version=2.338.2
sha=670adb2f268fe21dcbb58b3db0e0aa9d5b3bddfe2c651481336e561ff86de945
label=onesa-linux

provision() {
  export DEBIAN_FRONTEND=noninteractive
  apt-get -q update >/dev/null
  apt-get -q install -y --no-install-recommends \
    ca-certificates curl wget git git-lfs gnupg openssh-client jq zip unzip xz-utils zstd rsync file \
    build-essential pkg-config python3 python3-pip python3-venv sqlite3 \
    libicu74 libssl3t64 liblttng-ust1t64 \
    docker.io docker-compose-v2 docker-buildx \
    iproute2 iptables nftables util-linux postgresql-client gh sudo locales tzdata chrony \
    openjdk-17-jdk-headless openjdk-21-jdk-headless >/dev/null
  # The VM's clock lags after the Mac sleeps; runner tokens then look expired and
  # jobs are abandoned. Let chrony step the clock whenever it is more than 1s off.
  # Ubuntu's chrony.conf ends with "makestep 1 3", which overrides conf.d and only
  # steps during the first three updates, so change that line itself.
  sed -i 's/^makestep .*/makestep 1 -1/' /etc/chrony/chrony.conf
  rm -f /etc/chrony/conf.d/onesa-ci-step.conf
  systemctl enable --now chrony >/dev/null 2>&1 && systemctl restart chrony
  if ! swapon --show=NAME --noheadings | grep -qx /swapfile; then
    [[ -f /swapfile ]] || { fallocate -l 8G /swapfile; chmod 0600 /swapfile; mkswap /swapfile >/dev/null; }
    swapon /swapfile
  fi
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  getent passwd "$account" >/dev/null || useradd --create-home --shell /bin/bash "$account"
  usermod -aG docker "$account"
  printf '%s ALL=(ALL) NOPASSWD:ALL\nDefaults env_keep += "DOCKER_HOST"\n' "$account" > /etc/sudoers.d/90-actions-runner
  chmod 0440 /etc/sudoers.d/90-actions-runner
  visudo -cqf /etc/sudoers.d/90-actions-runner
  install -d -m 0755 "$root" "$root/.cache"
  # Namespaces cannot reach the 127.0.0.53 stub; resolve through the upstream directly.
  ln -sfn /run/systemd/resolve/resolv.conf /etc/resolv.conf
  grep -qw "$(hostname)" /etc/hosts || printf '127.0.1.1 %s\n' "$(hostname)" >> /etc/hosts
  printf 'net.ipv4.ip_forward = 1\n' > /etc/sysctl.d/90-onesa-ci.conf
  sysctl -q --system
  # Runners use their own engines; the default one stays off.
  systemctl disable docker.service docker.socket >/dev/null 2>&1 || true

  cat > /usr/local/sbin/onesa-ci-netns <<'NETNS'
#!/bin/bash
# Creates the network namespace ci-REPO: veth 10.231.K.1/30 <-> 10.231.K.2/30, NAT out of the guest.
set -euo pipefail
repo=$1
[[ "$repo" =~ ^[A-Za-z0-9._-]+$ ]]
k=$(cat "/opt/actions-runner/$repo/.netindex")
[[ "$k" =~ ^[0-9]+$ ]] && (( k >= 1 && k <= 250 ))
ns=ci-$repo host=vci$k peer=vci${k}p
sysctl -qw net.ipv4.ip_forward=1
iptables -t nat -C POSTROUTING -s 10.231.0.0/16 ! -d 10.231.0.0/16 -j MASQUERADE 2>/dev/null ||
  iptables -t nat -A POSTROUTING -s 10.231.0.0/16 ! -d 10.231.0.0/16 -j MASQUERADE
iptables -C FORWARD -i vci+ -j ACCEPT 2>/dev/null || iptables -I FORWARD -i vci+ -j ACCEPT
iptables -C FORWARD -o vci+ -j ACCEPT 2>/dev/null || iptables -I FORWARD -o vci+ -j ACCEPT
[[ -e "/run/netns/$ns" ]] || ip netns add "$ns"
if ! ip link show "$host" >/dev/null 2>&1; then
  ip link add "$host" type veth peer name "$peer"
  ip link set "$peer" netns "$ns"
fi
ip addr replace "10.231.$k.1/30" dev "$host"
ip link set "$host" up
ip -n "$ns" link set lo up
ip -n "$ns" addr replace "10.231.$k.2/30" dev "$peer"
ip -n "$ns" link set "$peer" up
ip -n "$ns" route replace default via "10.231.$k.1"
NETNS
  chmod 0755 /usr/local/sbin/onesa-ci-netns

  cat > /etc/systemd/system/onesa-netns@.service <<'UNIT'
[Unit]
Description=Network namespace for the %i runner
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/onesa-ci-netns %i
UNIT
  # containerd and dockerd both run inside the repository's network namespace (nsenter joins only
  # that namespace, so they share the guest's mounts). Containers, including --network host ones,
  # inherit containerd's namespace, so "host" means the repository's namespace, not the guest's.
  cat > /etc/systemd/system/onesa-containerd@.service <<'UNIT'
[Unit]
Description=containerd for the %i runner
Requires=onesa-netns@%i.service
After=onesa-netns@%i.service
[Service]
ExecStartPre=/usr/bin/install -d -m 0711 /run/containerd-ci /var/lib/containerd-ci
ExecStart=/usr/bin/nsenter --net=/run/netns/ci-%i -- /usr/bin/containerd --address /run/containerd-ci/%i.sock --root /var/lib/containerd-ci/%i --state /run/containerd-ci/%i
Restart=always
RestartSec=5
Delegate=yes
KillMode=process
LimitNOFILE=infinity
TasksMax=infinity
OOMScoreAdjust=-999
UNIT
  cat > /etc/systemd/system/onesa-dockerd@.service <<'UNIT'
[Unit]
Description=Docker engine for the %i runner
Requires=onesa-containerd@%i.service
After=onesa-containerd@%i.service
[Service]
ExecStart=/usr/bin/nsenter --net=/run/netns/ci-%i -- /usr/bin/dockerd --host unix:///run/docker-%i.sock --group docker --data-root /var/lib/docker-ci/%i --exec-root /run/docker-ci/%i --pidfile /run/docker-ci/%i.pid --containerd /run/containerd-ci/%i.sock --default-address-pool base=172.16.0.0/12,size=24
Restart=always
RestartSec=5
LimitNOFILE=infinity
Delegate=yes
KillMode=process
[Install]
WantedBy=multi-user.target
UNIT

  cat > /etc/systemd/system/onesa-runner@.service <<'UNIT'
[Unit]
Description=GitHub Actions runner for DruHustle/%i
Requires=onesa-dockerd@%i.service
After=onesa-dockerd@%i.service
[Service]
User=runner
Group=runner
WorkingDirectory=/opt/actions-runner/%i
NetworkNamespacePath=/run/netns/ci-%i
Environment=HOME=/home/runner
Environment=DOCKER_HOST=unix:///run/docker-%i.sock
ExecStart=/opt/actions-runner/%i/runsvc.sh
KillMode=process
KillSignal=SIGTERM
TimeoutStopSec=5min
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
UNIT
  # Hosted runners start clean; these keep the persistent guest's disk in check.
  cat > /etc/systemd/system/onesa-ci-prune.service <<'UNIT'
[Unit]
Description=Remove CI images, containers and build cache older than three days
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'for s in /run/docker-*.sock; do DOCKER_HOST=unix://$s docker system prune --all --force --filter until=72h; DOCKER_HOST=unix://$s docker builder prune --all --force --filter until=72h; done' 
UNIT
  cat > /etc/systemd/system/onesa-ci-prune.timer <<'UNIT'
[Unit]
Description=Daily CI Docker cleanup
[Timer]
OnCalendar=daily
Persistent=true
[Install]
WantedBy=timers.target
UNIT
  # setup-python's ARM64 builds find libpython only through LD_LIBRARY_PATH; tests that start
  # Python with a cleared environment need the loader to know those directories too.
  cat > /usr/local/sbin/onesa-ci-toolcache-libs <<'LIBS'
#!/bin/sh
conf=/etc/ld.so.conf.d/onesa-toolcache.conf
next=$(ls -d /opt/actions-runner/*/_work/_tool/Python/*/*/lib 2>/dev/null | sort)
[ "$next" = "$(cat "$conf" 2>/dev/null)" ] && exit 0
printf '%s\n' "$next" > "$conf"
ldconfig
LIBS
  chmod 0755 /usr/local/sbin/onesa-ci-toolcache-libs
  cat > /etc/systemd/system/onesa-ci-toolcache-libs.service <<'UNIT'
[Unit]
Description=Register tool-cache Python libraries with the dynamic loader
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/onesa-ci-toolcache-libs
UNIT
  cat > /etc/systemd/system/onesa-ci-toolcache-libs.timer <<'UNIT'
[Unit]
Description=Refresh tool-cache library registration
[Timer]
OnBootSec=30s
OnUnitActiveSec=20s
AccuracySec=1s
[Install]
WantedBy=timers.target
UNIT
  systemctl daemon-reload
  systemctl enable --now onesa-ci-prune.timer onesa-ci-toolcache-libs.timer >/dev/null
}

register() {
  local repo=$1
  [[ "$repo" =~ ^[A-Za-z0-9._-]+$ ]]
  local dir="$root/$repo" name="onesa-ci-linux-$repo"
  if [[ ! -f "$dir/.runner" ]]; then
    local archive="$root/.cache/actions-runner-linux-arm64-$version.tar.gz"
    if ! printf '%s  %s\n' "$sha" "$archive" | sha256sum --check --status 2>/dev/null; then
      curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --retry 3 \
        -o "$archive.part" "https://github.com/actions/runner/releases/download/v$version/actions-runner-linux-arm64-$version.tar.gz"
      printf '%s  %s\n' "$sha" "$archive.part" | sha256sum --check --status
      mv -f "$archive.part" "$archive"
    fi
    install -d -o "$account" -g "$account" -m 0750 "$dir"
    runuser -u "$account" -- tar -xzf "$archive" -C "$dir"
    local token
    IFS= read -r token
    [[ -n "$token" ]]
    (cd "$dir" && runuser -u "$account" -- env ACTIONS_RUNNER_INPUT_TOKEN="$token" ./config.sh --unattended \
      --url "https://github.com/$owner/$repo" --name "$name" --labels "$label" --work _work >/dev/null)
  fi
  if [[ ! -f "$dir/.netindex" ]]; then
    local k=1
    while grep -qx "$k" "$root"/*/.netindex 2>/dev/null; do k=$((k + 1)); done
    (( k <= 250 ))
    echo "$k" > "$dir/.netindex"
  fi
  python3 - "$dir/.runner" "$name" "https://github.com/$owner/$repo" <<'PY'
import json, sys
r = json.loads(open(sys.argv[1], 'rb').read())
assert r['agentName'] == sys.argv[2] and r['gitHubUrl'].rstrip('/') == sys.argv[3], r
PY
  # Variables GitHub's Ubuntu image provides that workflows read directly.
  printf '%s\n' LANG=C.UTF-8 \
    JAVA_HOME=/usr/lib/jvm/java-17-openjdk-arm64 \
    JAVA_HOME_17_X64=/usr/lib/jvm/java-17-openjdk-arm64 JAVA_HOME_17_arm64=/usr/lib/jvm/java-17-openjdk-arm64 \
    JAVA_HOME_21_X64=/usr/lib/jvm/java-21-openjdk-arm64 JAVA_HOME_21_arm64=/usr/lib/jvm/java-21-openjdk-arm64 \
    > "$dir/.env"
  chown "$account:$account" "$dir/.env"
  # GitHub's service wrapper starts its supervisor relative to the runner root.
  (cd "$dir" && runuser -u "$account" -- sh -eu -c 'cmp -s bin/runsvc.sh runsvc.sh || install -m 0755 bin/runsvc.sh runsvc.sh')
  # Engine data from before the per-repository containerd refers to content it no longer has.
  if [[ ! -f "/var/lib/docker-ci/$repo/.onesa-containerd" ]] && ! systemctl is-active --quiet "onesa-runner@$repo.service"; then
    systemctl stop "onesa-dockerd@$repo.service" 2>/dev/null || true
    rm -rf "/var/lib/docker-ci/$repo"
    install -d -m 0710 "/var/lib/docker-ci/$repo"
    touch "/var/lib/docker-ci/$repo/.onesa-containerd"
  fi
  systemctl enable "onesa-containerd@$repo.service" "onesa-dockerd@$repo.service" "onesa-runner@$repo.service" >/dev/null 2>&1
  systemctl start "onesa-dockerd@$repo.service"
  # Moving an existing runner into its namespace restarts it, which ends a running job;
  # restart idle runners by hand to move them in.
  if ! systemctl is-active --quiet "onesa-runner@$repo.service"; then systemctl start "onesa-runner@$repo.service"; fi
  systemctl is-active --quiet "onesa-runner@$repo.service"
}

case "${1:-}" in
  provision) provision ;;
  register) register "${2:?repository name}" ;;
  *) echo "usage: $0 provision | register REPO" >&2; exit 2 ;;
esac
