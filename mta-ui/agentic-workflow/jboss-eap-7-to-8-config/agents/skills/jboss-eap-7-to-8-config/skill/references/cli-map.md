# CLI Map — JBoss EAP 7 to 8 (CLI scripts and batch files)

Management-operation equivalents of the configuration changes in `config-map.md`, for repositories that carry `*.cli` scripts, batch files, or embedded operation lists. Each row's `source_section` resolves via `sources.md`.

| old_operation | new_operation | file_context | notes | source_section |
|---|---|---|---|---|
| `/subsystem=modcluster/mod-cluster-config=configuration:...` | `/subsystem=modcluster/proxy=default:...` | *.cli | mod_cluster resource path renamed; rewrite every operation address in scripts | mod_cluster Changes |
| `/subsystem=modcluster/...:write-attribute(name=proxy-list,...)` | `:write-attribute(name=proxies,...)` with outbound socket-binding list | *.cli | `proxy-list` attribute removed; `proxies` takes a list of outbound socket binding names | mod_cluster Changes |
| `/subsystem=modcluster/...:write-attribute(name=connector,...)` | `:write-attribute(name=listener,...)` | *.cli | `connector` attribute removed; use `listener` | mod_cluster Changes |
| `/subsystem=modcluster/.../ssl=configuration:...` | Elytron SSL context resource operations (`/subsystem=elytron/server-ssl-context=...`) | *.cli | legacy mod_cluster SSL resource replaced by Elytron; scripts provisioning it need Elytron equivalents | mod_cluster Changes |
| `/subsystem=security/...` (all operations) | `/subsystem=elytron/...` equivalents | *.cli | legacy security subsystem removed; realm/domain operations map to Elytron resources (security-domain, security-realm → identity/realms/security-domains resources) | Security Subsystem |
| `:write-attribute(value="${VAULT::...}")` | Elytron credential-store operations + expression `${CREDENTIAL_STORE::...}` | *.cli | PicketBox vault expressions no longer resolve; scripts must reference an Elytron credential store (create it in the same script if absent) | Security Subsystem |
| `/subsystem=ejb3/cache=...` | `/subsystem=ejb3/simple-cache=...` (non-distributable) | *.cli | deprecated resource renamed | EJB Subsystem Changes |
| `/subsystem=ejb3/passivation-store=...` | `/subsystem=ejb3/distributable-cache=...` + `/subsystem=distributable-ejb:...` | *.cli | distributable SFSB config split across two subsystems; `idle-timeout` writes removed (lazy passivation via `max-size` only) | EJB Subsystem Changes, Infinispan Changes |
| `/subsystem=undertow/server=.../https-listener=...:write-attribute(name=security-realm,value=ApplicationRealm)` | `:write-attribute(name=ssl-context,value=applicationSSC)` | *.cli | HTTPS listener TLS config moved to Elytron | Undertow Changes |
| `/subsystem=undertow/server=.../http-invoker=...:write-attribute(name=security-realm,value=ApplicationRealm)` | `:write-attribute(name=http-authentication-factory,value=application-http-authentication)` | *.cli | http-invoker auth moved to Elytron | Undertow Changes |
| `/subsystem=keycloak/...` | `/subsystem=elytron-oidc-client/...` | *.cli | Keycloak adapter subsystem replaced by native Elytron OIDC; secure-deployment operations map to `elytron-oidc-client` resources | OIDC Migration |
| `connect remote://<host>:4447` (client config writes) | client endpoints `http-remoting://<host>:8080` | *.cli, jboss-ejb-client.properties writes | EJB remote connector scheme/port changed; applies to scripts writing client configuration, not management `connect` (management stays on the controller port) | EJB Client Changes |
| `*:write-attribute(name=server-header,...)` / `name=x-powered-by-header` | removed — delete these operations | *.cli | headers removed since EAP 7.2; ops referencing the removed filter-refs fail on EAP 8 | Undertow Changes |

Notes:
- Legacy `:composite` blocks mixing old and new addresses fail as a whole — split them so migrated operations are individually verifiable.
- Scripts that also target resources no mapping row covers (custom extensions, third-party subsystems) are **not covered** — flag them in the plan for manual verification instead of guessing.
