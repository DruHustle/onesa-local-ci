# Mobile internal distribution inventory

`mobile-pipelines-current.json` records the eight authorized native products, their
preserved package identities, exact candidates and their review, product-owned release entry
points and observed protected-input names. Each repository owns its own build,
signing, upload and recovery implementation; this controller does not dispatch a
release or accept signing credentials.

The existing `portfolio-gates-current.json`, reviewed acceptance allowlists and
NO-GO decisions remain authoritative and unchanged. A pipeline PR, generated native
project, successful synthetic test, deployed web service or stored keystore password
does not establish signed-device acceptance or store distribution readiness.

## Canonical source

| Product | Native source | App identity |
| --- | --- | --- |
| Onesa Mobile | `onesa-mobile-frontend/mobile` | `eu.onesa.mobile.preview` |
| PasoFi | `pasofi-frontend/mobile` | `com.onesa.pasofi` |
| Onesa Drone | `frontend/drone/mobile` | `eu.onesa.drone` |
| Onesa Robot | `onesa-ai-robot-frontend/mobile` | `eu.onesa.robot` |
| Smart Farmer | `smart-farmer-frontend/mobile` | `eu.onesa.smartfarmer` |
| Smart Logistics | `smart-logistics-frontend/mobile` | `eu.onesa.logistics` |
| Smart Factory | `smart-factory-frontend/mobile` | `eu.onesa.factory` |
| Onesa AI Platform | `onesa-ai-platform-frontend/apps/mobile` | `eu.onesa.aiplatform` |

Robot preserves its existing development-branch native operator app, managed Onesa
sign-in, MFA, ownership, foreground supervision and independently verified Stop.
AI's new native source preserves its existing product app identity. Both products
follow their dev → staging → main process. Web-only products, the retired
consolidated repository, `portfolio` and `du-platform` are outside this mobile
inventory. No wrapper or new app identity is invented for them.

Every product's `.github/mobile-release.json` names the native recipe and required
product checks. `.github/workflows/mobile-internal-release.yml` runs credential-free
source tests and, only on explicit current-main dispatch, builds, signs, verifies
and uploads to existing **Google Play internal** or **internal TestFlight** targets.
It rechecks exact-source CI and prepared-source integrity before upload. The
controller's inventory cannot replace those checks or the product's existing
release authorization and hosted acceptance requirements.

## Observed configuration and remaining work

All eight repositories have a `mobile-internal` environment restricted to main and
zero tags. The supplied keystore store password is stored only as an encrypted
environment secret; `APPLE_TEAM_ID` is configured as a public team identifier.
The registry records **names and nonsecret identifiers only**, never values from
secret storage. A stored password does not establish that a keystore, alias, key
password or matching upload certificate is available.

PasoFi's existing Apple app/internal group and independently checked Play upload
certificate fingerprint are configured. Smart Farmer's existing Apple app/internal
group are configured. Other app/group IDs, distribution certificates, provisioning
profiles, keystore files and API/service-account keys remain unverified. The
registry computes missing input names for each platform rather than assuming that
one password supplies every signing requirement.

Each current candidate remains **BLOCKED** for internal distribution until its
required source/native checks, approved existing signing inputs, exact built
artifact, provider processing and installed-device acceptance are established.
Apple API access still needs the account owner's agreement/access step. The
pipelines do not accept that agreement, create certificates, export signing keys,
create app records or send tester invitations. Public App Review and production
Google Play tracks are outside these internal workflows.

Onesa Mobile and Smart Logistics were integrated through their normal reviewed PRs
after the review-head workflows passed. Their rows bind the resulting main commits;
exact-main native qualification and the missing signing inputs remain required.
Integration alone never dispatches a signed store release.

Smart Farmer's current row binds integration PR 89, which incorporates the pipeline
proposal and native English changes. Its updated native/helper acceptance must pass
on that combined source before distribution. The Robot local backend run records 445
passing cases and one unchanged Unix-socket test denied by the executor with EPERM.
Its first hosted backend job passed, including that mandatory test. The subsequent
observed-mirror corrections still require fresh exact-source qualification before
promotion. The registry never converts an environment limitation into a skip.

## Validation and read-only source checks

```sh
python -m unittest discover -s release -p 'test_*.py' -v
python release/check_mobile_pipelines.py --validate-contract
python release/check_mobile_pipelines.py --verify-sources
python release/check_mobile_pipelines.py --product onesa-robot
```

The first command is already included by the existing portfolio workflow. Contract
mode validates the inventory without asserting readiness. Source mode reads the
exact recorded release config, native package and Expo app identities through
bounded, read-only GitHub requests without credentials; missing/private/unavailable
source is an error, including Robot and AI. Source verification still supplies no
signing, provider or physical-device evidence.

The default command, or `--product`, exits nonzero and lists the explicit remaining
blockers. This snapshot permits only BLOCKED decisions; it has no path for granting
GO. Genuine release acceptance must use the existing independently reviewed
portfolio evidence process and the product's protected workflow. An ambiguous
upload remains unknown until the provider confirms the exact artifact/build, and
must not cause another blind upload or a guessed build-counter change.
