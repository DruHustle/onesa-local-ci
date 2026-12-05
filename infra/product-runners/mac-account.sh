#!/bin/bash
# One-time setup, run by the Mac's owner with sudo:
#   sudo bash infra/product-runners/mac-account.sh
#
# Creates the hidden standard account "onesa-ci" that runs the macOS GitHub
# Actions runners, so CI jobs (and the npm/Gradle/CocoaPods code they execute)
# cannot read the owner's SSH keys, CLI logins, keychain or project files.
#  - The account has no password and cannot log in; its own group, not staff.
#  - The owner's home becomes 750 so other local accounts cannot read it.
#  - The owner may run commands as onesa-ci (not the reverse), which is how
#    runners.py registers runners without further admin prompts.
#  - A LaunchDaemon runs the runner supervisor as onesa-ci at boot.
#  - The owner's Android SDK (licences already accepted on this Mac) is copied.
# Safe to rerun.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
owner=${SUDO_USER:?Run with sudo from the owner account}
[[ "$owner" != root ]]
account=onesa-ci
home=/Users/$account
here=$(cd "$(dirname "$0")" && pwd)

free_id() { # first id >= 600 unused for both users and groups
  local id=600
  while dscl . -search /Users UniqueID "$id" | grep -q . || dscl . -search /Groups PrimaryGroupID "$id" | grep -q .; do id=$((id + 1)); done
  echo "$id"
}

if ! dscl . -read "/Groups/$account" >/dev/null 2>&1; then
  gid=$(free_id)
  dscl . -create "/Groups/$account"
  dscl . -create "/Groups/$account" PrimaryGroupID "$gid"
  dscl . -create "/Groups/$account" RealName 'Onesa CI'
  dscl . -create "/Groups/$account" Password '*'
fi
gid=$(dscl . -read "/Groups/$account" PrimaryGroupID | awk '{print $2}')
if ! id "$account" >/dev/null 2>&1; then
  uid=$(free_id)
  dscl . -create "/Users/$account"
  dscl . -create "/Users/$account" UniqueID "$uid"
  dscl . -create "/Users/$account" PrimaryGroupID "$gid"
  dscl . -create "/Users/$account" RealName 'Onesa CI'
  dscl . -create "/Users/$account" UserShell /bin/zsh
  dscl . -create "/Users/$account" NFSHomeDirectory "$home"
  dscl . -create "/Users/$account" Password '*'
  dscl . -create "/Users/$account" IsHidden 1
fi
[[ ! -d "$home" ]] && createhomedir -c -u "$account" >/dev/null
chown "$account:$account" "$home"
chmod 0700 "$home"
if dsmemberutil checkmembership -U "$account" -G staff | grep -q 'is a member'; then
  echo "$account unexpectedly belongs to staff" >&2; exit 1
fi

# Keep the owner's files away from the CI account.
chmod 0750 "/Users/$owner"

printf '%s ALL=(%s) NOPASSWD: ALL\n' "$owner" "$account" > /etc/sudoers.d/onesa-ci
chmod 0440 /etc/sudoers.d/onesa-ci
visudo -cqf /etc/sudoers.d/onesa-ci

# Xcode components and licence are system-wide; make sure first-launch tasks ran.
xcodebuild -runFirstLaunch >/dev/null 2>&1 || true

sdk="/Users/$owner/Library/Android/sdk"
if [[ -d "$sdk" && ! -d "$home/Library/Android/sdk" ]]; then
  install -d -o "$account" -g "$account" -m 0700 "$home/Library" "$home/Library/Android"
  ditto "$sdk" "$home/Library/Android/sdk"
  chown -R "$account:$account" "$home/Library/Android/sdk"
fi

install -d -o "$account" -g "$account" -m 0700 "$home/runners" "$home/runners/.logs"
install -o "$account" -g "$account" -m 0700 "$here/mac-supervise.sh" "$home/runners/supervise.sh"
cat > /Library/LaunchDaemons/eu.onesa.ci-runners.plist <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>eu.onesa.ci-runners</string>
  <key>UserName</key><string>$account</string>
  <key>GroupName</key><string>$account</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$home/runners/supervise.sh</string></array>
  <key>WorkingDirectory</key><string>$home/runners</string>
  <key>EnvironmentVariables</key><dict><key>HOME</key><string>$home</string></dict>
  <key>SessionCreate</key><true/>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Interactive</string>
  <key>StandardOutPath</key><string>$home/runners/.logs/supervisor.log</string>
  <key>StandardErrorPath</key><string>$home/runners/.logs/supervisor.log</string>
</dict>
</plist>
PLIST
chmod 0644 /Library/LaunchDaemons/eu.onesa.ci-runners.plist
launchctl bootout system/eu.onesa.ci-runners 2>/dev/null || true
launchctl bootstrap system /Library/LaunchDaemons/eu.onesa.ci-runners.plist
echo "Ready: $account (uid $(id -u "$account")). Continue with: python3 infra/product-runners/runners.py mac REPO ..."
