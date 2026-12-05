# Product repository runners

Runs the product repositories' GitHub Actions jobs on the owner's Apple Silicon Mac instead of GitHub-hosted runners, so the repositories can be private without spending Actions minutes.

| Jobs | Where | Labels |
| --- | --- | --- |
| Linux (web, API, Docker, Playwright) | Lima guest `onesa-ci-linux` (Ubuntu 24.04 ARM64, 6 CPU, 8 GiB + 8 GiB swap, no host mounts) | `self-hosted, Linux, ARM64, onesa-linux` |
| Apple and Android (Xcode, simulators, Gradle) | macOS, as the hidden `onesa-ci` account | `self-hosted, macOS, ARM64, onesa-mac` |

A personal account can only register runners per repository, so every repository has one Linux and one macOS runner (`onesa-ci-linux-REPO`, `onesa-ci-mac-REPO`), each running one job at a time. In the guest, each repository's runner has its own network namespace (NAT through the guest) and its own Docker engine, so fixed ports and Compose project names from different repositories never collide. Android builds run on the Mac because the Android build tools have no Linux ARM64 build.

## Setup

```sh
sudo bash infra/product-runners/mac-account.sh    # once, as the owner (admin password)
sudo bash infra/product-runners/mac-python.sh     # Python 3.11-3.13 for setup-python (rerun to add versions)
python3 infra/product-runners/runners.py all      # every repository with workflows
python3 infra/product-runners/runners.py status
```

`mac-account.sh` creates the passwordless, hidden `onesa-ci` account in its own group, makes the owner's home `750`, lets the owner run commands as `onesa-ci`, copies the owner's Android SDK, and installs the `eu.onesa.ci-runners` LaunchDaemon that keeps every configured runner in `~onesa-ci/runners` running. `actions/setup-python` installs macOS Python with `sudo installer`, which `onesa-ci` cannot run, so `mac-python.sh` installs the same builds into its tool cache ahead of time (and links `/Users/runner/hostedtoolcache`, the path setup-python always uses on macOS, to it); a job asking for a version that is not installed fails. `runners.py` is safe to rerun; it refuses to replace a registration that does not match this Mac.

## Selecting the runners in a repository

`route-workflows.py REPO_PATH` rewrites plain hosted `runs-on` labels to

```yaml
runs-on: ${{ fromJSON(!github.event.pull_request.head.repo.fork && vars.ONESA_LINUX_RUNNER || '"ubuntu-24.04"') }}
```

(`ONESA_MAC_RUNNER` for macOS/Xcode jobs, `ONESA_ANDROID_RUNNER` for Android jobs). Expressions and matrices are listed for manual review. Then set the repository variables:

```sh
gh variable set ONESA_LINUX_RUNNER   --repo DruHustle/REPO --body '["self-hosted","Linux","ARM64","onesa-linux"]'
gh variable set ONESA_MAC_RUNNER     --repo DruHustle/REPO --body '["self-hosted","macOS","ARM64","onesa-mac"]'
gh variable set ONESA_ANDROID_RUNNER --repo DruHustle/REPO --body '["self-hosted","macOS","ARM64","onesa-mac"]'
```

Deleting a variable sends those jobs back to GitHub-hosted runners. Pull requests from forks always use GitHub-hosted runners.

## Differences from GitHub-hosted runners

- The runners persist between jobs: tool caches, `~/.npm` and Docker images are reused. A daily timer prunes Docker data older than three days.
- `onesa-ci` has no `sudo` and cannot `brew install` (Homebrew belongs to the owner); install shared tools once as the owner. Tools in `/opt/homebrew/bin` are on its `PATH`.
- macOS jobs run in a background session without a logged-in desktop.
- One job per repository and platform at a time; queue rather than parallel jobs.
