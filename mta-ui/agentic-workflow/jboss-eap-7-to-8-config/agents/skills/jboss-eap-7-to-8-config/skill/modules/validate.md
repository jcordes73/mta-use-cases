# Phase: Validate

Prove the migrated configuration is structurally valid and boots. The steps that require an EAP 8 installation are conditional — the plan's inventory records whether they apply.

## Steps

### 1. XML validation gate

Run on every XML file changed in the Migrate phase:

```bash
xmllint --noout <file>
```

A namespace update that broke the document (wrong prefix, unclosed element, mismatched tag) fails here before any boot attempt.

### 2. CLI script validation

For each changed CLI script:
- With an EAP installation available: parse the script against an offline embedded server without executing writes:
  ```bash
  $JBOSS_HOME/bin/jboss-cli.sh --connect \
    --command='embed-server --admin-only=true, --std-out=discard' \
    --file=<script>
  ```
  Unknown operation addresses or attribute names surface as command failures.
- Without an installation: verify every operation address and attribute name in the script against `references/cli-map.md` and the migrated server config, and record the check in the plan.

### 3. Admin-mode boot (requires an EAP 8 installation)

Boot the migrated configuration without deploying applications:

```bash
$JBOSS_HOME/bin/standalone.sh -c standalone.xml --start-mode=admin-only
```

Confirm:
- Boot completes to `WFLYSRV0025` (started) with no `ERROR` and no migration-related `WARN` lines
- Migrated subsystems report Elytron configuration, not legacy security:
  ```
  /subsystem=elytron:read-resource
  ```
- No leftover legacy subsystem lines (`urn:jboss:domain:security`, PicketBox vault)

### 4. Interface-level checks (requires a running admin-mode instance)

- Datasources: `/subsystem=datasources/data-source=<name>:test-connection-in-pool`
- EJB remoting: client endpoint on port **8080** with `http-remoting://` (no `remote://…:4447`)
- Messaging: Artemis subsystem resource readable; `*-jms.xml` deployments accepted
- mod_cluster: `/subsystem=modcluster/proxy=default:read-resource` resolves (no `mod-cluster-config` path)
- HTTPS listener binds with the Elytron `applicationSSC` context

### 5. Report

Record every check and its result in the `## Verify` handoff section. A check that cannot run (no EAP 8 installation) is reported as skipped, never as passed.

## Failure handling

- Boot failures caused by a frozen construct (see change discipline in `SKILL.md`): record in `docs/plan.md` Notes and stop that change — do not improvise rewrites of unrelated subsystems to "make it boot".
- Unknown operation/attribute errors in CLI scripts: check `references/cli-map.md` first; if no row matches, record the script line as a finding (category `potential`) instead of guessing a replacement.
