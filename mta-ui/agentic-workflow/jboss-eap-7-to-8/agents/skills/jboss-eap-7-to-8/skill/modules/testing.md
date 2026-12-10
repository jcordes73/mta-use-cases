# Phase: Testing Migration

Update test code for Jakarta EE namespace and EAP 8 behavioral changes.

## Steps

1. Read `references/api-map.md` — apply all `javax.*` → `jakarta.*` changes to test source directories
2. Read `references/pattern-map.md` — filter for test-relevant rows

### Jakarta namespace in tests
- Apply the same `javax.*` → `jakarta.*` import migration to all test classes
- Update test resource files (`test-persistence.xml`, `test-web.xml`, `beans.xml` in test resources) with new namespaces
- Update Arquillian deployment descriptors if using Arquillian

### CDI bean discovery in tests
- Test `beans.xml` files (e.g., `src/test/resources/META-INF/beans.xml`) must also be updated
- If empty, add `bean-discovery-mode="all"` or add CDI annotations to test beans
- **Canonical replacement content** for the `EmptyAsset.INSTANCE` swap (keep
  imports/namespace consistent — Jakarta CDI 4.0):
  ```xml
  <?xml version="1.0" encoding="UTF-8"?>
  <beans xmlns="https://jakarta.ee/xml/ns/jakartaee"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="https://jakarta.ee/xml/ns/jakartaee
                             https://jakarta.ee/xml/ns/jakartaee/beans_4_0.xsd"
         version="4.0" bean-discovery-mode="all"/>
  ```
- Swapping `EmptyAsset.INSTANCE` for an explicit `StringAsset` beans.xml orphans
  the `org.jboss.shrinkwrap.api.asset.EmptyAsset` import — removing that now-unused
  import is **part of this item**, not an opportunistic edit

### Security testing
- Remove any test setup using PicketBox or PicketLink APIs
- Update security test configuration to use Elytron security domains
- Update JAAS login module tests to use `jaas-realm` configuration

### Hibernate testing
- Update HQL queries in tests for Hibernate ORM 6 syntax changes
- Update Criteria API usage in tests
- Verify entity mapping changes

### Integration test deployment
- Ensure Arquillian or other integration test frameworks use EAP 8-compatible versions
- Update `arquillian.xml` container configuration for EAP 8
- Verify test datasource connectivity against EAP 8

### When no EAP 8 server is provisioned

The full test suite (`mvn test`, Arquillian ITs) needs a running server.
Without one, the testing phase degrades gracefully — never block the run:

- Apply all **static** test items (imports, descriptors, test-archive
  fixes) and record them `applied, runtime verification pending (no server)`.
- Run `mvn compile` as the gate. `mvn test-compile` failures caused by the
  `maven-compiler-plugin:3.8.1-jboss-1` test-classpath drop (see
  `modules/execute.md`) are the known toolchain bug, not a test defect —
  a control compile (`javac --release 11` against the
  `dependency:build-classpath` test classpath **plus the module's own
  `target/classes`** — module-internal imports need it on the classpath)
  proves the sources sound.
- Record what **static** evidence was gathered (BOM-managed versions of
  junit/arquillian/validator via `dependency:tree`, datasource descriptor
  well-formedness, `@Produces`/`@Consumes` declarations).
- If a server home exists on disk but starting it is out of scope, record
  `untestable-with-server-available` and name the server home — the verify
  stage picks it up.

### `@Stateful` EJB tests
- Add load tests for `@Stateful` EJBs if used — behavioral changes under concurrent access
- Test `SessionScoped` injection in `RequestScoped` stateful beans
- Test extended persistence contexts in `@Stateful` beans

3. Run the full test suite

## Build gate

Run `mvn test`. Test failures may indicate:
- Remaining `javax.*` imports in test code
- CDI bean discovery failures from empty `beans.xml`
- Hibernate 6 query syntax incompatibilities
- Security configuration mismatches after Elytron migration
