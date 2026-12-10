# Rule Slugs — Canonical Registry

Findings `rule` values **must** come from this registry. Slugs are lowercase,
hyphenated, and stable across runs and projects — the MTA Hub groups incidents by
`rule`, so free-form slugs fragment the same underlying issue into unrelated entries.

When a map row matches but has no slug here, derive one with the scheme below and
**use it in the findings**. Planning is read-only — do **not** edit this registry
during planning; instead list each derived slug (slug, map row, one-line definition)
under the plan's Notes section. The orchestrator merges pending entries into this
registry after the run.

## Scheme

`<artifact-or-descriptor>-<change>` — e.g. `jboss-ejb-spec-replace`,
`web-xml-namespace-update`, `messaging-auto-create-defaults`.

Cross-listed rows (the same change described in more than one reference map, e.g. the
BOM rename in dependency-map and pattern-map) report **once**, under the single
canonical slug below — never once per map.

## Canonical slugs

### Namespace migration (api-map, Jakarta EE Namespace)

| slug | covers |
|------|--------|
| `javax-to-jakarta-namespace` | any `javax.*` EE import → `jakarta.*` (all api-map package rows). Also covers **Javadoc `{@link javax.*...}` references** and inline fully-qualified names in comments/doc of migrated files — same finding, same hunk (comment *text* elsewhere in the file is not a finding) |
| `servlet-request-attribute-namespace` | string constants naming EE classes in any EE API — servlet request attributes (`"javax.servlet.request.X509Certificate"`), WebSocket endpoint keys (`"javax.websocket.server.ServerContainer"`), JMS destination types, etc. Name is historical; scope is any `javax.*` EE-class string literal |
| `jakarta-ws-rs-application-servlet-name` | `servlet-name`/`class-name` string values like `javax.ws.rs.core.Application` in `web.xml` — **phase `config`** (file-kind principle: the affected file is a descriptor; lands in the descriptor's change-set) |
| `jms-destination-type-namespace` | activation-config/string values naming EE interfaces, e.g. `javax.jms.Queue` → `jakarta.jms.Queue` in descriptors |

### Build system (dependency-map; phase `build-system`)

| slug | covers |
|------|--------|
| `jboss-eap-bom-rename` | `jboss-eap-jakartaee8[-with-tools]` → `jboss-eap-ee[-with-tools]` (also pattern-map row — report once, this slug) |
| `version-server-bom-update` | `version.server.bom` → `>= 8.0.0.GA-redhat-00009` (config-map row; **phase `build-system`**, not config) |
| `jboss-<spec>-spec-replace` | JBoss spec artifact swaps; in use: `jboss-annotations-spec-replace`, `jboss-ejb-spec-replace`, `jboss-servlet-spec-replace`, `jboss-jsf-spec-replace`, `jboss-jsp-spec-replace`, `jboss-jaxrs-spec-replace`, `jboss-jaxb-spec-replace`, `jboss-transaction-spec-replace`, `jboss-jaxws-spec-replace`, `jboss-jms-spec-replace`, `jboss-websocket-spec-replace`, `jboss-batch-spec-replace`, `jboss-interceptors-spec-replace`, `jboss-concurrency-spec-replace` |
| `jbossxts-jakarta-replace` | XTS coordinate: **verified unchanged in EAP 8** (`org.jboss.narayana.xts:jbossxts`, classifier `api`, BOM-managed) — verify-only, no edit; the hypothesized `jbossxts-jakarta` artifact does not exist (phase `build-system`) |
| `jsr181-api-replace` | `javax.jws:jsr181-api` removal (merged into Jakarta XML WS 4.0) |
| `hibernate-jpamodelgen-rename` | groupId `org.hibernate` → `org.hibernate.orm` |
| `com-sun-activation-replace` | `com.sun.activation` → `jakarta.activation` coordinate |
| `com-sun-mail-replace` | `com.sun.mail:jakarta.mail` → `jakarta.mail:jakarta.mail-api` (derived, mail run) |
| `taglibs-standard-spec-replace` | `org.apache.taglibs:taglibs-standard-spec` → `jakarta.servlet.jsp.jstl:jakarta.servlet.jsp.jstl-api` |
| `taglibs-standard-impl-replace` | `org.apache.taglibs:taglibs-standard-impl` → `org.glassfish.web:jakarta.servlet.jsp.jstl` — **execute-verified: not BOM-managed, pin explicitly** (`3.0.0.redhat-00002` resolves) |
| `javax-transitive-leakage` | `javax.*` EE artifact pulled transitively at compile, test, **or provided** scope (state the scope in the message; category `potential`; runtime-only leakage via a frozen parent/BOM may alternatively be an Open Question) |
| `javax-ee-coordinate-replace` | Plain `javax.*` EE API dependency coordinates (`javax.servlet:javax.servlet-api`, `javax.enterprise:cdi-api`, …) → `jakarta.*` equivalents (dependency-map Jakarta EE Namespace section; umbrella slug — per-artifact slugs not required) |
| `spring-javax-ee10-blocker` | Spring 5.x (javax-based) artifacts/config on a Jakarta EE 10 container — **runtime-proven boot failure** (`ClassNotFoundException: javax.persistence.EntityManagerFactory`); requires an owner strategy decision frozen as an execute-blocking Open Question, never an advisory note |
| `eap-client-bom-replace` | EAP 7 client BOMs (`wildfly-jaxws-client-bom`, `wildfly-jms-client-bom`, …) → EAP 8 equivalent (verify coordinate per dependency-map row) |
| `log4j1-removal` | `log4j:log4j` dependency and `log4j.properties`/`log4j.xml` config |
| `compiler-release-update` | `maven.compiler.source`/`target` < 11 in the POM chain — Jakarta EE 10 requires a JDK 11 baseline (frozen-scope: coordinate with the parent-POM update; phase `build-system`) |
| `hibernate-orm-6` / `hibernate-search-6` | ORM/Search 5 → 6 upgrades |

### Config (config-map; phase `config` unless noted)

| slug | covers |
|------|--------|
| `web-xml-namespace-update` | `web.xml` namespace + version → Jakarta EE 10 / Servlet 6.0 |
| `persistence-xml-namespace-update` | `persistence.xml` namespace + version → 3.1 |
| `faces-config-namespace-update` | `faces-config.xml` namespace + version |
| `beans-xml-namespace-update` | `beans.xml` namespace + version (see CDI discovery row for mode) |
| `ejb-jar-xml-namespace-update` | `ejb-jar.xml` namespace + version |
| `jaxb-binding-namespace-update` | JAXB binding file namespace |
| `batch-job-xml-namespace-update` | `META-INF/batch-jobs/*.xml` job descriptor namespace/version (Jakarta Batch 2.1) |
| `handler-chains-xml-namespace-update` | JAX-WS `handler-chains.xml` descriptor namespace → `https://jakarta.ee/xml/ns/jakartaee`. **Execute-verified target** (wsat-simple): schemaLocation `https://jakarta.ee/xml/ns/jakartaee/jakartaee_web_services_metadata_handler_3_0.xsd`, `version="3.0"` — verified against the resolved `jboss-jakarta-xml-ws-api_4.0_spec` jar |
| `jws-removal` | `javax.jws.*` (JSR-181) annotations removed — `jsr181-api` dependency deleted; code moves to JWS 4.0 / jakarta. Cross-reference: the **dependency deletion** reports under `jsr181-api-replace`, the code-side namespace moves under `javax-to-jakarta-namespace` — `jws-removal` is the umbrella; don't double-report the same hunk at plan stage |
| `resteasy-client-builder-impl` | RESTEasy 6: `ResteasyClientBuilder` is abstract — direct instantiation must use `org.jboss.resteasy.client.jaxrs.internal.ResteasyClientBuilderImpl` (gate-verified in resteasy-jaxrs-client via `javap` against the resolved 6.2.4 jar) |
| `wildfly-clustering-service-api-verify` | HA/clustering service API: `ActiveServiceSupplier`/`PassiveServiceSupplier` removed in EAP 8 (jar-verified) — replacement via `ServiceBuilder.requires(POLICY)` + `ChildTargetService`; querying services track the `Singleton` service (execute-verified in ha-singleton-service) |
| `jaxws-client-url-unchanged` | JAX-WS client endpoint URLs (`Service.create(wsdlLocation, …)`) are **unchanged in EAP 8** — verify-only, no edit (distinct from EJB remote JNDI scheme changes, which do change) |
| `jms-destination-definition-verify` | `@JMSDestinationDefinition` under JMS 3.1: deprecated (compiles with warning) — verify-only; confirm destination creation behavior still works at runtime in the verify stage (no mechanical edit exists) |
| `ironjacamar-ds-xml-verify` | `*-ds.xml` (IronJacamar) deployment descriptor support/namespace in EAP 8 — category `potential`. **Offline evidence procedure (execute-verified):** check the target server home's modules for `org/jboss/ironjacamar/{api,impl,jdbcadapters}` and the `-ds.xml` parser presence in `org.jboss.as.connector`. **Stronger evidence (spring-greeter, 6th independent check):** the EAP 8.1 parser (`DsXmlParser`) makes **zero `getNamespaceURI` calls** and the legacy namespace string is absent from every connector/ironjacamar jar — parsing is namespace-agnostic, so leaving a legacy `-ds.xml` in place is safe pending runtime acceptance |
| `cdi-bean-discovery-default` | empty `beans.xml` discovery default change (only when the descriptor is empty or synthesized) |
| `picketbox-to-elytron` | PicketBox/vault/legacy security-realm constructs → Elytron |
| `picketlink-to-keycloak` | PicketLink → Keycloak |
| `https-listener-security-realm-to-ssl-context` | Undertow listener/http-invoker legacy realm → Elytron |
| `jboss-ejb-client-properties-to-wildfly-config` | `jboss-ejb-client.properties` → `META-INF/wildfly-config.xml` (unified Elytron client config) |
| `hornetq-to-artemis` | HornetQ descriptors/clients → Artemis |
| `messaging-auto-create-defaults` | `auto-create-jms-queues`/`-topics` deprecated attributes (potential/testing) |
| `embedded-activemq-galleon-layer` | embedded broker Galleon layer (potential/testing) |
| `jboss-web-xml-namespace-update` | `jboss-web.xml` namespace/schema update — including the legacy **DOCTYPE** form (no schema URL to rewrite: remove DOCTYPE, add jakarta ns; see config-map row) |
| `security-domain-design` | Legacy security domain → Elytron **design decisions** (realm type, role-mapper, property-file handling, CLI batch availability) — plans pre-carry these as execute-blocking Open Questions; never improvise a shape no row covers |
| `iiop-openjdk-verify` | IIOP/JTS constructs (`corbaname:iiop` lookups, `urn:iiop` bindings, `iiop-openjdk` CLI attributes, port 3628) — compile side resolved, runtime/config verify-only. Wrinkle: EAP 8.1 default config lacks the `iiop-openjdk` extension — a CLI script can target a subsystem the server doesn't have by default |
| `modcluster-config-path-update` | mod_cluster legacy constructs: `/mod-cluster-config=configuration` → `/proxy=default`, `proxy-list` → `proxies`, `connector` → `listener` (config-map + pattern-map rows) |
| `ejb-remote-port-scheme-update` | EJB remote endpoint: `remote://host:4447` → `http-remoting://host:8080` (port + scheme; applies to properties, XML, and Java client code) |

### Code patterns / additional (pattern-map; phase per row)

| slug | covers |
|------|--------|
| `eap-maven-plugin-provisioning` | wildfly-maven-plugin → eap-maven-plugin (potential) |
| `resteasy-add-charset` | `resteasy.add.charset` default change (config-map row; deployment-level behavioral — anchor at `web.xml` root, no codeSnip; derived, logging-tools run) |
| `resteasy-produces-consumes-required` | REST endpoints missing `@Produces`/`@Consumes` (testing) |
| `resteasy-interceptor-replace` | PreProcessInterceptor/MessageBodyWriterInterceptor/ClientRequest replacements |
| `stateful-ejb-behavioral-change` | `@Stateful` behavior under load (potential/testing) |
| `wildfly-lazy-module-loading` | lazy classloading risk for implicit module deps (potential/testing) |
| `faces-bean-annotations-replace` | `javax.faces.bean.*` ManagedBeans → CDI `@Named` + scope (Faces 4.0 removals) |
| `application-client-xml-namespace-update` | `application-client.xml` namespace + version (Jakarta EE 10, version 11) |
| `serviceloader-file-rename` | `META-INF/services/javax.*` provider-configuration files renamed to `jakarta.*` (file name is the contract) |
| `ejb3-cache-passivation-store-rename` | EJB3 subsystem `cache`/`passivation-store` CLI attributes → EAP 8 naming (infinispan-backed) |
| `undertow-response-headers-removed` | Undertow `response-header` filter values removed/not supported in EAP 8. **Decision rule:** values that are EAP 8 *defaults* (e.g. `Server`, `X-Powered-By` headers now suppressed) are **dropped from CLI/config with static evidence recorded**; custom values are re-verified against a running EAP 8 server in the verify stage before deciding drop vs replace |
| `facelets-taglib-uri-update` | Facelets `xmlns` taglib URIs `http://java.sun.com/jsf/*` in `*.xhtml` views → `jakarta.faces.*` (Faces 4.0) |
| `jstl-taglib-uri-update` | JSTL taglib URIs `http://java.sun.com/jsp/jstl/*` in `*.jsp`/`*.taglib.xml` → `jakarta.tags.*` (Jakarta JSTL 3.0; separate from the Facelets row — hits JSP apps) |
| `resteasy-jackson-provider-removal` | RESTEasy 3.x `resteasy-jackson-provider` (Jackson 1.x) removed → `resteasy-jackson2-provider` or JSON-B |
| `jackson-annotations-1to2` | Jackson 1.x annotation package `org.codehaus.jackson.*` → `com.fasterxml.jackson.annotation.*` (code side of the provider removal) |
| `jaxb-impl-package-relocate` | JAXB implementation package `com.sun.xml.bind.*` → `org.glassfish.jaxb.runtime.*` (imports and Marshaller property constants) |
| `jboss-logging-annotations-relocate` | JBoss Logging annotations `org.jboss.logging.{Cause,Field,FormatWith,LoggingClass}` → `org.jboss.logging.annotations.*` (+ `jboss-logging-annotations` dependency) |
| `resteasy-jaxrs-replace` | `resteasy-jaxrs`/`resteasy-spring`/`resteasy-client` 3.x coordinates → RESTEasy 6 (`resteasy-core` family, verify BOM-managed) |
| `openshift-s2i-image-redesign` | S2I/OpenShift image + template rows — EAP 8 ships redesigned EAP S2I images; legacy `eap-7x` image streams/templates need replacement |
| `cxf-bus-strategy-default-change` | CXF bus strategy default change (behavioral, potential/testing) |
| `persistence-property-key-namespace` | `javax.persistence.*` property keys in persistence.xml (e.g. `javax.persistence.schema-generation.*`) → `jakarta.persistence.*` |
| `jaxrpc-removal` | JAX-RPC → Jakarta XML Web Services |
| `byteman-script-verify` | Byteman `.btm` crash-injection scripts: pointcuts binding `javax.*` EE classes need `jakarta.*` re-binding (verify-only, runtime validation in verify stage) |
| `jts-module-verify` | Narayana JTS module (`org.jboss.jts` / `narayana-jts-idlj`) unchanged in EAP 8.1 — verify-only, no edit (execute-verified: internal APIs intact) |
| `module-xml-javax-slots-verify` | server-side JBoss Modules `module.xml` files referencing `javax.api`/`javax.transaction.api` slots — both still exist in EAP 8.1; verify-only, re-verify per server version |
| `jboss-ejb3-xml-verify` | `jboss-ejb3.xml` JBoss EJB extensions descriptor: legacy default ns → jakarta.ee ns; subsystem URNs (`urn:clustering:*`, `urn:delivery-active:*`, `impl-version`, `urn:iiop`) are behavior constructs — verify-only, OQ-frozen, runtime in verify stage |
| `deployment-structure-namespace-verify` | `jboss-deployment-structure.xml`: `urn:jboss:deployment-structure:1.2` — **execute-verified (EAP 8.1):** server ships `jboss-deployment-structure-1_2.xsd` (evidence: server home schema directory) → accepted, no edit required. Offline evidence procedure: check the target server home's schema/ XSD set for the deployment-structure version |
| `singleton-deployment-descriptor-verify` | `singleton-deployment.xml` (`urn:jboss:singleton-deployment:1.0`) — **execute-verified (ha-singleton-deployment):** EAP 8.1 ships `docs/schema/singleton-deployment_1_0.xsd` with the exact targetNamespace and the descriptor validates against it → verify-only, no edit required. Offline evidence procedure: validate the descriptor against the server home's schema XSD |
| `deployment-overlay-cli-verify` | `deployment-overlay` CLI operations (add/binds): verify-only, runtime validation in verify stage — no offline CLI dry-run exists |
| `documentation-version-refs-update` | Prose artifacts (READMEs, docs) with statements made factually false by the migration: EAP version references, `EAP7_HOME` paths, stale Java-baseline claims, build commands referencing renamed coordinates, EAP 7 download links (phase `additional`, effort 1–2; provisioning-dependent prose is deferred on the provisioning OQ, never rewritten unsupervised) |
