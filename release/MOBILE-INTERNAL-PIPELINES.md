# Mobile internal distribution inventory

`mobile-pipelines-current.json` records the eight authorized native products at
its `observedAt` timestamp of 28 November 2026. It preserves the package identities,
reviewed candidates, product-owned release entry points and protected-input names
observed then. Use the current portfolio record and exact product receipts for
later release evidence. Each repository owns its own build,
signing, upload and recovery implementation; this controller does not dispatch a
release or accept signing credentials.

`source` identifies the latest recorded review candidate or resulting merged
source. `integratedPipeline` separately records a normal merge with its explicit
permanent branch. A Robot merge to dev cannot be mistaken for a main release.
A null baseline means this snapshot records none; it does not make a claim about
historical store builds or other release infrastructure.
`reviewedSourceBaseline` retains an earlier reviewed integration or qualification
source with its explicit evidence scope. It does not imply that its checks passed
or that it was merged. PasoFi keeps its qualified application/Oracle package B
separate from the stacked Play/merchant-signing correction; Smart Farmer's parent
integration is recorded as reviewed with native acceptance still pending.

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

Onesa Mobile's baseline pipeline was normally merged in PR 49. Follow-up PR 50
adds the reviewed Play guard and its product-specific complete CocoaPods privacy
validation; the earlier main remains recorded separately. The privacy guard binds
all 19 contributing files in four locked packages, preserves declaration custody
after CocoaPods and validates even an unchanged first pods checkpoint. It changes
no app/native/dependency source or privacy declaration.

Smart Logistics normally merged both its baseline PR 65 and the Play correction
PR 66. Its earlier unsigned native run 46166183469 remains bound to main
`1afeb572cc8087839ef98a0fa68dc6a4f0972ea4`; it is not relabelled as evidence for the
later main `bfe00e8118b19f7689bf2bf585e0820f461640ec`. Robot PR 251 was normally
merged to dev with an identical tree after all applicable review-head checks passed.
These integrations do not dispatch a signed store release. Exact-main native
qualification, normal branch promotion where applicable and signing inputs remain
required.

Smart Factory PR 48 was also normally merged to protected main after all 31
applicable review-head checks passed. Its resulting tree is identical to the
reviewed CI/helper/docs candidate. The recorded review-head qualification is
separate from fresh-main/native checks; runtime, store and physical operations
were not performed by that merge.

Every Android dispatch requires a fresh observation of this app's Play Console
Publishing overview: no unrelated ready-for-review changes and no concurrent
Console/API writer. The explicit input defaults to false, and the uploader accepts
only the first GitHub run attempt. The acknowledgement is not a stored environment
input or receipt field. A later attempt requires inspecting the previous outcome
and a new Console observation before a new dispatch. This addresses Google's
[documented Console/API commit behavior](https://developers.google.com/android-publisher/concurrency-considerations).

Smart Farmer's current row binds stacked PR 91 on integration PR 89, which combines
the pipeline proposal, English native UI and concurrent product work. The complete
locked privacy aggregation correction includes an actual post-pods archive check.
The parent's existing iOS invoice job failed in run 46166133787; diagnosis and
other matrix work remain unresolved. The new exact-head native run is pending.
Their reviewed source identities do not imply native acceptance, and the failed
invoice gate is not skipped or relabelled successful.
The existing `ios (invoice)` suite is explicitly included in the final release
contract and must be included in manual exact-main native qualification.

A separate [invoice-driver follow-up](https://github.com/DruHustle/smart-farmer/compare/integrate/all-farmer-prs-20261128...fix/ios-invoice-visible-navigation-20261128)
is published at `47d9b0729abd7e8a4833c6cc0b403c34fa0dfb6e`, with independent
review and 73 passing local Python harness tests. It preserves full visibility and
actual taps, and its invoice-only selector is restricted to manual dispatch with
conflicting Onesa diagnostics rejected before native work. It is not integrated
and has no executed invoice pass; the canonical helper source stays at PR 91
`c51eb675b93c6705548fc708eaf5576301d3fe5b`, with the full six-suite requirement.

AI's current candidate `ed796d442343578233d97aa3d256df00d2209b9d` corrects only
generator-owned schema documentation. Earlier backend and Android successes remain
bound to `865a841ee74f28720326cbfa749a6c42283da479`; new-head checks are pending.
The three exact-source native contract files were re-read and remain unchanged.

Robot's local backend run recorded 445 passing cases and one unchanged Unix-socket
test denied by the executor with EPERM. Its exact final review head then passed all
12 applicable hosted checks, including the mandatory backend test, cross-browser
frontend journeys and Android/iOS acceptance; the two store jobs were correctly
skipped. The observed Ubuntu mirror fixes remain limited to the exact hosts seen
on those runners. The registry never converts an environment limitation into a skip.

PasoFi's optional iOS release selection is blank by default. The only reviewed
merchant is `merchant.com.onesa.pasofi` under the existing Apple team; the helper
binds its known entitlement file to the profile, build context, receipt and actual
exported app. The native/backend sources and qualified package B remain unchanged.
This code does not enable backend wallets, create certificates or establish device
wallet acceptance. The required matching profile and merchant processing setup
remain outstanding.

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

## Controller verification status

The combined controller suite passed 57 local tests on 28 November 2026. On
that date, [hosted run 46166466650](https://github.com/DruHustle/onesa-local-ci/actions/runs/46166466650)
for registry commit `c576a3cc88e0d8bf1f6cb03259080492752d96d6` stopped before any
runner step began. GitHub's annotation reported either failed recent account
payments or a spending limit requiring account review; it did not identify a code
test failure or prove which account condition applies. The historical run predates this reconciliation. Compare the candidate with the
fresh hosted matrix before adopting it.
