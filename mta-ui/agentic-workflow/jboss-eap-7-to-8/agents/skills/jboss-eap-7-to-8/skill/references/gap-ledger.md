# Gap Ledger — jboss-eap-7-to-8 skill

Durable record of gaps the skill **did not cover**, discovered during real
runs, that are candidates for later skill improvements. Maintained by the
**orchestrator only** (phase agents report gaps in their run replies; they
never edit this file). Every entry carries its provenance so the evidence
can be re-examined.

Entry lifecycle: `open` → `folded` (fix applied to the skill — keep the row
with a pointer to where) or `verify-stage` (needs a running EAP 8 server /
Hub, not a skill change) or `environment` (blocked on tooling, not a skill
defect). Prune folded rows only at a major skill revision.

## Open — skill improvements not yet applied

| gap | earned by | proposal |
|-----|-----------|----------|
| Plan template's per-change-set "expected green" note systematically contradicts the plan's own CS1→CS2 coupling (seen in 5+ execute runs) | `websocket-hello`, `numberguess`, `bean-validation`, `helloworld-mutual-ssl`, `helloworld-rs`, `jta-crash-rec` | `planning.md` step 7 (change-sets): either drop expected-green notes or require the template to state the coupling explicitly ("CS1 gates green only together with CS2") |
| `compiler-release-update` shared-parent item not assessed at planning in some plans (inherited `-source/-target 8` from frozen `jboss-parent:37` discovered only at execute) | `numberguess` | planning step 3: make the compiler-release check mandatory for every application plan, recording the observed effective source/target level |
| Provisioning (`eap-maven-plugin`) items carry no pinned target edit — each later run must re-derive the plugin coordinate/layer set | `numberguess`, `app-client` | planning: when emitting a deferred provisioning item, record the verified target coordinates in the plan (verified-available evidence) so execute can apply without re-research |
| `jboss-web.xml` in legacy DOCTYPE form has no namespace/schema row (only root-element/namespace rewrites are covered) | `jaxws-ejb` | `config-map.md` row for DOCTYPE-form `jboss-web.xml` → EAP 8 descriptor form |
| Client-BOM findings wording ("verify … and replace") nudges toward an edit where the verified outcome is a no-op | `jaxws-pojo`, `ejb-multi-server` | planning: pre-state the managed-version expectation in client-BOM findings (dependency-map now carries the verified answers) |
| Findings-file path hardcode in `SKILL.md` (`/tmp/eap-findings.json`) conflicts with per-app paths (`/tmp/opencode/eap-findings-<app>.json`) used by the whole campaign | campaign setup | SKILL.md: parameterize as `<findings-path>` set by the invoking tool |
| **Spring-on-Jakarta-EE-10 support has zero map coverage** (probe confirmed, **runtime-proven**) | `spring-resteasy`, `spring-kitchensink-basic` | Candidate new coverage: (a) Spring 5.x javax-based artifacts on a Servlet 6.0 container — **runtime-proven broken**: `spring-orm` 5.2.4 fails context boot with `ClassNotFoundException: javax.persistence.EntityManagerFactory` against Hibernate 6/jakarta Persistence 3.1 (recorded in spring-kitchensink-basic plan Notes); the OQ-1 Spring decision is a hard blocker, not advisory. (b) Spring XML namespace URIs/XSDs (`spring-beans`/`spring-tx`/`spring-jdbc`/`spring-jee`) and JNDI lookup type strings (`expected-type="javax.persistence.EntityManagerFactory"`) in context XML — unmapped. (c) `DispatcherServlet`/`ContextLoaderListener` registration under Servlet 6.0 — unmapped. (d) Test-harness version pins invisible to maps. Same gap applies to all `spring-*` quickstarts |
| **JSP (non-Faces) taglib URIs unmapped** — `facelets-taglib-uri-update` covers only `java.sun.com/jsf/*`; JSTL URIs (`java.sun.com/jsp/jstl/core`) in `*.jsp` have no row | `spring-kitchensink-basic` (index.jsp, OQ-frozen), `kitchensink-jsp` (registrationResult.jsp, OQ-frozen) | extend the view-layer scan + a pattern-map row for JSTL taglib URIs (Jakarta JSTL 3.0 URIs) |
| Descriptor namespace rewrites (beans.xml, faces-config.xml, web.xml, persistence.xml) have no explicit `config-map` rows — applied from `config.md` prose + plan | `helloworld-singleton` | add explicit per-descriptor rows (or one generic row) to `config-map.md` |
| Jakarta EE 10 schema-validation tooling: no guidance on provisioning the XSD set (`jakartaee_10.xsd`, handler-chains XSD, W3C catalog) | `helloworld-singleton`, `wsat-simple` | add a schema-validation checklist to `config.md` or `cleanup.md` |
| Execution-log template: `N files` ambiguous in merged change-sets containing pre-applied shared-parent items | `helloworld-singleton` | illustrate the combination in the log template |
| `evaluated, deferred` evidence shape has no template for verify-target items with an owning OQ | `greeter` | small template addition to execute.md statuses |
| **IIOP/JTS config constructs unmapped** (compile side **resolved**: `@RemoteHome`/`EJBHome`/`EJBObject`/`corbaname:iiop` compile on `jakarta.ejb-api` 4.0 — remote-home view retained, execute-verified in `jts`) | `jts` (OQ-1 frozen; runtime verification carried) | Candidate rows: `corbaname:iiop` JNDI lookups + `urn:iiop` bindings (EAP 8 story unverified offline); `iiop-openjdk`/`transactions` CLI attributes — with the new wrinkle that the EAP 8.1 **default** `standalone.xml` lacks the `iiop-openjdk` extension entirely (a CLI script can target a subsystem the target server doesn't have by default — a pattern no row captures); `jboss-ejb3.xml` `impl-version` + `urn:iiop` combination; IIOP port 3628 |
| IronJacamar legacy `-ds.xml` verify row has no *target* — **RESOLVED (verify campaign):** runtime acceptance PROVEN — EAP 8.1 binds legacy-namespace `-ds.xml` datasources (`WFLYJCA0001` on `hibernate`'s `HibernateQuickstartDS`, `kitchensink`'s `KitchensinkQuickstartDS`, `greeter`'s `GreeterQuickstartDS`, each with a `WFLYJCA0091` deprecation warning). Decision: keep as-is; move-to-server-config remains an optional hygiene improvement, not a break. (Earlier attribution of `cmt` here was wrong — it has no `-ds.xml`.) | `jts`, `batch-processing` (runtime halves verified by the three runtime-proven siblings) | CLOSED — row was the verify-stage disposition |
| Stale-doc sweep observation with no plan item needs a defined disposition (`observed, doc item missing from plan`) | `helloworld-mdb` | tie into the documentation rules + the doc-backfill wave |
| `@JMSDestinationDefinition` deprecated in JMS 3.1 — compiles, provisioning effect runtime-only | `helloworld-mdb` | verify-stage note in api-map/config-map |
| `gate: n/a` header for potential items whose validation is a smoke test | `helloworld-mdb` | log-template vocabulary addition |
| No convention for "item applied, gate FAIL for an unrelated unmapped break" | `spring-resteasy` | clarify: gate outcomes are per change-set, item statuses per item — add one line to execute.md step 4 |
| Plan rule: keep OQ-dependent riders out of mandatory change-sets (mixing muddies dispositions) | `spring-resteasy` | planning.md change-set ordering rule |

## Open — app trees carrying known defects (verify-stage work, skill fix already applied)

| defect | affects | skill fix (already in) |
|--------|---------|------------------------|
| `*.xhtml` views still use `java.sun.com/jsf/*` Facelets URIs (Faces 4.0 break) | **RUNTIME-REFUTED (verify campaign):** legacy URIs render fine on Mojarra 4.0.11 — conclusive on `numberguess` (full game played) and `ejb-in-war` (form round-trip); inconclusive on `tasks-jsf`/`hibernate`/`kitchensink` (deploy fails earlier at Weld — see the FacesContext-producer row). Amendments already applied in other apps were harmless (URIs now canonical) | planning view-layer scan + cleanup sweep check (`facelets-taglib-uri-update`) |
| **`WELD-001409` ambiguous `FacesContext` producer — FIXED + re-verified**: all 7 affected apps' producers removed (map row `facescontext-producer-remove`, fix wave 2026-12-10); re-verify proves deployment + full functional flows on `kitchensink`, `hibernate`, `greeter`, `kitchensink-ml`, `kitchensink-ear`, `batch-processing` (zero `WELD-0014*` lines); `tasks-jsf` deploys clean (its remaining functional issues are separate rows). Row closed | — | CLOSED |
| Documentation items recorded as Open Questions instead of plan items (pre-dates the Documentation-updates rules) | all 14 executed plans (e.g. `websocket-hello` "README still states Java 8") | `additional.md` Documentation updates section; new slug `documentation-version-refs-update` |
| Test sources don't compile: `maven-compiler-plugin:3.8.1-jboss-1` drops test-scope classpath entries under `--release` | every quickstart with test sources | **RESOLVED (post-campaign decision):** root POM pins `maven-compiler-plugin 3.13.0` + `<proc>full</proc>`; `execute.md` step 4's control-compile workaround is now the fallback, not the primary. Upstream `8.1.x` took the bigger-jump alternative: `jboss-parent` 37 → 47 (which ships a fixed plugin) + `maven.compiler.release` 17 — if a future run upgrades the parent, the pin can be dropped |

## Verify-stage handoffs (runtime validation pending — server on disk at `/home/jcordes/NotBackedup/jboss-eap-8.1`, not started)

| item | from |
|------|------|
| Deployment smoke tests + Arquillian ITs for all 14 migrated apps | all execute runs |
| CLI batch re-validation (`restore-configuration.cli`, `install-domain.cli`, messaging scripts) | `helloworld-mutual-ssl`, `ejb-multi-server`, `messaging-clustering` |
| `applicationSSC` existence check in target server config | `helloworld-mutual-ssl` review focus #1 |
| `distributable-ejb` CLI replacement batch validation (commands recorded in `ejb-multi-server` execution log) | `ejb-multi-server` |
| Byteman `.btm` pointcut re-validation (`xa.btm`) | `jta-crash-rec` |
| `@SecurityDomain("other")` / legacy-security CLI rewrites (blocked OQ-2/OQ-3) | `ejb-multi-server`, `ejb-security-jaas` |
| **Legacy-security design decisions are execute-blocking, not just unmapped** (ejb-security-jaas evidence): no map row authorizes concrete Elytron-only replacement shapes for `/subsystem=security` legacy-jaas-config interop (`elytron-realm` realm type, role-mapper, property-file handling — `picketbox-to-elytron` is generic, `jaas-realm` covers only custom login modules); `jboss-web.xml` `<security-domain>` unmapped; `batch`/`run-batch` CLI availability unverified. Mandatory items here need a **design decision** (OQ-owned), not a mechanical row — candidate disposition: a `security-domain-design` decision row listing the required decisions so plans can pre-carry them as OQs | `ejb-security-jaas` (4 CLI items blocked), `ejb-multi-server` |
| **Hibernate 6 reserved-word quoting break — FIXED + re-verified**: Hibernate 6 no longer auto-quotes H2 2.x reserved words (`@Column` fields `key`/`value`, `tasks-jsf`'s implicit `User` table). Explicit quoting applied via map row `hibernate-reserved-word-quoting` (fix wave 2026-12-10); re-verify proves DDL + full CRUD + the complete XA round trip (`jta-crash-rec`); `tasks-jsf` table fix in follow-up wave | `bmt`, `jta-crash-rec` — CLOSED; `tasks-jsf` follow-up in flight | CLOSED (except tasks-jsf follow-up) |
| **Hibernate 6 strict-JPQL compliance break — FIXED + re-verified**: explicit `select t from ToDo t` applied (map row `strict-jpql-implicit-select`); re-verify proves full CRUD incl. the previously-500ing list + delete-all (200/204) | `todo-backend` | CLOSED |
| **`cors_filters.cli` ordering defect — FIXED + re-verified**: script reordered (filter def before filter-ref, map row `cli-batch-ordering-verify`); re-verify proves the batch passes **as shipped** with all five Access-Control headers live, then restored | `todo-backend` | CLOSED |
| **CDI 4.0 `EmptyAsset` test-archive break — FIXED + re-verified**: all 4 helloworld-mbean IT archives converted to beans_4_0 descriptors (map row `cdi-test-archive-emptyasset`); **4/4 ITs PASS via `-Parq-remote` with harness port overrides** — the campaign's first passing Arquillian ITs (also proves the toolchain fix) | `helloworld-mbean` | CLOSED |
| **JDK 25 toolchain disables implicit annotation processing — RESOLVED**: root POM pins `maven-compiler-plugin 3.13.0` + `<proc>full</proc>` (also resolves the maven-compiler-plugin 3.8.1-jboss-1 test-scope drop); control gates passed (`logging-tools` generates logger classes under JDK 25; `bean-validation` + `tasks-jsf` test-compile); ITs unblocked (managed-profile runs remain blocked on the 8080 port conflict — environment, use `arq-remote` with port overrides) | `logging-tools`, all IT-gated apps | RESOLVED |
| **JDK 25 toolchain disables implicit annotation processing (NEW build gap)**: JDK 23+ turns off implicit `javac` annotation processing — under a JDK 25 Maven toolchain `jboss-logging-processor` never runs, the WAR ships no generated `_$logger`/`_$bundle` classes, deployment fails at runtime ("Invalid bundle interface"). `javac -proc:full` proves the processor sound; JDK 21 build fixes it. Build needs JDK ≤ 22 or `maven.compiler.proc=full` in the parent POM | `logging-tools` (verify-confirmed); any app relying on compile-time processors | RESOLVED — superseded by the root-POM pin (see the compiler-plugin row above); JDK ≤ 22 alternative remains valid |
| **Arquillian `arquillian.xml` `Servlet 3.0` default protocol incompatible with the 1.7.0.Final jakarta stack**: omitting the protocol in `arquillian.xml` defaults to `Servlet 3.0`, which fails to resolve on the jakarta stack (`arquillian-protocol-servlet-jakarta` is BOM-managed) | `bean-validation-custom-constraint` (runtime evidence) | OQ-1 owner decision; explicit protocol config is the candidate fix |
| **`FacesContextStub` missing Faces 4.0 `getLifecycle()` — FIXED + re-verified**: minimal override added; `mvn test-compile` green; task-CRUD flow fully verified (login 302 → add/complete) after the `USER` table fix | `tasks-jsf` | CLOSED (IT *execution* remains blocked: no concrete Arquillian container adapter in the POM + surefire `*IT` include mismatch — new carry-forward row) |
| **Mojarra 4.0 `f:convertNumber` + HV 8.0 `Long`/`Integer` mismatch — FIXED + re-verified**: `numRecords` widened to `Long` (map row `faces-converter-numrecords-cce`); the primary button POST with `numRecords=5` now returns 200 and the JBeret job reaches `COMPLETED` (Execution #21, 5 records imported) | `batch-processing` | CLOSED |
| **Hibernate 6 `refresh()` on transient instance — FIXED + re-verified**: read-by-key branch restructured to `em.find` first (map row `hibernate-refresh-transient-instance`); both strategies return real data for existing keys and the graceful message for unknown ones; plan's add/update/list flows stay green | `bmt` | CLOSED |
| **Arquillian ITs missing container adapter + surefire `*IT` mismatch (carry-forward, GENERALIZED)**: some quickstarts' test harnesses are incomplete upstream — tasks-jsf has no concrete Arquillian container adapter (ITs fail with `DeployableContainer must be specified`) and plain `mvn verify` runs 0 tests (surefire 2.22.2 doesn't select `*IT.java`; needs failsafe or the profiles other quickstarts use). **This is app-set variance, not a tasks-jsf defect** — every app's harness completeness should be recorded during the verify test tiers (see verify.md two-tier test execution) | `tasks-jsf` (confirmed); expect variance across the app set | Skill gap: verify.md now carries the two-tier test protocol; planning should record each app's harness shape (surefire-only / failsafe / profile names) at plan time |
| **`jboss-ejb-client.xml` `<cluster>` element REJECTED by EAP 8.1 — FIXED + re-verified**: `<clusters>` blocks removed from both descriptors (map row `jboss-ejb-client-xml-cluster-reject`); RV4 proves both artifacts pass STRUCTURE (WFLYEE0090/0091 gone; remaining blocker is the OQ-frozen domain-CLI design). Upstream `8.1.x` made the identical removal | `ejb-multi-server` | CLOSED |
| **`singleton-deployment-overlay-remove.cli` trailing `redeploy-affected` — FIXED + re-verified**: trailing command removed (map row `deployment-overlay-cli-verify`); re-verify proves both scripts exit 0 on the ha-profile server | `ha-singleton-deployment` | CLOSED (README CWD-prerequisite note remains open) |
| **Hibernate 6.6.18 silently skips schema actions for a zero-managed-class PU (NEW verify-stage defect)**: PU bootstraps fine (`create-drop` present in PUInfo, TRACE-proven) but `SchemaManagementToolCoordinator: No actions found; doing nothing` — no DDL, `import.sql` never seeded → jdbc-realm tables missing → authenticated login 500 (`ELy01050`, `Table "USERS" not found`). Suspected distinguishing factor: zero managed classes. Suspected fix: add a (dummy) managed class or `@NamedQuery`-anchored entity, or seed via a different mechanism | `servlet-security` (verify-confirmed with full TRACE evidence) | Fix wave + re-verify; the unauthenticated security chain itself verified live |
| **CLI-created services need `reload` to activate at runtime (NEW verify-stage finding)**: config-level batch OK is not enough — SASL mechanism addition, `need-client-auth=true`, and new `application-security-domain` services only take effect after the (stripped) `reload`. On a restart-authorized server these scripts are correct as written | `ejb-security-context-propagation` (SaslException), `helloworld-mutual-ssl` (need-client-auth not enforced), `helloworld-mutual-ssl-secured` (WFLYCTL0412 required-services) | Not a script defect — record as verify-environment constraint; re-verify on the reload-authorized window |
| **Quickstart add-scripts are non-idempotent against the EAP 8.1 default config**: `configure-elytron.cli` fails atomically with `WFLYCTL0212: Duplicate resource` because `application-security-domain "other"` already exists in the boot config; restore-scripts correctly reverse | `ejb-security` (verify-confirmed) | Script-hygiene decision (add a guard `if (outcome != success)`) — owner: skill's CLI-script guidance |
| **`remote-configuration.cli` invalid combination — FIXED + re-verified**: `protocol` param dropped (map row `remote-outbound-connection-protocol-reject`); re-verify proves the batch exits 0, the outbound connection is created, and client.war deploys (round-1's WFLYCTL0412 gone); SASL auth remains blocked on realm-user provisioning (OQ-6, environment) | `ejb-txn-remote-call` | CLOSED |
| **websocket-hello tree reverted mid-campaign (process finding)**: execution log discloses all applied changes were reverted at the user's request; the tree is half-migrated (javax imports + legacy `jboss-websocket-api_1.1_spec` coordinate) and unbuildable (POM parse error). All verify items recorded reconciled-not-verifiable | `websocket-hello` | Needs re-execution of its plan items (diffs fully recorded in the execution log) + verify |
| **jms-queue `DuplicateServiceException` on two-component co-deploy (NEW verify-stage finding)**: deploying `jts`'s component-1 WAR + component-2 EJB jar together → `DuplicateServiceException` on `jms-queue=jts-quickstart` (both components' descriptors declare it). Needs triage: pre-existing app design issue vs stricter EAP 8 messaging duplicate handling | `jts` (verify-observed) | Triage in the fix wave |
| **XTS is provisionable on EAP 8.1, not removed (CAMPAIGN FINDING)**: no shipped config carries XTS, but `/extension=org.jboss.as.xts:add` + `/subsystem=xts:add` both succeed and the subsystem goes live after reload (459/803 services). `wsat-simple` then ran a complete WS-AT 2PC ("Transaction succeeded!") — first XTS runtime evidence. Provisioning recipe, not a gap | `wsat-simple` (runtime-verified), `wsba-*` (deploy-verified; ITs blocked on toolchain bug) | Record in config-map / provisioning docs |
| **PostgreSQL driver absent on the campaign server (environment)**: `jboss.jdbc-driver.postgresql (missing)` blocks `jts` component-1 (JSF/Hibernate/MDB functional checks); server ships only the H2 driver module | `jts` | Environment provisioning (install driver module / use H2 substitute per plan) |
| **EE annotation property replacement does not substitute at runtime (NEW verify-stage defect)**: `helloworld-mdb-propertysubstitution` with `annotation-property-replacement=true` (read back true, deployment after write) binds descriptor entries **literally** (`java:/${property.helloworldmdb.queue}`); the servlet resolves the raw expression against the literal binding; substituted names (`…PropQueue/PropTopic`) never bind. The app's *flow* works, its *mechanism* doesn't | `helloworld-mdb-propertysubstitution` (verify-confirmed) | Fix wave / ledger row `ee-annotation-property-replacement-runtime`; needs owner decision (server provisioning vs app descriptor) |
| **`undefine-attribute(cluster-password)` deletes the whole `<cluster>` element (NEW script-drift finding)**: on `messaging-activemq`, undefining the password removes the boot `<cluster password="${jboss.messaging.cluster.password:CHANGE ME!!}"/>` element entirely (not just the attribute). Restore via explicit `write-attribute`. Affects both clustering apps' remove scripts | `messaging-clustering`, `messaging-clustering-singleton` (verify-confirmed, both restored) | Script-hygiene fix (write-attribute instead of undefine) |
| **EAP 8.1 `Session.getRequestURI()` absolute ws:// URI — FIXED + re-verified**: `.getPath()` fix applied (map row `websocket-requesturi-absolute-rootpath`); re-verify proves all four racers complete **all five stages** (Batch → EE Concurrency → JAX-RS → JMS → JSON) with standings persisting across races | `thread-racing` | CLOSED |
| **Shared-server provisioning constraints (environment)**: (a) ApplicationRealm has no application users — credential-offering EJB clients get `DIGEST-MD5: Server rejected authentication` (authenticated runtime halves blocked on `ejb-remote`, `tasks-rs`); (b) a pending `reload-required` state prevents runtime activation of CLI-created services (blocked `ejb-txn-remote-call` client.war, `ejb-security-context-propagation` matrix); (c) leaked `java:jboss/exported/ejb-security-jaas` JNDI binding needs one reload to clear | environment | Cleared by the special-profile restart (full-ha relaunch) |
| `jboss-ejb3-ext-api` coordinate resolution | `jaxws-ejb` |

## Environment blockers (not skill defects)

| blocker | what it gates |
|---------|---------------|
| Hub reporter absent (`/usr/local/bin/eap-hub-report.py`) + no `/tmp/konveyor/hub-report/` | findings→Hub round-trip, `analysis_id` handling — needs a provisioned MTA image |
| EAP 8.1 server home present but not started | the entire verify-stage list above |

## Resolved during the campaign (kept for provenance)

| gap | resolution |
|-----|-----------|
| WebSocket spec split (`-api` + `-client-api`) | `dependency-map.md` row amended; compile-verified |
| Client-BOM rename hypotheses (jaxws/jms/ejb) | disproven — dependency-map verify rows carry the answers |
| No execute procedure | `modules/execute.md` (created, 8 earned patches) |
| Reactor blast radius from unmigrated siblings | `execute.md` step 4 rule |
| Configuration-only gate vocabulary | `execute.md` step 4 + `testing.md` no-server section |
| Byteman scripts unmapped | `byteman-script-verify` slug + pattern-map row |
| Restore-script rewrite recipe | `config-map.md` https-listener row |
| Stale-comment sweep rule | `cleanup.md` |
| Handler-chains unconditional scan | `planning.md` conditional scans |
| Documentation-only taxonomy unmapped | `planning.md` project types + `additional.md` |
| View-layer planner blind spot | `planning.md` doc scan + `cleanup.md` sweep |
| Freeze semantics vs BOM-managed re-versioning | `build-system.md` freeze-semantics paragraph |
| Appclient Galleon layer | `additional.md` provisioning section |
| EJB3 cache/passivation-store EAP 8 acceptance evidence | `config-map.md` row notes |
| Undertow response-headers drop-vs-re-verify | `rule-slugs.md` decision rule |
| Multi-module client-BOM version provenance | `dependency-map.md` EJB client-BOM row |
| XTS rename hypothesis (`jbossxts-jakarta`) disproven | `dependency-map.md` + `rule-slugs.md` — verify-only, coordinate unchanged |
| Faces→CDI swap needs `jakarta.enterprise.cdi-api` when app never declared CDI | `api-map.md` ManagedBean row caveat + `applied (supporting edit, see Notes)` status |
| One-hunk-many-items traceability | `execute.md` step 3 wording |
| RESTEasy 6 coordinate answers (`resteasy-core` BOM-managed 6.2.4; `resteasy-spring` → new groupId `org.jboss.resteasy.spring`, not BOM-managed; `HttpResponseCodes` util→spi move) | `dependency-map.md` RESTEasy rows |
| `EmptyAsset` orphan-import removal is part of the CDI asset-swap item | `testing.md` CDI section |
| Review-report diff-base scoping (`git diff <base> -- <app>/`) | `execute.md` step 7 |
| `messaging-clustering` external blocker (helloworld-mdb unmigrated) | closed — helloworld-mdb migrated in wave 5 |

## Upstream `8.1.x` benchmark (post-campaign comparison, 2026-12-10)

Comparison of our `plan-skill` migration against the official
`jboss-developer/jboss-eap-quickstarts` `8.1.x` branch (merge-base `0bdec06d`;
589 files changed on both branches; 81/87 top-level dirs touched by both).
Key takeaways folded into the skill:

- **Identical solutions (validates the campaign's runtime-proven fixes):** the
  `@Produces FacesContext` producer removal (7 apps), todo-backend's explicit
  `SELECT t FROM ToDo t`, batch-processing's `numRecords` `Integer` → `Long`,
  and the `<cluster>` element removal from `ejb-multi-server`'s
  `jboss-ejb-client.xml` all match the official branch exactly. The
  IronJacamar `-ds.xml` keep-decision also matches (upstream keeps them).
- **Alternative fix shapes (recorded in the maps):** upstream RENAMES H2
  reserved-word columns (`bmt` → `"id"`/`"result"`, `jta-crash-rec` →
  `"name"`/`"result"`) instead of quoting — folded into
  `hibernate-reserved-word-quoting` as the alternative. Upstream migrated the
  legacy `java.sun.com/jsf/*` Facelets URIs to `jakarta.faces.*` (we kept them,
  runtime-refuted) — canonical-hygiene option for future runs.
- **Build approach divergence:** upstream upgrades to `jboss-parent` 47 +
  `maven.compiler.release` 17 (fixed plugin ships with the parent); we pinned
  `maven-compiler-plugin 3.13.0` + `proc=full` on jboss-parent 37 with release
  11 — the conservative in-repo fix. Both recorded (compiler-plugin row).
- **⚠️ thread-racing latent bug in upstream `8.1.x`:** the official branch's
  `WebSocketRace.buildRaceEnvironment()` still uses
  `request.getRequestURI().toString()` as a *relative* URI. Our runtime
  evidence on EAP 8.1 GA (`8.1.0.GA-redhat-00015`) shows `getRequestURI()`
  returns an **absolute `ws://` URI**, which breaks the race at the JAX-RS
  stage (`http://127.0.0.1:8280ws://…`) — fixed here via `.getPath()` (map row
  `websocket-requesturi-absolute-rootpath`). Unless upstream's test
  environment behaves differently, the shipped `8.1.x` branch carries this
  bug. Candidate for an upstream report.
- **App-set meta-validation:** upstream DROPPED 39 quickstarts from `8.1.x` —
  and the drop list independently corroborates our blocked/OQ classifications:
  `spring-*` (Spring javax blocker), `wsat-simple`/`wsba-*` (XTS),
  `app-client` (ACC discovery), `ejb-security-jaas` (legacy security domain),
  `helloworld-mdb-propertysubstitution` (broken annotation-property-replacement
  mechanism), `helloworld-mbean` (CDI test-archive pain), `tasks-jsf` (gutted —
  no `User.java`/ITs remain), plus the legacy-frontend family
  (`kitchensink-jsp/angularjs/ear/ml`, `contacts-jquerymobile`,
  `helloworld-html5`). Our branch instead keeps them migrated-and-documented.
  Upstream ADDED `ee-security`, `http-custom-mechanism`, `jaxrs-jwt`,
  `remote-helloworld-mdb`, `security-domain-to-domain` — new EAP 8.1 feature
  quickstarts absent from our base; a future campaign should scan them against
  the current map coverage.
