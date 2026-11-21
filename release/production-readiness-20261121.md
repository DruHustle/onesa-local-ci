# Onesa UG — 21 November 2026 Production Qualification Snapshot

**Verdict: PORTFOLIO NO-GO.** This is an evidence-backed **interim** audit, not a complete implementation or a declaration that Onesa systems are production-ready. All 29 web/iOS/Android release entries in `release/portfolio-gates-current.json` remain **NO-GO**. The user's acceptance target is 30 November 2026.

## Scope and audit boundary

Source repositories: `DruHustle/pasofi`, `onesa-identity`, `onesa-documents`, `onesa-portal`, `smart-farmer`, `smart-logistics`, `smart-factory`, `onesa-mobile`, `onesa-ai-platform`, `onesa-drone`, `onesa-robot`, `onesa-local-ci`, and `onesa-security`. The existing protected `it-infrastructure.onesa.eu` is a Cloudflare Worker and is **not presumed to be a fourteenth repository**.

Read-only source, main-branch CI, selected Vercel deployment, Cloudflare account/Worker, and Stripe sandbox metadata inspections plus limited code/test commits were performed from authenticated integrations. **No Oracle host shell/Portainer session, live Auth0 control-plane console, physical MikroTik router, actual customer payment, physical iOS/Android device, or protected production account journey was accessible/commissioned for this snapshot.** Accordingly, those evidence categories are **NOT TESTED**. The source CI for the latest observed main revisions on these repositories was reported successful, but no CI outcome has been promoted to customer/hardware production acceptance.

## Per-repository release scorecard

| Repo / system | Verified limited evidence | Key missing acceptance | Decision |
|---|---|---|---|
| PasoFi (`pasofi`) | Main CI sampled; Cloudflare DNS and Stripe **test-only** connected context inspected | Live merchant charges/refunds, entitlement durability, RADIUS, routers, guest-device Internet, complete reconciliation | **NO-GO** |
| Onesa Identity | Main CI sampled; Auth0 custom-domain and Onesa Account tunnel DNS checked | End-to-end Auth0 signup, MFA, recovery, SSO callbacks, central grants, revocation in active web/native sessions | **NO-GO** |
| Onesa Documents | Main CI sampled | Public and internal docs live ACL/search/download/Safari and admin acceptance | **NO-GO** |
| Onesa Portal | Main CI sampled; dashboard draft PR [#445](https://github.com/DruHustle/onesa-portal/pull/445), exact-head Worker unit checks passed | Production SSO, admin authorization, end-to-end products, content/CMS, rollout and health | **NO-GO** |
| Smart Farmer | Source CI five jobs passed on PR [#55](https://github.com/DruHustle/smart-farmer/pull/55); Android Onesa native job passed | Native iOS farm Forum and iPad login failed in [run 44905808303](https://github.com/DruHustle/smart-farmer/actions/runs/44905808303); field-device workflows and store release | **NO-GO** |
| Smart Logistics | Main CI sampled | Shipment creation/dispatch/POD, retries, tenant isolation, mobile release and production auth | **NO-GO** |
| Smart Factory | Main CI sampled | Real Node-RED/Edge Agent/MQTT ingestion, queued recovery, incident workflow, site rights and offline mobile | **NO-GO** |
| Onesa Mobile | Main CI sampled | Satellite-to-phone provider contract and sandbox, real provisioning, native callback and approved store distribution | **NO-GO** |
| AI Platform | Main CI sampled; browser speech draft [#355](https://github.com/DruHustle/onesa-ai-platform/pull/355) source frontend lint/typecheck/build passed | Real inference and history, production STT/TTS, audible speech, realtime voice, authenticated Work/agent tools, native use | **NO-GO** |
| Onesa Drone | Main CI sampled | Hardware commissioning, physical controlled missions, safe loss-of-link/abort, native release and operator signoff | **NO-GO** |
| Onesa Robot | Main CI sampled | Physical safety commissioning, supervised actuation, abort/E-stop, recovery, native release and operator signoff | **NO-GO** |
| Onesa Local CI | Current 29-entry all-NO-GO release gate and public GitHub-hosted checks present | Verified private Mac local runner, exact-trusted ARM64 job receipt, release-gate acceptance and rollback exercises | **NO-GO** |
| Onesa Security | Main CI sampled | Tenant isolation, live Auth0/RLS, detection/response permissions, collectors and full incident recovery | **NO-GO** |

Status labels denote production readiness, **not** whether a repository builds or has tests.

## Existing IT Infrastructure Dashboard — independent operational NO-GO

- The deployed Cloudflare Worker `onesa-it-infrastructure` is protected by an existing Cloudflare Access application. The source was read from Cloudflare. Its external service checks were HTTP-only and marked any 2xx response operational; this does **not** demonstrate application or database health. Its Worker cron schedules were empty.
- Portal draft [#445](https://github.com/DruHustle/onesa-portal/pull/445) versions that exact existing Worker, changes the dashboard's HTTP-only 2xx/3xx/401/403 checks to **unverified/UNKNOWN**, removes the obsolete Render console tile, and tests missing, redirected and failed endpoints. Worker-specific CI run [44906515572](https://github.com/DruHustle/onesa-portal/actions/runs/44906515572) **passed**.
- This correction was **not deployed** to the live Worker. Real Oracle CPU/RAM/disk/container metrics, SQL health, health-check retention, on-VM collector state, off-VM scheduled checks, alert delivery, incident acknowledgment, evidence of restore and recovery, and operator session revocation are **NOT TESTED**.
- Cloudflare's existing tunnel reported healthy connectors; tunnel reachability does **not** imply API, database or paying-customer functionality.
- The single ARM64 Oracle VM (requested 2 OCPU / 12 GB) remains a single failure domain. Its **actual** resources/quotas and running services were not independently measured in this snapshot.

## Tracked code changes and regressions

1. [Smart Farmer PR #55](https://github.com/DruHustle/smart-farmer/pull/55): fixed bulk-versus-characterized username retry classification with strict pre-submit guard and regression tests (commits `cf8e8fc`, `51453d2`); exact-head source CI green, native acceptance red. Distinct defects tracked as [#57](https://github.com/DruHustle/smart-farmer/issues/57) iPhone offline Forum and [#58](https://github.com/DruHustle/smart-farmer/issues/58) iPad username assertion.
2. [Portal PR #445](https://github.com/DruHustle/onesa-portal/pull/445): fail-closed dashboard HTTP checks, new unit tests and pinned, free-policy-guarded CI, latest patch `63233a0`. Worker-specific and hygiene CI green; full Portal verify run in progress when sampled.
3. [AI Platform PR #355](https://github.com/DruHustle/onesa-ai-platform/pull/355): opt-in browser speech input/output draft, source changes/Playwright mocks; React hook lint fix `c016743`, regression fixture `7bbb8ff`. Frontend CI passed, browser and TLS acceptance were still in progress when sampled. **Browser API speech and mock browser fixtures are not proof of native speech, offline speech, or true realtime voice.**

All three changes are **draft or unmerged**, and none were deployed. No new paid services, actual merchant payments, router configuration changes, or physical actuation were executed.

## Hard financial/compliance gate

Commercial products on Vercel's connected **Hobby** plan cannot be treated as qualified commercial hosting absent proof of appropriate permitted terms. **Do not** buy a Pro plan: the spending cap is **€0**. Verify the commercial-use terms and capacity of an already authorized no-cost production alternative, including Cloudflare or the already available Oracle origin. No Onesa production service is assumed to run on Render. No automatic upgrade/overage charge permitted.

## Priority blockers and proof required for GO

| Severity | Blocker | Required proof |
|---|---|---|
| P0/P1 | Identity, account registration/MFA, product authorization and revocation not end-to-end qualified | Live Auth0↔Identity↔each product customer/administrator journey, native callbacks, active-session revocation, secure logs |
| P0 | PasoFi verified payment not proven to produce the purchased Internet session | Real authorized site × router × plan × payment × device, merchant confirmation, idempotency, RADIUS session/accounting and expiry; reconciliation |
| P0/P1 | Infrastructure has one failure domain and no proven independent alert delivery | Origin-authenticated metrics, independent external checker, offline-VM fault evidence on staging, delivered notification, acknowledged/cleared incident and restored backups |
| P1 | Smart Farmer native iPhone/iPad failed acceptance | Root-cause corrections and complete green exact-head native matrix; do not bypass OS security controls |
| P1 | AI browser voice is not production-qualified STT/TTS/realtime | Real recorded English/German STT, audible TTS, latency/resources, privacy review, native devices and separately qualified realtime |
| P1 | Hosting free-tier business terms remain unqualified | Written plan/terms checks, compliant zero-spend production routing without breaking Auth0 or payments |
| P1 | Oracle production capacity, storage/restore, deployments and Portainer are unverified | Read-only measurements, protected live monitoring, restore verification, rollback, clear source revisions and resource limits |

**Do not declare portfolio GO until all release-blocking failures are genuinely resolved.** Update the canonical JSON gate only on validated release-candidate evidence. False PASS, untested devices, restored data, commercial charges, Auth0 flow, or external outage delivery must never be fabricated.

## Subsequent verified implementation evidence — 21 November 2026

- **Identity host:** The public, unauthenticated Identity readiness endpoint at `account.onesa.eu/readyz` returned the expected structured readiness response from the independent GitHub-hosted probe on 2026-11-21 13:42:48 UTC ([run](https://github.com/DruHustle/onesa-portal/actions/runs/44910197532)). This replaces the earlier **unverified stale 503 observation**. It remains only origin readiness, not Auth0 browser sign-in/MFA or product grants.
- **Cloudflare dashboard:** Worker `onesa-it-infrastructure` now runs the reviewed source deployment version `59eb64be-d480-4280-b693-58361d855cdc` after exact-source readback. HTTP 200/redirect/auth-only checks are labeled unverified instead of falsely green; an obsolete Render console was removed. Cloudflare Access was tightened to require only the dedicated `https://onesa.eu/claims/infrastructure_admin=approved` claim. No claim of actual Oracle CPU/RAM/DB metrics, authenticated browser acceptance or full monitoring GO.
- **External alerting:** Existing enabled Cloudflare tunnel-health email policy was located. Cloudflare accepted an API test notification; the recipient's inbox receipt and simulated complete Oracle outage have **not** been confirmed. Source-controlled GitHub-hosted uptime checks are under [Portal PR #446](https://github.com/DruHustle/onesa-portal/pull/446), and an authenticated live probe succeeded. Scheduled checks and delivered outage alerts remain unqualified.
- **AI browser speech:** [PR #355](https://github.com/DruHustle/onesa-ai-platform/pull/355) was reviewed and merged to development after complete exact-head browser/security/compilation checks. Its opt-in browser WebSpeech controls are not proof of microphone accuracy, real audible playback on physical devices, native apps, offline STT or realtime voice.
- **Public Documents:** [PR #52](https://github.com/DruHustle/onesa-documents/pull/52) merged to main after static-export and existing Documents CI passed. The static public bundle now has checksum and Cloudflare Free file/size checks. Cloudflare GitHub Pages installation returned an internal error while attempting a nonproduction shadow project; no DNS, customer domain or private Docs changes were made.
- **Farmer:** Existing exact-head source unit checks passed; final native simulator matrices and real signed device/store acceptance still have open failures/verification. Keep iOS and Android **NO-GO** until passing complete acceptance.

No product's GO status was changed based on any of these partial observations.
