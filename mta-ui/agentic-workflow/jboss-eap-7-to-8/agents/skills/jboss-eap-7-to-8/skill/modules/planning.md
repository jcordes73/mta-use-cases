# Phase: Planning (runs before Phase 1 — Build System)

Produce `docs/plan.md` at the **application's root directory** (the app dir when the
checkout is a multi-application workspace; the repo root for single-application or
configuration-only checkouts) and, when provisioned,
report findings to the MTA Hub. Planning is **read-only**: no source, configuration,
or POM changes are made during this phase. The findings JSON schema is owned by the
Hub reporter and must not be extended — planning-only metadata (open questions,
blast radius, change-set ordering) belongs in `docs/plan.md`.

## Inputs

- All phase modules in `modules/` and mapping tables in `references/`
- The repository checkout: every POM in the module hierarchy, all sources, all
  resources, deployment descriptors, and configuration
- Build tool, detected from project files (`pom.xml` → Maven, `build.gradle` → Gradle)

**Project type — determine this first; it shapes the whole plan:**

- **Application repo** — has a Maven/Gradle build and application sources. All phases
  apply; the validation gate is `mvn compile` / `gradle build`.
- **Configuration-only repo** — server configuration, CLI scripts, and provisioning
  assets with no build tool (`standalone.xml`, `*.cli`, Dockerfiles; no `pom.xml` or
  `build.gradle`). Build-system and Code phases are recorded as **N/A**; Config and
  Additional are the core; the validation gate is XML/CLI validation (see
  "Validation gate" in `SKILL.md`).
- **Mixed repo** — application code plus shipped server configuration/CLI assets. All
  phases apply; both gate styles run where the touched files demand them.
- **Documentation-only repo** — prose (READMEs, guides, HTML docs) with no build
  tool and no server assets. Build-system/Code/Config phases are **N/A**; the
  Additional phase's *Documentation updates* section is the core; the gate is the
  documentation consistency check (no statement contradicting the migration target).

**Precedence:** an application repo that *also* ships CLI scripts or server-config
assets remains **application** type — apply the CLI/descriptor scan additions for
those assets (and the configuration-only validation additions at the gate), but keep
the application's phases and gate. The `mixed` label is for workspaces whose primary
content is configuration/provisioning, or that contain separate application and
configuration trees.

**Findings in shared parent POMs** are emitted into **each** application's findings
file — the Hub shows them in every affected application's Issues view — with the
shared-parent blast-radius note in the finding's `message`.

## Procedure

### 1. Inventory the project

- **Module hierarchy:** list every POM in the tree and the parent chain. Flag any POM
  shared with sibling projects (a shared parent or repo-root aggregate) as a
  **blast-radius** item in the plan's Notes — a finding there mutates more than this
  application. For multi-module applications (a reactor with library/web/ear
  sub-modules), also record the inter-module dependency direction and follow the
  runbook in `modules/multi-module.md` (migration order, per-module change-sets,
  gate strategy).
- **Inverted blast radius (configuration-only repos):** one server configuration or
  CLI script typically serves many applications; record in the plan's Notes which
  applications consume the configuration — every config finding affects all of them.
- **File inventory:** Java sources, test sources, `META-INF/services/*`, deployment
  descriptors (`web.xml`, `ejb-jar.xml`, `persistence.xml`, `beans.xml`,
  `jboss-web.xml`, `*-jms.xml`, JAXB binding files, `jboss-ejb-client.properties`,
  `wildfly-config.xml`), server configs if present, **management CLI artifacts
  (`*.cli`, scripts invoking `jboss-cli.sh`/`jboss-cli.bat`, `embed-server` blocks,
  and `RUN`/script lines in Dockerfiles or OpenShift assets)**, OpenShift/Docker assets.
- **Toolchain:** record the JDK the build actually runs with. Prerequisite is JDK 11
  minimum, JDK 17 recommended.
- **Effective compiler level (mandatory, every application plan):** resolve the
  *effective* `maven.compiler.source`/`target`/`release` through the full parent
  chain (`mvn help:evaluate -Dexpression=maven.compiler.source` per module, or read
  the POM chain) and record the observed values. Inherited values count: a frozen
  `jboss-parent:37` pins `-source/-target 8` even when the module POM says nothing.
  Any effective level below 11 emits a `compiler-release-update` finding — this
  check is not skippable when the property is absent from the module POM.

### 2. Map-coverage scan

Walk every row of `references/dependency-map.md`, `api-map.md`, `pattern-map.md`, and
`config-map.md`; emit one finding per (row, affected file) pair that matches. `rule`
values MUST come from the canonical registry in `references/rule-slugs.md`; dedupe
cross-listed rows to the single canonical slug. Useful
starting greps (extend per row as needed):

- `import javax\.(servlet|persistence|ws\.rs|enterprise|inject|ejb|faces|el|jms|validation|annotation|xml\.bind|xml\.soap|json|websocket|mail|transaction|security\.enterprise|jws|xml\.ws)` — namespace migration (exclude Java SE packages per `api-map.md`)
- `javax\.(ejb|annotation|jws):|org\.jboss\.spec\.javax|org\.jboss\.bom` in POMs — coordinate changes
- `org\.(picketbox|picketlink|jboss\.security|hornetq|apache\.ws\.security|codehaus\.jackson|jboss\.resteasy\.spi)` — removals/replacements
- `com\.sun\.xml\.bind` — JAXB implementation relocation
- `log4j` in POMs and `log4j.(properties|xml)` files — Log4j v1 removal
- `${VAULT::` — vault expressions
- `META-INF/services/javax\.` — ServiceLoader renames

**Client-BOM findings wording:** the three EAP client-BOM rows are
`verify` rows with **known no-edit outcomes** (coordinates retained,
versions managed by `jboss-eap-ee` — answers in `dependency-map.md`).
Emit them with the expected managed-version outcome stated in the
`message` ("expected: no edit required — version managed by the
`jboss-eap-ee` BOM; execute verifies via `dependency:tree`"), so execute
records `verified, no edit required` instead of nudging toward an edit.

Documentation scan (run over `README*`, `*.adoc`, `*.md`, and shipped HTML
docs — these are plan items, not Open Questions, when a statement becomes
factually false):

- `EAP ?7|EAP7_HOME|jboss-eap-7|7\.4\.0` in prose — stale version references
  (`documentation-version-refs-update`)
- `Java 8|JDK 8|java 8` in prose — stale Java baseline claims
- OpenShift/S2I/Dockerfile prose — record but gate on the provisioning Open
  Question (never rewrite unsupervised)

Conditional descriptor scans (run only when the artifact is present — an
unconditional JAX-WS scan emitted a handler-chains finding for an app with
no `handler-chains.xml`):

- `handler-chains.xml` exists (search `-deployable` and `META-INF`) AND
  uses `http://java.sun.com/xml/ns/javaee` → namespace/schema update row
  (`handler-chains-xml-namespace-update`)

View-layer patterns (run over every `*.xhtml`, `*.jsp`, `*.taglib.xml`, and
`*.faces-config.xml`-referenced view in the tree — a proven planner blind
spot: three campaign apps missed these):

- `java\.sun\.com/jsf` in view files — Facelets taglib URIs
  (`facelets-taglib-uri-update`, pattern-map behavioral row; Faces 4.0 does
  not resolve `java.sun.com` URIs)
- `java\.sun\.com/jsp/jstl` in `*.jsp` (and `*.taglib.xml`) — JSTL taglib
  URIs (`jstl-taglib-uri-update`; Jakarta JSTL 3.0 uses `jakarta.tags.*`
  URIs — separate from the Facelets row, hits JSP apps the Facelets scan
  never sees)

Configuration patterns (run over every `*.xml` descriptor in the tree and any shipped
server configuration):

- `http://xmlns.jcp.org/xml/ns/(javaee|persistence)` — EE descriptor namespaces must become `https://jakarta.ee/xml/ns/...`
- `http://java.sun.com/xml/ns/jaxb` — JAXB binding namespace update
- `bean-discovery-mode` or an empty `<beans>` root — CDI 4.0 discovery default change
  (only **empty** `beans.xml` — or `beans.xml` synthesized in test archives via
  `EmptyAsset` — is a finding; an explicit `bean-discovery-mode="all"` is already
  compliant)
- `<hornetq-server>` or `urn:jboss:messaging-deployment:` — HornetQ → Artemis descriptor
- `auth-method>KEYCLOAK` or `keycloak.json` — OIDC adapter migration
- `proxy-list=` or `mod-cluster-config` — mod_cluster attribute/path removals
- `security-realm=` on listener/http-invoker elements — Elytron ssl-context/auth-factory migration
- `<valve>` in `jboss-web.xml` — Catalina valves removed; Undertow handlers

Management CLI artifacts (run over `*.cli`, `*.sh`, `*.bat`, `Dockerfile`, and any
script content invoking `jboss-cli` or `embed-server`; the config-map rows for these
changes name "management CLI scripts" in their notes):

- `/subsystem=modcluster/mod-cluster-config=configuration` — path moved to `/subsystem=modcluster/proxy=default`
- `proxy-list=` or `connector=` under modcluster — attributes removed; use `proxies`/`listener`
- `/subsystem=ejb3/cache=` or `/subsystem=ejb3/passivation-store=` — deprecated; use `simple-cache`/`distributable-cache` + `distributable-ejb`
- `/subsystem=security`, `/subsystem=undertow ... security-realm`, or `vault` operations — legacy security removed; Elytron equivalents
- `auto-create-jms-queues`/`auto-create-jms-topics` — deprecated messaging attributes
- `remote://` provider URLs or port `4447` — remote naming/EJB client changes
- `batch`/`run-batch` CLI directives — verify availability against the EAP 8 CLI (Open-Question class)

Descriptor version checklist — verify each descriptor's root element version/namespace
against the EAP 8 target (emit a `phase: "config"` finding per mismatch):

| descriptor | EAP 7.4 max | EAP 8.0 target |
|------------|-------------|----------------|
| `web.xml` | 5.0 (`xmlns.jcp.org` javax ns) | 6.0 (`jakarta.ee` ns) |
| `ejb-jar.xml` | 3.2 | 4.0 |
| `persistence.xml` | 2.2 | 3.1 |
| `beans.xml` (versioned) | 2.0 | 4.0 (`bean-discovery-mode` reviewed) |
| `faces-config.xml` | 2.2 | 4.0 |
| `application-client.xml` | 7.0 | 11 |
| `jboss-ejb3.xml` / `jboss-web.xml` | legacy javaee ns / DOCTYPE | jakarta ns (verify per file) |

Descriptors **below** the EAP 7.4 max column (e.g. `persistence.xml` 2.1,
`faces-config.xml` 2.2) jump **directly** to the EAP 8 target column — no intermediate
EAP 7.4-max step is required.

Test resources follow the same rows: descriptor **files** under `src/test`
(`test-persistence.xml`, Arquillian `arquillian.xml`) take `phase: "config"`.
Descriptors **synthesized in test code** (e.g. `Beans.newArchive`/`EmptyAsset`
beans.xml built inside a `@Deployment` method) take `phase: "testing"` — the
affected construct lives in test code, and so does its change; only test
**code** or test-synthesized constructs take `phase: "testing"`.

### 3. Unmapped-artifact review (escalation path)

**Spring on Jakarta EE 10 — hard blocker, not advisory (runtime-proven).**
If the application uses Spring (`spring-*` artifacts in any POM, Spring XML
namespaces in context files, `DispatcherServlet`/`ContextLoaderListener` in
`web.xml`), the plan is **not complete** until the workspace owner makes a
Spring-strategy decision — recorded as an Open Question that **blocks
execute**, never an advisory note. Grounds: `spring-orm` 5.2.4 fails context
boot on EAP 8 with `ClassNotFoundException: javax.persistence.EntityManagerFactory`
against Hibernate 6 / Jakarta Persistence 3.1 (runtime-proven,
`spring-kitchensink-basic`); Spring 5.x javax-based artifacts, Spring XML
namespace URIs/XSDs, and test-harness pins have **zero map coverage**
(gap-ledger). Upstream `8.1.x` dropped every `spring-*` quickstart for the
same reason. The plan may be written, but its execute stage must not start
while the decision is frozen.

**Provisioning items carry verified target coordinates.** When emitting a
deferred provisioning item (`eap-maven-plugin` provisioning, Galleon layers,
feature packs), record the **verified target coordinates in the plan** —
plugin GAV, layer set, feature-pack version — with the evidence that they
resolve (local repository or configured remote). Each later execute run must
be able to apply the item without re-deriving the coordinate set
(`numberguess`, `app-client` both re-researched the same plugin shape).

**Server configuration ownership.** The dominant rows in `references/config-map.md`
target `standalone.xml`/`domain.xml` (Elytron, messaging, mod_cluster, Undertow
listeners), but server configuration usually lives **outside** the application repo.
If the checkout contains no server configuration, do not assume none is needed:
record an Open Question asking where the deployment target's server configuration
comes from — an existing EAP 7.4 `standalone.xml` to be migrated by the Server
Migration Tool, management CLI scripts, or `eap-maven-plugin` Galleon provisioning —
and who owns its Elytron/messaging/Undertow migration rows. If a server configuration
**is** present in the checkout, scan it against `config-map.md` like any other file
and emit `phase: "config"` findings for it.

For each dependency, BOM import, plugin, or descriptor construct that is **not named by
any mapping row** but plausibly interacts with the EAP 8 platform (any `org.jboss.*`,
`org.wildfly.*`, `io.undertow.*`, or RESTEasy/CXF/Hibernate/Artemis artifact; any BOM
import):

- Do **not** change it — the frozen-scope constraint still applies.
- Record an **Open Question** in `docs/plan.md`: artifact, file, why it may matter, and
  how to resolve it (e.g. "verify against the EAP 8 / jboss-eap-ee BOM catalog").
- Open Questions are not findings; they do **not** go into `/tmp/eap-findings.json`.
  A plan is not complete while an Open Question is unresolved; surface them to the
  user before the execute stage.

### 4. Transitive dependency analysis

- Run `mvn dependency:tree` (Gradle: `gradle dependencies`) on every module
  (application and mixed repos only — skip for configuration-only repos).
  The tree prints at **INFO level** — do not use `-q` or quiet logging, which
  suppresses it.
- Check the resolved tree for: `javax.*` EE API artifacts, and artifacts the dependency
  map marks removed (`log4j:log4j`, `org.picketbox:*`, `org.picketlink:*`,
  `org.hornetq:*`, Jackson 1.x, RESTEasy Jackson 1 provider).
- Compile-scope leakage → emit a finding (`category: "potential"`, `phase:
  "build-system"`, rule slug `javax-transitive-leakage`) naming the path that pulls it
  in; the fix is usually an explicit `jakarta.*` dependency or an exclusion.
- Runtime-only leakage via a frozen parent/BOM → Open Question, not a finding.

### 5. Behavioral risk review

Mapping rows of kind `behavioral` (and removals with no static footprint — CDI bean
discovery default, RESTEasy 403-vs-401, HTTP session ID format, Undertow default
headers, WS-Security RSA v1.5 disallowal, messaging auto-create defaults) cannot be
found by grep. For each such row **whose technology the application actually uses**,
emit a finding with `category: "potential"`, `phase: "testing"`, and a message naming
the runtime validation required. Do not emit findings for unused technologies.
Record the runtime checks in the plan's Verification section.

**"Uses" criterion:** the application must *exercise* the affected behavior or be able
to observe the change — it relies on the old default, reads the affected value, or
synthesizes the affected artifact (e.g. a test-archive `beans.xml`). Merely having the
technology on the classpath is **not** sufficient. Record excluded near-universal rows
(e.g. lazy module loading for an app with no implicit module deps) with rationale in
the plan's Behavioral risks section. For findings with no static footprint, use the
anchor convention in `SKILL.md` (module `pom.xml`, `line: 1`, no `codeSnip`).

### 6. Verification strategy

Define exit criteria beyond `mvn compile`:

- Per-phase build gate (as in every phase module).
- Deployment smoke test against a provisioned EAP 8 server for apps with
  server-visible artifacts (WAR/JAR deployments, endpoints, descriptors).
- A functional check per integration surfaced by step 5 (web service endpoints,
  remote JNDI, messaging, security, persistence).
- **CLI/provisioning re-validation:** for every CLI artifact found in step 1, re-run
  (or batch-validate with `--file`) against the migrated EAP 8 server to prove the
  rewritten operations execute cleanly — CLI scripts fail at runtime, not compile time.
- **Server Migration Tool cross-check (configuration and mixed repos):** optionally run
  the JBoss Server Migration Tool against the EAP 7.4 server home and diff its migrated
  output against this plan. It auto-migrates basic `standalone.xml` content but not
  `jboss-web-policy`/`jboss-ejb-policy` authorization or JASPI (see
  `modules/config.md`), so the diff validates coverage of exactly the manual rows.

Record these in the plan; the execute stage's stop conditions refer to them.

### 7. Ordering and change-sets

Group findings into ordered **change-sets**, where each set is expected to leave the
build green. Coupled findings must land in the same set — e.g. a `jakarta.*`
dependency-coordinate change belongs in the same set as the import changes that
reference it. The phase order gives a coarse ordering; refine within a phase in the
plan tables.

- **Expected-green notes must state coupling explicitly.** Per-change-set
  "expected green" annotations systematically contradicted the plan's own
  CS1→CS2 coupling in 5+ execute runs (build-system sets that gate green
  only together with their code-set). Either omit the note, or state the
  coupling in the note itself: "CS1 gates green **only together with CS2**
  (coordinate swap removes the old API before the import migration)".
  An expected-green note that contradicts the plan's own change-set
  coupling is a plan-quality defect.
- **Keep OQ-dependent riders out of mandatory change-sets.** An item whose
  application awaits an Open-Question decision (advisory riders, deferred
  verifications) goes in its own advisory change-set at the end — mixing
  them into mandatory sets muddies every item's disposition when the OQ
  freezes (`spring-resteasy` evidence).

### 8. Effort rubric (deterministic — use for the `effort` field)

| effort | meaning |
|--------|---------|
| 1 | single-line mechanical change (one coordinate, one import) |
| 2 | one file, a handful of mechanical lines (import block, one config block) |
| 3 | one file with a structural change, or the same mechanical change across 2–5 files |
| 4 | multi-file change with coupled edits or a non-obvious fix |
| 5 | cross-cutting change: many files, design decision, or runtime validation required |

Two overrides:

- **Blast radius:** a finding in a file shared across projects or applications
  (shared parent POM, server configuration serving multiple apps) scores **at
  least 3**, regardless of line count.
- **Change, not validation:** effort measures the *change* effort. An advisory or
  testing finding whose accompanying change is trivial scores **2–3**, not 5 —
  reserve 5 for cross-cutting code changes.

### 9. Write the plan and report

Write `docs/plan.md` from the template below, then follow
**"Report planning findings to the MTA Hub"** at the end of this module.

## Plan template

```markdown
# Migration Plan: <app> — JBoss EAP 7.4 → 8.0

Skill: jboss-eap-7-to-8 · Target project: <path> · Project type: <application | configuration-only | documentation-only | mixed> · Build tool: <tool | configuration-only> · Run status: <planned (not started) | in progress | completed | aborted (reverted)>

`Run status` is written by planning as `planned (not started)` and maintained
by execute (see `modules/execute.md`): `in progress` at run start, `completed`
at the end, and — critical for workspaces where runs may be reverted —
`aborted (reverted)` with a note describing exactly what was unwound. A plan
whose status is `aborted (reverted)` must never be treated as applied work:
the next run re-executes its change-sets from the recorded base commit.

## Prerequisite checks
- EAP 7.4 baseline / PicketBox → Elytron applicability / JDK toolchain observed

## Phase 1 — Build system        (table: # | item | file | change)
## Phase 2 — Code                (…)
## Phase 3 — Config              (…)
## Phase 4 — Testing             (…)
## Phase 5 — Additional          (provisioning, cloud, documentation recommendations)
## Phase 6 — Cleanup             (verification checklist)

## Open questions                (unmapped artifacts; owner; resolution path)
## Behavioral risks              (applied rows AND excluded rows with rationale, from step 5)
## Verification                  (smoke/functional tests, from step 6)
## Change-sets                   (ordering, from step 7)

## Notes                         (frozen-scope observations, blast radius)
## Hub reporting

Gap reporting: skill gaps and plan-quality findings discovered while planning
go in your run reply (not the plan) — the orchestrator triages them into
`references/gap-ledger.md`.                 (findings count; reporter outcome, verbatim)
```

## Report planning findings to the MTA Hub

This step belongs to **planning only** — run it once `docs/plan.md` has
been written, never during the execute or verify stages (execute.md and
verify.md both forbid re-running the reporter).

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

1. Collect the findings into a JSON file at the run's **findings path** —
   `<findings-path>`, set by the invoking tool (the campaign convention is
   `/tmp/opencode/eap-findings-<app>.json`; default to
   `/tmp/eap-findings.json` when the invoking tool sets none). The file is
   a list of objects, one per (mapping row, affected file) pair:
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
     step 8; do not invent values you did not determine while planning.
2. ALWAYS run the deterministic reporter once the findings file exists —
   do **not** decide yourself whether Hub reporting applies (the token
   file's presence is the decision, and the model has historically gotten
   that wrong). The script makes the decision and no-ops safely (exit 0)
   when the run is not provisioned for reporting or when there are no
   findings:
   ```bash
   python3 /usr/local/bin/eap-hub-report.py --findings <findings-path>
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

**Scanner first, model second:** when `scripts/eap-scan.py` is available,
run it over the checkout to produce the deterministic pattern findings
(the planning-scan greps as data, see `scripts/scan-patterns.json`), then
review and extend its output with the scans it cannot express (conditional
descriptor scans, behavioral rows, documentation scan). The scanner
eliminates the proven blind-spot variance — it never forgets the
conditional scans; you still own the judgment calls. Validate every
finding's `rule` against `references/rule-slugs.md` before reporting.

**Residual-risk sweep (mandatory after the scanner run)** — the measured
first-pass judgment recall of a scan-only plan is ~93% (cohort evidence in
`references/gap-ledger.md`, "Fresh v2.0.0 planning cycle"). The ~7% miss
concentrates in four classes; sweep each explicitly:

1. **EE namespace string literals** — `"javax.*"` constants in Java code
   (e.g. request attribute names) and EE class names as descriptor
   *values* (`<servlet-name>`, `expected-type`); grep for
   `"javax\.` inside `src/main` and check descriptor values.
2. **CLI-side config semantics** — for every `.cli` script: cache/
   passivation-store renames, response-header filters, and whether a
   restore script rewrites the config into the *EAP 8 baseline shape*.
3. **Behavioral / transitive** — `@Stateful`/EXTENDED-PC usage, client-BOM
   transitive javax spec leakage (live `dependency:tree`), deprecated
   attribute defaults the app relies on.
4. **OQ-gated items** — domain-CLI design, Spring stack, provisioning-
   dependent edits: freeze as Open Questions with owners, never as
   advisory notes.

**Once-in-a-lifetime hygiene section:** close every plan with a
`Hygiene recommendations — non-blocking` section drawn from
`references/modernization-practices.md` — dead weight the cutover lets us
delete, implicit-then-explicit fixes, config moving server-side, docs
moving with the change, gate/naming cleanups. Rules: never a finding,
never a blocker, always owner-opt-in, and each hygiene edit that lands in
a change-set is its own listed plan item (no silent riders).
