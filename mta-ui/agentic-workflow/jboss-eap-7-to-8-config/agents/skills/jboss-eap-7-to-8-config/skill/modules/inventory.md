# Phase: Inventory

Enumerate the repository's configuration surface before touching anything. The inventory determines which later steps apply and whether the JBoss Server Migration Tool can be used.

## Steps

1. Classify the repository:
   - **Server home** — contains `bin/` (incl. `jboss-server-migration.sh` usage is possible), `standalone/configuration/`, `modules/` → the **JBoss Server Migration Tool** is the primary migration path (see `modules/migrate.md`).
   - **Config checkout** — bare configuration files/scripts without a server home (e.g. GitOps-managed config, Docker config overlays) → manual migration only, driven by the mapping tables.
   - **Mixed** — config plus application descriptors; migrate config here, descriptors per the mapping rows.

2. Inventory the configuration files present, and for each record: file, subsystems it declares, whether any mapping row in `references/config-map.md` or `references/cli-map.md` matches:
   - Server config: `standalone.xml`, `standalone-*.xml` (ha, full, full-ha), `domain.xml`, `host.xml`, `host-slave.xml`, `host-master.xml`
   - CLI scripts: `*.cli`, batch files fed to `jboss-cli.sh --file=`, embedded `:operation` lists in deployment tooling
   - EE descriptors: `web.xml`, `ejb-jar.xml`, `persistence.xml`, `beans.xml`, `application-client.xml`, `jboss-web.xml`, `jboss-ejb3.xml`, `*-jms.xml`, JAXB binding files (`*.xjb`)
   - Client config: `jboss-ejb-client.properties`, `META-INF/wildfly-config.xml`
   - ServiceLoader: `META-INF/services/javax.*` files

3. Note the **EAP source version** (from the config namespace versions, e.g. `urn:jboss:domain:10.0`) and whether an EAP 8 installation is available for the validation gate — record both in the plan, they decide which validation steps apply.

4. Identify items **out of scope** and say so in the plan: Java sources, Maven POMs, and application code are not covered by this skill (use `jboss-eap-7-to-8` for those); also list anything no mapping row covers (e.g. custom extensions, third-party subsystems) as "not covered — verify manually".

## Output

A `## Configuration inventory` section in `docs/plan.md`: repository classification, per-file subsystem table, matched migration items, out-of-scope list, and which validation steps will be possible.
