---
name: jboss-eap-7-to-8
description: Migrates JBoss EAP 7.x applications to JBoss EAP 8.0. Use when
  upgrading a JBoss Enterprise Application Platform project from version 7 to 8.
license: Apache-2.0
metadata:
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

## Knowledge flow between stages

Each stage is contractually bound to consume the previous stage's knowledge:

| handoff | producer | consumer | carrier |
|---------|----------|----------|---------|
| findings → plan | planning scan | plan change-sets | `docs/plan.md` |
| plan → execute | planning | execute | Change-sets (authoritative), Open Questions (frozen), Notes, **Behavioral risks**, **Verification** |
| execute → verify | execute | verify | execution-log statuses (`runtime-only, carried to verify stage`, `applied, runtime verification pending`), `docs/review.md` Known gaps + Review focus |
| any stage → skill | phase agents | orchestrator | `references/gap-ledger.md` |
| execute evidence → maps | execute runs | orchestrator | verified answers folded into `references/*-map.md` |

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

The full planning procedure this section belongs to — project inventory,
map-coverage scan, unmapped-artifact review, transitive dependency analysis,
behavioral risk review, verification strategy, change-set ordering, and the
`docs/plan.md` template — is defined in `modules/planning.md`.

This step belongs to **planning only** — run it once `docs/plan.md` has
been written, never during the execute or verify stages.

While building the plan you identified which of this skill's migration
items (phase modules and reference mapping rows) apply to the application's
code. Every applicable item is a **finding**: the exact change needed, in
the exact file, with its phase. Report them to the MTA Hub so they appear
as first-class issues in the application's Issues view — alongside the
static-analysis findings the plan was grounded in. Findings are one
object per (**mapping row, affected file**) pair: multiple constructs in the
same file covered by the same row merge into a single finding with a
representative `codeSnip`, and rows duplicated across maps (the same change
described in dependency-map and pattern-map) report **once** under the
canonical slug from `references/rule-slugs.md`.

1. Collect the findings into a JSON file at `/tmp/eap-findings.json` — a
   list of objects, one per (mapping row, affected file) pair:
   ```json
   [
     {
       "rule": "javax-to-jakarta-namespace",
       "name": "javax.servlet imports",
       "description": "EAP 8 upgrades to Jakarta EE 10; all javax.* EE imports must become jakarta.*.",
       "file": "src/main/java/com/example/web/ExampleServlet.java",
       "line": 3,
       "codeSnip": "import javax.servlet.http.HttpServlet;\nimport javax.servlet.http.HttpServletRequest;",
       "message": "EAP 8 (Jakarta EE 10) removed the javax.servlet API: replace the javax.servlet.* imports with jakarta.servlet.*.",
       "category": "mandatory",
       "effort": 3,
       "phase": "code"
     }
   ]
   ```
   Field rules:
   - `rule` (mandatory) — MUST come from the canonical registry in
     `references/rule-slugs.md` (e.g. `javax-to-jakarta-namespace`,
     `jboss-eap-bom-rename`, `log4j1-removal`). Never invent a variant of
     an existing slug — the Hub groups incidents by `rule`. If a map row
     has no registry entry, derive one per the registry's scheme and add
     it there in the same run.
   - `file` (mandatory) — the affected file, relative to the repository
     root. If `/tmp/konveyor/hub-report/app-path` exists, prefix every
     path with it (`<app-path>/<relative path>`) — the Hub record is
     authoritative for the application's location in the checkout.
   - `line` — the 1-based line of the **primary affected construct** (the
     deepest affected line, e.g. the `<artifactId>`, not the enclosing
     `<dependency>`). Include it whenever you know it.
   - `codeSnip` — a verbatim excerpt (a few lines) of the offending
     source code or configuration **as it exists today**, copied exactly
     from the file. This is what the Issues view shows under the
     finding, mirroring the static analyzer's code snippets — do not
     paraphrase, summarize, or include the fixed version. It may include
     minimal enclosing context (e.g. the opening `<dependency>` tag)
     starting **at most 3 lines above** the `line` anchor.
   - For rows with **no static footprint** (project-level behavioral rows
     such as lazy module loading or CDI discovery defaults that apply to
     synthesized archives), anchor `file` at the module build file
     (`pom.xml`) with `line: 1` and **omit** `codeSnip`; state the
     project-level scope explicitly in `message`.
   - `message` — the file-specific reason and required change, in the
     static-analysis message style: state **why** EAP 8 forces the
     change (grounded in the phase module or mapping row) and **what**
     to change. One sentence is enough.
   - `description` — the rule-level reason, shared by all incidents of
     this rule: why EAP 8 / Jakarta EE 10 requires this migration item.
   - `category` — `mandatory` for breaking-change items (the default),
     `potential` for advisory ones.
   - `phase` — the skill phase the item belongs to (`build-system`,
     `code`, `config`, `testing`, `additional`, `cleanup`).
   - `name`, `effort` — fill from the plan; use the 1–5 effort rubric in
     `modules/planning.md` (step 8); do not invent values you
     did not determine while planning.
2. ALWAYS run the deterministic reporter once the findings file exists —
   do **not** decide yourself whether Hub reporting applies (the token
   file's presence is the decision, and the model has historically gotten
   that wrong). The script makes the decision and no-ops safely (exit 0)
   when the run is not provisioned for reporting or when there are no
   findings:
   ```bash
   python3 /usr/local/bin/eap-hub-report.py --findings /tmp/eap-findings.json
   ```
   It reads the Hub URL, application ID and bearer token from
   `/tmp/konveyor/hub-report/` (provisioned by this image's entrypoint).
   With zero findings, still write the file (as `[]`) and run the
   reporter — it prints "no planning findings" and exits 0.
3. Record the outcome in `docs/plan.md` (a `## Hub reporting` section)
   and the handoff, verbatim from the script's output:
   - `reported to the MTA Hub as analysis <id>` (when it printed the JSON
     with an `analysis_id`), or
   - `hub reporting skipped: <the script's line>` (no token / no findings), or
   - `hub reporting skipped: reporter script not found at /usr/local/bin/eap-hub-report.py`
     (script absent — the run is not provisioned for Hub reporting; keep the
     findings file and carry the findings in `docs/plan.md`).
4. If the POST fails, report the error in the plan and continue — the
   git-committed plan still carries the findings.

Never hand-write the analysis manifest YAML — the reporter owns the
format.
