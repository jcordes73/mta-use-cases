---
name: jboss-eap-7-to-8
description: Migrates JBoss EAP 7.x applications to JBoss EAP 8.0. Use when
  upgrading a JBoss Enterprise Application Platform project from version 7 to 8.
license: Apache-2.0
metadata:
  version: 2.0.0
  source: jboss-eap-7
  target: jboss-eap-8
  language: java
  build_tool: "maven: mvn compile"
  guide_url:
    - https://docs.redhat.com/en/documentation/red_hat_jboss_enterprise_application_platform/8.0/html-single/migration_guide/index
    - https://developers.redhat.com/articles/2022/12/15/how-migrate-apps-jboss-eap-7x-jboss-eap-8-beta
    - https://www.dbi-services.com/blog/from-jboss-eap-7-to-8-what-really-changed/
  generated_by: migration-skills-generator
  generated_at: 2026-06-12T00:00:00Z
  updated_at: 2026-12-10T00:00:00Z
---

# JBoss EAP 7 to 8 Migration

**Prerequisite:** Upgrade to JBoss EAP 7.4 (latest patch) before migrating to EAP 8.0. If running EAP 6 or earlier, you must first migrate to EAP 7.4.

**Prerequisite:** Migrate from PicketBox legacy security to the Elytron security subsystem before upgrading. PicketBox and PicketLink are fully removed in EAP 8.

**Prerequisite:** Ensure JDK 11 minimum (JDK 17 recommended). JDK 8 is no longer supported.

JBoss EAP 8.0 upgrades from Jakarta EE 8 to Jakarta EE 10, making the `javax.*` → `jakarta.*` namespace migration the single largest change. Additional breaking changes include: removal of PicketBox/PicketLink legacy security (replaced by Elytron), Hibernate ORM 5→6 and Hibernate Search 5→6 upgrades, removal of Log4j v1 APIs, removal of Jolokia/Prometheus monitoring, CDI 4.0 bean discovery default change, Maven BOM renames, 25+ JBoss spec artifact coordinate renames, Servlet 6.0/Faces 4.0/JAXB 4.0 API removals, JAXB implementation package relocation, RESTEasy 6.2 provider/interceptor changes, EJB client remote port/connector changes, HornetQ→ActiveMQ Artemis messaging migration, mod_cluster/Undertow/EJB subsystem configuration updates, XML descriptor namespace updates, and Galleon-based provisioning. This skill covers 225 migration items across dependency (58), API (71), configuration (29), and pattern (67) changes.

## Phases

Execute in order. After each phase, run the validation gate (see "Validation gate" below) and stop if it fails.

1. **Build system** — Update Maven BOMs (`jboss-eap-jakartaee8` → `jboss-eap-ee`), replace 25+ JBoss spec artifact coordinates with Jakarta equivalents, replace `javax.*` dependency coordinates, remove Log4j v1/PicketBox/PicketLink/RESTEasy legacy providers, upgrade Hibernate/Jackson, add HornetQ→Artemis dependencies. Module: `modules/build-system.md`, Reference: `references/dependency-map.md`

2. **Code** — Migrate all `javax.*` EE imports to `jakarta.*`, apply Servlet 6.0/Faces 4.0/CDI 4.0/EJB API removals, relocate JAXB impl packages (`com.sun.xml.bind` → `org.glassfish.jaxb.runtime`), migrate RESTEasy interceptors/SPI exceptions to Jakarta REST, update JBoss Logging annotations, WS-Security packages, Jackson annotations, EJB client/JNDI naming. Module: `modules/code.md`, References: `references/api-map.md`, `references/pattern-map.md`

3. **Config** — Update server configuration (`standalone.xml`): remove legacy security subsystem, migrate to Elytron (including HTTPS/HTTP-invoker), update Undertow/mod_cluster/EJB subsystem/messaging configs, update CDI `beans.xml` discovery mode, update XML descriptor namespaces, update EJB client properties, rename `META-INF/services` files. Module: `modules/config.md`, Reference: `references/config-map.md`

4. **Testing** — Verify Jakarta EE namespace changes in test code, update mock/test configurations for Elytron, validate CDI bean discovery, test Servlet 6.0 deprecated method replacements, verify RESTEasy `@Produces` annotations. Module: `modules/testing.md`

5. **Additional** — Server provisioning (Galleon/`eap-maven-plugin`), OpenShift deployment changes, monitoring migration (Jolokia/Prometheus → `/metrics`), Hibernate ORM/Search 6 migration, messaging data migration (HornetQ→Artemis), OIDC adapter migration, vault→credential-store. Module: `modules/additional.md`

6. **Cleanup** — Remove old `javax.*` EE imports, verify no legacy security references, validate deployment descriptors. Module: `modules/cleanup.md`

Multi-module applications (Maven reactors, shared parent POMs, shared
library modules) follow the runbook in `modules/multi-module.md` —
topological migration order, per-module change-sets, gate strategy, and
shared-module ownership.

## How to use

Start with the **planning phase** (`modules/planning.md`) — it produces `docs/plan.md`
and reports findings to the MTA Hub before any code changes. Planning is read-only.

Then run the **execute phase** (`modules/execute.md`) — it applies the plan's
change-sets in order, self-reviews the diff, and runs the validation gate per
change-set, recording everything in an execution log and a reviewer-facing
code-review report (`docs/review.md`) appended alongside `docs/plan.md`.

Finally, run the **verify stage** (`modules/verify.md`) when a provisioned
EAP 8 server is available — it consumes the execution artifacts and closes
the runtime-validation items they carry forward. (Hub reporting stays at
plan stage only; see below.)

**Deterministic tooling** (when present in this directory):

- `scripts/eap-scan.py` — the planning map-coverage scan as data
  (`scripts/scan-patterns.json`); run it first during planning, then
  review/extend its output (see `modules/planning.md`).
- `scripts/run-tests.py` — regression gate for the scanner over
  `testdata/`; run it after any change to the scan patterns, maps, or
  slug registry.
- `/usr/local/bin/eap-hub-report.py` — the MTA Hub reporter (provisioned
  by the run image; planning calls it, never execute/verify).

## Knowledge flow between stages

Each stage is contractually bound to consume the previous stage's knowledge:

| handoff | producer | consumer | carrier |
|---------|----------|----------|---------|
| findings → plan | planning scan | plan change-sets | `docs/plan.md` |
| plan → execute | planning | execute | Change-sets (authoritative), Open Questions (frozen), Notes, **Behavioral risks**, **Hygiene recommendations (non-blocking, owner-opt-in)**, **Verification** |
| execute → verify | execute | verify | execution-log statuses (`runtime-only, carried to verify stage`, `applied, runtime verification pending`), `docs/review.md` Known gaps + Review focus |
| verify → orchestrator | verify | orchestrator | `## Verification results` table + **readiness-gate verdict per app** (`ready` / `ready pending OQ-n` / `not ready`, verify.md §5) → gap-ledger updates + `docs/review-index.md` readiness column |
| any stage → skill | phase agents | orchestrator | `references/gap-ledger.md` |
| execute evidence → maps | execute runs | orchestrator | verified answers folded into `references/*-map.md` |
| plan hygiene section → owner | planning | project owner | `references/modernization-practices.md` (non-blocking recommendations; each executed hygiene edit is its own listed change-set item) |

A stage that cannot name what it consumed from the previous stage's
artifacts is not done: e.g. an execute run whose execution log doesn't
account for every item of the plan's Verification section, or a verify run
that doesn't reconcile every `carried to verify stage` status.

## Gap ledger

Gaps discovered during any run — constructs no map row covers, rules that
proved ambiguous, plan-quality patterns that recur — are **first-class
skill input**. Phase agents report them in their run replies; the
orchestrator triages them into `references/gap-ledger.md` (`open` →
`folded` when the fix lands, or `verify-stage`/`environment` when the
blocker isn't a skill defect). The ledger is the backlog for skill
improvements and the handoff to the verify stage; do not let gap
knowledge live only in per-run logs.

While executing a phase, load that phase's module. Each module references
mapping tables in `references/` — apply every row in the relevant table to the
codebase. Use the before/after examples as guides for each transformation.

## Change discipline (applies to every phase)

Make the **minimal diff each migration item requires** — nothing more:

- Touch only files and constructs a migration item (phase module or mapping row) names. Existing working code, configuration, and — especially — **third-party dependencies in `pom.xml` are frozen** unless an item explicitly names them (details in `modules/build-system.md`).
- No opportunistic improvements: no version bumps, refactors, reformatting, comment removals, or dependency upgrades "while you're in the file".
- If a fix seems to require a change no migration item covers, record it in `docs/plan.md` of the current project under Notes instead of applying it.

## Validation gate

After completing each phase, run the gate appropriate to the project type
(defined in `modules/planning.md`):

- **Application or mixed repo** (has `pom.xml` or `build.gradle`):
  1. Detect the build tool (check metadata `build_tool` field above, or detect from project files: `pom.xml` → `mvn compile`, `build.gradle` → `gradle build`)
  2. Run the build
  3. If it fails, fix the issue before proceeding
  4. If you cannot fix it, stop and report to the user
- **Configuration-only repo** (no build tool):
  1. Validate every modified XML file (`xmllint --noout`, or schema-aware validation where a schema exists)
  2. Batch-validate rewritten CLI scripts (`jboss-cli.sh --file=<script>` against a migrated EAP 8 server, or a dry-run)
  3. If validation fails, fix the issue before proceeding; if you cannot fix it, stop and report to the user

Each phase module's "Build gate" section lists phase-specific checks — run those after the gate above.

## Report planning findings to the MTA Hub (plan stage only)

Planning reports its findings to the MTA Hub so they appear as first-class
issues in the application's Issues view — alongside the static-analysis
findings the plan was grounded in. The full procedure (findings file schema,
field rules, the deterministic reporter invocation, and the outcome
recording) is defined in `modules/planning.md` under **"Report planning
findings to the MTA Hub"** — read it there when running planning; execute
and verify stages never touch it. Never hand-write the analysis manifest
YAML — the reporter owns the format.
