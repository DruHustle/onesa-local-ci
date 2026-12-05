#!/usr/bin/env python3
"""Point a repository's workflow jobs at the local runners, with hosted fallback.

  python3 infra/product-runners/route-workflows.py PATH/TO/REPO [--check]

Each job whose runs-on is a plain GitHub-hosted label becomes

  runs-on: ${{ fromJSON(!github.event.pull_request.head.repo.fork && vars.ONESA_<KIND>_RUNNER || '"<old label>"') }}

KIND is LINUX for Ubuntu jobs, ANDROID for Ubuntu jobs that build Android (the
Android build tools have no Linux ARM64 build, so these run on the Mac), and MAC
for macOS/Xcode jobs. With the variable unset, or for pull requests from forks,
the job keeps its old hosted label. Jobs whose runs-on is already an
expression or a list are reported for review instead of changed.
"""
import re
import sys
from pathlib import Path

LINUX = re.compile(r'^ubuntu-[\w.-]+$')
MAC = re.compile(r'^(macos-[\w.-]+|xcode-[\w.-]+)$')
JOB = re.compile(r'^  ([A-Za-z0-9_-]+):\s*(#.*)?$')
RUNS_ON = re.compile(r'^(\s+runs-on:\s*)(\S.*?)\s*(#[^}]*)?$')
ANDROID_NAME = re.compile(r'android|\bapk\b|\baab\b', re.I)
ANDROID_BODY = re.compile(r'gradlew|sdkmanager|android-emulator-runner|assembleDebug|assembleRelease|bundleRelease|cap sync android|ANDROID_HOME', re.I)


def selector(kind, label):
    return ("${{ fromJSON(!github.event.pull_request.head.repo.fork && vars.ONESA_%s_RUNNER || '\"%s\"') }}"
            % (kind, label))


def jobs(lines):
    """Yield (key, start, end) for each job block under the top-level jobs: key."""
    try:
        top = next(i for i, line in enumerate(lines) if re.match(r'^jobs:\s*(#.*)?$', line))
    except StopIteration:
        return
    end = next((i for i in range(top + 1, len(lines)) if re.match(r'^[^\s#]', lines[i])), len(lines))
    starts = [(i, JOB.match(lines[i]).group(1)) for i in range(top + 1, end) if JOB.match(lines[i])]
    for n, (i, key) in enumerate(starts):
        yield key, i, starts[n + 1][0] if n + 1 < len(starts) else end


def route(path):
    lines = path.read_text().split('\n')
    changes, review = [], []
    for key, start, end in jobs(lines):
        body = '\n'.join(lines[start:end])
        name = re.search(r'^    name:\s*(.+)$', body, re.M)
        for i in range(start, end):
            m = RUNS_ON.match(lines[i])
            if not m or len(m.group(1)) - len(m.group(1).lstrip()) != 4:
                continue
            label = m.group(2).strip('\'"')
            routed = re.fullmatch(r"\$\{\{ fromJSON\(!github\.event\.pull_request\.head\.repo\.fork && vars\.ONESA_(LINUX|ANDROID|MAC)_RUNNER \|\| '\"([^\"]+)\"'\) \}\}", m.group(2))
            if routed:
                label = routed.group(2)  # already routed: re-check the kind below
            elif 'vars.ONESA_' in lines[i]:
                break
            if LINUX.match(label):
                android = ANDROID_NAME.search(key + ' ' + (name.group(1) if name else '')) or ANDROID_BODY.search(body)
                kind = 'ANDROID' if android else 'LINUX'
            elif MAC.match(label):
                kind = 'MAC'
            else:
                review.append(f'{path.name}:{i + 1} {key}: {lines[i].strip()}')
                break
            if routed and routed.group(1) == kind:
                break
            lines[i] = m.group(1) + selector(kind, label) + (' ' + m.group(3) if m.group(3) else '')
            changes.append(f'{path.name}:{i + 1} {key}: {label} -> {kind}')
            break
    return '\n'.join(lines), changes, review


def main(argv):
    if not argv or argv[0].startswith('-'):
        sys.exit(__doc__)
    check = '--check' in argv
    root = Path(argv[0]) / '.github/workflows'
    pending = 0
    for path in sorted(list(root.glob('*.yml')) + list(root.glob('*.yaml'))):
        text, changes, review = route(path)
        for line in changes:
            print('route ', line)
        for line in review:
            print('review', line)
        if changes:
            pending += 1
            if not check:
                path.write_text(text)
    if check and pending:
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
