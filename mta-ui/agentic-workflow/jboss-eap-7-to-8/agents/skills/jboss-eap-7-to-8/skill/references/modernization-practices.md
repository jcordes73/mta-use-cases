# Modernization practices — the once-in-a-lifetime hygiene window

A namespace migration (javax → jakarta) touches **every** source file,
descriptor, and build script. That makes it the cheapest moment in the
project's life to fix things that are otherwise "not worth the churn" —
the change-set machinery is already running, review is already warmed up,
and the diff is already going to be large. These recommendations are
**non-blocking by definition**: they are never findings, never gate a run,
and are always owner-opt-in. They are recorded in a dedicated plan section
(`Hygiene recommendations — non-blocking`) so they don't inflate the
mandatory work or blur the migration's success criteria.

Every practice below is grounded in evidence from the 7.4.x quickstarts
cohort (the file references are real cases, not hypotheticals).

## A. Delete dead weight — everything is being touched anyway

| practice | trigger seen in this migration | evidence |
|---|---|---|
| Delete commented-out config/code instead of migrating it; git history preserves it | a dead `remote://` connection block sat inside an XML comment and was almost carried into EAP 8 | `helloworld-jms/pom.xml:71` (upstream 8.1.x deleted it) |
| Remove descriptors that declare nothing | `jboss-deployment-structure.xml` with an empty `<dependencies>` block | `xml-jaxp/src/main/webapp/WEB-INF/` |
| Remove imports/dependencies orphaned by a removal in the same change-set | FacesContext producer removal orphans 2–3 imports; checkstyle catches it only if the gate exists | `kitchensink`, `tasks-jsf` `Resources.java` |
| Prune dependencies the `dependency:tree` review shows are unused at the new baseline | spec-APIs at `provided` scope that the server no longer publishes | cohort-wide tree review |

## B. Make the implicit explicit

| practice | trigger | evidence |
|---|---|---|
| Set `maven.compiler.release` explicitly (not inherited `source`/`target`) | every cohort app silently inherited effective **1.8** through a frozen parent chain | `help:evaluate`, all 10 apps |
| Give entities an explicit `@Table` name | an unnamed entity defaults to the SQL reserved word `User` under Hibernate 6's naming | `tasks-jsf/User.java` |
| Declare `bean-discovery-mode` explicitly on every `beans.xml` — or drop the descriptor where CDI 1.1+ defaults suffice | CDI 4.0 changed the default; "works by accident" descriptors are the breakage class | `cdi-bean-discovery-default` row; test archives broke on `EmptyAsset` |
| Pin the Arquillian protocol explicitly in `arquillian.xml` | the omitted protocol silently defaults to `Servlet 3.0`, which fails to resolve on the jakarta stack | campaign ledger, `bean-validation-custom-constraint` |
| Keep direct dependency coordinates BOM-managed — no stray versions | coordinate swaps are the migration's core; strays re-create drift | dependency-map discipline |

## C. Move runtime config toward declarative/server-side

| practice | trigger | evidence |
|---|---|---|
| Replace deploy-time `-ds.xml` with a provisioned datasource (eap-maven-plugin / server config) | legacy-namespace `-ds.xml` binds but logs `WFLYJCA0091` deprecation warnings on every boot | 21 `-ds.xml` files tree-wide; execute-verified acceptance |
| Provision the server at build time (`eap-maven-plugin`) instead of "whatever is installed" | reproducible verification; also the EAP 8 OpenShift flow | campaign provisioning OQ |
| Consolidate all client config into `wildfly-config.xml` | `jboss-ejb-client.properties`/`.xml` are the legacy shape; the unified Elytron client config is the EAP 8 direction | config-map EJB Client section |

## D. Documentation moves with the change

| practice | trigger | evidence |
|---|---|---|
| Update docs in the **same change-set** as the change they describe | the migration's single biggest miss class was **68 stale prose files** — READMEs stating wrong EAP versions, `EAP7_HOME` paths, dead `remote://` URLs | scanner `documentation-version-refs-update`, 68/751 findings |
| Derive version claims from build properties, not copy-paste | every version hard-typed in prose went stale at once | README.html sweep |
| Keep platform references current (imagestreams, download links, home paths) | eap74 OpenShift references outlive the app's server version | `websocket-hello/README.html` |

## E. Quality gates and naming

| practice | trigger | evidence |
|---|---|---|
| Keep/adopt `UnusedImports`-class gates — they mechanize the "remove orphans in the same change-set" rule | producer-removal change-sets fail the build without it | pattern-map `facescontext-producer-remove` note |
| Rename long-standing typos/misnomers while packages churn anyway | `Authententicator` (three t's) ships in a public class name | `tasks-jsf` |
| Treat new deprecation warnings as recorded work items, not noise | `WFLYJCA0091` is a scheduled-removal signal, not a cosmetic log line | `-ds.xml` verify rows |
| Fix baseline-shaped drift: restore/revert scripts must reconstruct the *current* baseline, not a legacy one | a restore script writing a legacy `security-realm` desyncs the config from the 8.0 shape | `helloworld-mutual-ssl/restore-configuration.cli` |

## F. Process practices (already skill-mandated — listed for the owner)

- **Commit per change-set** with a `Run status` header — the migration stays
  bisectable and resumable.
- **Evidence-based dispositions** — record *why* something is kept vs
  changed (three-way 7.4.x / plan / upstream check). "We kept legacy URIs
  because runtime renders them" is a decision; "we didn't notice" is debt.
- **Commit the plans and findings** — `docs/plan.md` + findings JSON make
  the migration auditable and give the next migration a training corpus
  (this document exists because one did).

## Anti-pattern: hygiene as scope creep

The counter-rule that keeps this section honest: hygiene items are
**planned, proposed, and owned** — they never ride along silently inside a
mandatory change-set. If a hygiene edit lands inside a CS, it is listed in
the plan as its own line item; if it isn't worth its own line item, it
isn't worth doing during the migration.
