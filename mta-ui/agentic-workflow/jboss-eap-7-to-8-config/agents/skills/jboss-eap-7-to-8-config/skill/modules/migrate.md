# Phase: Migrate

Apply the configuration mapping tables to the repository. Nothing outside a mapping row changes (see the change discipline in `SKILL.md`).

## Steps

1. Read `references/config-map.md` and `references/cli-map.md`
2. Apply them per file class below, following the phase order the inventory established.

### Server home: JBoss Server Migration Tool first

For a server home, run the tool before any manual edit — it auto-migrates most of the config:
```bash
./jboss-server-migration.sh -s $EAP_PREVIOUS_HOME -t $JBOSS_HOME
```

The tool automatically:
- Removes `org.jboss.as.security` extension and `urn:jboss:domain:security:2.0` subsystem
- Migrates `ManagementRealm` and `ApplicationRealm` to Elytron
- Migrates legacy security domain `other` to Elytron
- Preserves JDBC drivers and datasource configurations

**Manual steps after tool migration (the tool's documented non-coverage):**
- Verify `jboss-web-policy` and `jboss-ejb-policy` authorization — migration NOT supported by tool
- Verify JASPI (`authentication-jaspi`) — migration NOT supported by tool
- Migrate PicketBox vault to Elytron credential store; replace `${VAULT::...}` expressions
- Replace `keycloak` subsystem with `elytron-oidc-client` for OIDC

### Server configuration (`standalone.xml` / `domain.xml` / `host*.xml`) — manual

- Security: `urn:jboss:domain:security:2.0` subsystem removed → Elytron; security realms and domains migrated to Elytron equivalents
- Undertow: HTTPS listener `security-realm="ApplicationRealm"` → `ssl-context="applicationSSC"`; http-invoker `security-realm` → `http-authentication-factory="application-http-authentication"`; custom Catalina valves in `jboss-web.xml` → Undertow handlers
- mod_cluster: `/subsystem=modcluster/mod-cluster-config=configuration` → `/proxy=default`; `proxy-list` → `proxies`; `connector` → `listener`; `ssl=configuration` → Elytron SSL config
- EJB subsystem: `cache`/`passivation-store` → `simple-cache`/`distributable-cache` + `distributable-ejb`; `idle-timeout` removed
- Messaging: `check-for-live-server` default changed; HornetQ deployment namespace → ActiveMQ Artemis in `*-jms.xml` (`<hornetq-server>` → `<server>`)
- CDI `beans.xml`: empty beans.xml defaults to `annotated` in CDI 4.0 — add `bean-discovery-mode="all"` to preserve EAP 7 behavior
- XML descriptor namespaces: `web.xml`, `ejb-jar.xml` → `https://jakarta.ee/xml/ns/jakartaee`; `persistence.xml` → `https://jakarta.ee/xml/ns/persistence`, version `3.1`; JAXB bindings → `https://jakarta.ee/xml/ns/jaxb`
- ServiceLoader: rename `META-INF/services/javax.*` → `META-INF/services/jakarta.*`
- EJB client: `jboss-ejb-client.properties` port `4447` → `8080`; `remote://` → `http-remoting://`; prefer `META-INF/wildfly-config.xml`

### CLI scripts (`*.cli`, batch files)

Apply `references/cli-map.md`: management-operation addresses and attribute names that changed (mod_cluster path, EJB cache stores, security→Elytron resource operations), `${VAULT::...}` expressions → Elytron credential-store references, and `remote://host:4447` connect endpoints → `http-remoting://host:8080`. Migrate scripts in place, one operation per mapping row; do not rewrite scripts into new idioms.

3. Run the validation gate

## Validation gate

See `SKILL.md` — `xmllint --noout` on every changed XML, CLI parse check, admin-mode boot when an EAP 8 home is available.
