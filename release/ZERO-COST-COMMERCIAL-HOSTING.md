# Zero-additional-spend commercial hosting gate — 21 November 2026

**Current decision: NO-GO for commercial web service on the connected Vercel Hobby team.** This document records independently read service-plan metadata, not a completed production migration. No upgrade, purchase, production DNS cutover or application deployment was performed.

## Evidence and commercial constraint

- Connected Vercel team: `DruHustle's projects` (`druhustles-projects`), **plan: `hobby`**, retrieved using the authenticated Vercel deployment context on **2026-11-21**. Its project inventory includes the Onesa web projects below. The connector exposes the team plan but does not certify commercial-use entitlement for a special exception.
- Current Vercel terms, effective 2026-10-19: Hobby is restricted to **personal or non-commercial** use. See [Vercel Terms of Service, §4](https://vercel.com/legal/terms) and [Vercel fair-use commercial guidance](https://vercel.com/docs/limits/fair-use-guidelines).
- Onesa UG's authorized new spend is **€0**. **Do not** upgrade to a paid Vercel plan, create a billed origin or silently permit overages. Existing deployments being READY or GitHub source CI passing does not resolve the provider-license restriction.

## Release inventory now protected by the code gate

| Current Vercel project | Release product in `portfolio-gates-current.json` | Candidate production hostname |
|---|---|---|
| onesa-company-portal | company-portal | portal.onesa.eu |
| smart-farmer | smart-farmer | farmer.onesa.eu |
| pasofi | pasofi | pasofi.mobile.onesa.eu |
| onesa-docs | documents-public | docs.onesa.eu |
| onesa-drone | onesa-drone | drone.onesa.eu |
| onesa-ai-platform | onesa-ai-platform | platform.onesa.eu |
| onesa-robot | onesa-robot | robot.onesa.eu |
| onesa-mobile | onesa-mobile | mobile.onesa.eu |
| smart-logistics | smart-logistics | logistics.onesa.eu |
| smart-factory | smart-factory | factory.onesa.eu |
| onesa-security | onesa-security | security.onesa.eu |

These are candidate business-service names and current Vercel project associations. Domain routing and authenticated end-to-end operation require independent readback. Onesa Identity and Internal Documents use separate Auth0/Oracle/Cloudflare systems and **are not placed on this particular Vercel Hobby block**; their own production acceptance remains NO-GO.

## No-cost migration candidates — not yet qualified

1. **Static first:** Cloudflare Workers static assets or Cloudflare Pages can serve approved static bundles without Vercel. The `onesa-public-docs-shadow` Pages project exists but had **no deployment** when inspected on 2026-11-21. Deploy the exact approved public bundle to a shadow hostname, verify byte-for-byte provenance, then qualify `docs.onesa.eu` before altering DNS. Never expose Internal Documents.
2. **Existing dynamic services:** Retain server-side APIs and state on the single approved Oracle ARM64 VM only if real CPU/RAM/disk headroom, secure ingress and recovery evidence permit. Avoid pretending one VM is highly available.
3. **Other web frontends:** Evaluate static export or Cloudflare Workers compatibility **individually**; Next.js SSR, sessions, image and edge dependencies may require redesign. Do not redirect an unqualified hostname merely because an edge worker responds.
4. **Limits:** Cloudflare Workers Free currently documents **100,000 Worker invocations/day, 10 ms CPU per invocation and 128 MB memory**. Static Asset requests can be free and unlimited when they bypass the Worker script; see [Workers limits](https://developers.cloudflare.com/workers/platform/limits/) and [Static Assets billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/). Confirm plan, commercial terms, effective quota and overage handling before migration.

## Mandatory removal criteria, per product

To remove a product from `VERCEL_HOBBY_WEB_PRODUCTS` in `release/check_portfolio.py`, submit a separately reviewed PR with actual evidence of:

- Provider terms allowing Onesa's commercial use without additional charges or automatic upgrades, and real free-tier remaining quotas.
- Canonical hostname actually routed to the newly qualified non-Hobby production origin, with validated DNS/TLS, redirects, paths, authenticated callbacks and logout.
- Exact source commit and deployed revision, independent live service readiness, data security, customer/administrator E2E workflows, monitoring and incident notification.
- Performance and load fit, resource isolation, backup/restore, rollback plan, and (where applicable) payment, RADIUS and native app compatibility.
- Prior provider deployment retained for an authorized, terms-compliant rollback only; do not silently continue commercial service on Hobby.

The release validator intentionally fails a `GO` web row for the blocked products **even if other CI/test fields are filled**. All existing `NO-GO` records remain unchanged. Passing this validator is not proof of provider or hardware acceptance; it enforces a minimum safety gate.
