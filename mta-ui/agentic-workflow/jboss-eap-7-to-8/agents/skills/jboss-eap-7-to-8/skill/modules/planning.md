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
  application.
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

View-layer patterns (run over every `*.xhtml`, `*.taglib.xml`, and
`*.faces-config.xml`-referenced view in the tree — a proven planner blind
spot: three campaign apps missed these):

- `java\.sun\.com/jsf` in view files — Facelets taglib URIs
  (`facelets-taglib-uri-update`, pattern-map behavioral row; Faces 4.0 does
  not resolve `java.sun.com` URIs)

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
"Report planning findings to the MTA Hub" in `SKILL.md`.

## Plan template

```markdown
# Migration Plan: <app> — JBoss EAP 7.4 → 8.0

Skill: jboss-eap-7-to-8 · Target project: <path> · Project type: <application | configuration-only | documentation-only | mixed> · Build tool: <tool | configuration-only>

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
