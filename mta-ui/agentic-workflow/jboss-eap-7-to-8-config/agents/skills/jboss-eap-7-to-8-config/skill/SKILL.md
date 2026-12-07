---
name: jboss-eap-7-to-8-config
description: Migrates JBoss EAP 7.x server configuration repositories to JBoss
  EAP 8.0. Use when the repository carries server configuration (standalone.xml,
  domain.xml, host.xml), CLI scripts, or EE deployment descriptors without a
  buildable Maven application — for full applications, use the jboss-eap-7-to-8
  skill instead.
license: Apache-2.0
metadata:
  source: jboss-eap-7
  target: jboss-eap-8
  language: xml
  build_tool: "none: xmllint validation, JBoss Server Migration Tool, admin-mode boot"
  guide_url:
    - https://docs.redhat.com/en/documentation/red_hat_jboss_enterprise_application_platform/8.0/html-single/migration_guide/index
    - https://docs.redhat.com/en/documentation/red_hat_jboss_enterprise_application_platform/8.0/html/using_the_jboss_server_migration_tool/assembly_migrate-configs-to-current-version-server-migration-tool_server-migration-tool
    - https://developers.redhat.com/articles/2022/12/15/how-migrate-apps-jboss-eap-7x-jboss-eap-8-beta
  generated_by: migration-skills-generator
  derived_from: jboss-eap-7-to-8
  generated_at: 2026-12-07T00:00:00Z
---

# JBoss EAP 7 to 8 Configuration Migration

**Prerequisite:** Upgrade to JBoss EAP 7.4 (latest patch) before migrating to EAP 8.0. If running EAP 6 or earlier, you must first migrate to EAP 7.4.

**Prerequisite:** Migrate from PicketBox legacy security to the Elytron security subsystem before upgrading. PicketBox and PicketLink are fully removed in EAP 8.

This skill is the **configuration-repository variant** of `jboss-eap-7-to-8`: it migrates the server-configuration surface of EAP 7.4 to EAP 8.0 — `standalone.xml`/`domain.xml`/`host.xml`, CLI scripts and batch files, EE deployment descriptors (`web.xml`, `ejb-jar.xml`, `persistence.xml`, `beans.xml`, `*-jms.xml`, `jboss-web.xml`), EJB client properties, JAXB binding files, and `META-INF/services` entries. It assumes **no Maven build** exists in the repository; validation is XML linting, CLI-script parsing, and (when an EAP 8 installation is available) an admin-mode boot of the migrated configuration.

The migration items are the 29 configuration items of the parent skill's config map, plus a dedicated CLI-script mapping. Java-source, Maven-dependency, and testing phases are intentionally absent.

## Phases

Execute in order. After each phase, run the validation gate and stop if it fails.

1. **Inventory** — Enumerate the configuration surface before touching anything: which server config files, which subsystems, which CLI scripts, which descriptors, whether this is a server home (run the JBoss Server Migration Tool) or a bare config checkout (manual migration). Module: `modules/inventory.md`

2. **Migrate** — Apply every applicable row of `references/config-map.md` (the parent skill's 29-item configuration mapping: security→Elytron, Undertow HTTPS/http-invoker, mod_cluster, EJB subsystem/cache changes, messaging, CDI `beans.xml`, XML descriptor namespaces, ServiceLoader renames, EJB client properties) and `references/cli-map.md` (CLI-script equivalents: management-operation paths, `write-attribute` targets, vault→credential-store). For server homes, run the JBoss Server Migration Tool first and handle its documented non-coverage manually. Module: `modules/migrate.md`, References: `references/config-map.md`, `references/cli-map.md`

3. **Validate** — XML-validation gate on every changed file, CLI-script parse check, and (when available) an admin-mode boot of the migrated configuration against EAP 8 plus interface-level checks (Elytron realm, datasource test-connection, EJB remoting on port 8080, messaging). Module: `modules/validate.md`

## How to use

Load each phase's module when starting that phase. Each module references mapping tables in `references/` — apply every row in the relevant table to the repository. Use the before/after examples as guides for each transformation.

## Change discipline (applies to every phase)

Make the **minimal diff each migration item requires** — nothing more:

- Touch only files and constructs a migration item (phase module or mapping row) names. **Unrelated subsystems and attributes are frozen** — do not "modernize" logging formats, rename socket bindings, reorder extensions, or clean up whitespace that no mapping row calls out.
- Do NOT re-sort, reformat, or whitespace-normalize XML files. Keep the diff minimal: one subsystem/attribute change per mapping row, preserving the file's existing formatting, ordering, and indentation.
- Do NOT remove a subsystem that only *looks* legacy — removal only for the items listed in the mapping tables (e.g. `urn:jboss:domain:security:*`, PicketBox vault).
- CLI scripts are migrated in place, one operation per mapping row; do not rewrite scripts into new idioms.
- If a boot or validation failure seems to require touching a frozen construct, do not change it silently: record the conflict in `docs/plan.md` under Notes and stop that change.

Rationale: server configuration is operational state — gratuitous changes make the diff unauditable against the production baseline and can silently alter behavior the mapping tables do not cover.

## Validation gate

After completing each phase:
1. Run `xmllint --noout` on every XML file changed in that phase (config files, descriptors, binding files).
2. If CLI scripts were changed, parse-check each script (`jboss-cli.sh --file=<script> --command-timeout=...` against an offline `embed-server` when an EAP installation is available; otherwise verify operation addresses against `references/cli-map.md`).
3. If an EAP 8 installation is available, boot the migrated configuration in admin-only mode (`./standalone.sh --start-mode=admin-only`) and confirm the boot log is free of `ERROR`/`WARN` for migrated subsystems.
4. If validation fails, fix the issue before proceeding. If you cannot fix it, stop and report to the user.

## Report planning findings to the MTA Hub (plan stage only)

This step belongs to **planning only** — run it once `docs/plan.md` has
been written, never during the execute or verify stages.

While building the plan you identified which of this skill's migration
items (phase modules and mapping rows) apply to the repository's
configuration. Every applicable item is a **finding**: the exact change
needed, in the exact file, with its phase. Report them to the MTA Hub so
they appear as first-class issues in the application's Issues view —
alongside the static-analysis findings the plan was grounded in.

1. Collect the findings into a JSON file at `/tmp/eap-findings.json` — a
   list of objects, one per (migration item, affected file) pair:
   ```json
   [
     {
       "rule": "picketbox-to-elytron",
       "name": "legacy security subsystem",
       "description": "EAP 8 removes PicketBox/PicketLink; the security subsystem must become Elytron.",
       "file": "standalone/configuration/standalone.xml",
       "line": 210,
       "codeSnip": "<subsystem xmlns=\"urn:jboss:domain:security:2.0\">\n  <security-domains>\n    <security-domain name=\"other\" cache-type=\"default\">",
       "message": "EAP 8 removed the legacy security subsystem: migrate the security-domain configuration to Elytron (security-domain `other` maps to an Elytron security-domain with a aggregate-realm).",
       "category": "mandatory",
       "effort": 5,
       "phase": "migrate"
     }
   ]
   ```
   Field rules:
   - `rule` (mandatory) — short slug for the migration item, e.g.
     `picketbox-to-elytron`, `undertow-https-ssl-context`,
     `modcluster-proxy-path`, `hornetq-deployment-namespace`. Derive it
     from the phase module or mapping row; keep it stable and lowercase.
   - `file` (mandatory) — the affected file, relative to the repository
     root. If `/tmp/konveyor/hub-report/app-path` exists, prefix every
     path with it (`<app-path>/<relative path>`) — the Hub record is
     authoritative for the application's location in the checkout.
   - `line` — the 1-based line number of the first affected line in the
     file. Include it whenever you know it.
   - `codeSnip` — a verbatim excerpt (a few lines) of the offending
     configuration or script **as it exists today**, copied exactly from
     the file. This is what the Issues view shows under the finding,
     mirroring the static analyzer's code snippets — do not paraphrase,
     summarize, or include the fixed version.
   - `message` — the file-specific reason and required change, in the
     static-analysis message style: state **why** EAP 8 forces the
     change (grounded in the phase module or mapping row) and **what**
     to change. One sentence is enough.
   - `description` — the rule-level reason, shared by all incidents of
     this rule: why EAP 8 requires this migration item.
   - `category` — `mandatory` for breaking-change items (the default),
     `potential` for advisory ones.
   - `phase` — the skill phase the item belongs to (`inventory`,
     `migrate`, `validate`).
   - `name`, `effort` — fill from the plan; do not invent values you
     did not determine while planning.
2. ALWAYS run the deterministic reporter once the findings file exists —
   do **not** decide yourself whether Hub reporting applies (the token
   file's presence is the decision, and the model has historically gotten
   that wrong). The script makes the decision and no-ops safely (exit 0)
   when the run is not provisioned for reporting or when there are no
   findings:
   ```bash
   python3 /usr/local/bin/eap-config-hub-report.py --findings /tmp/eap-findings.json
   ```
   It reads the Hub URL, application ID and bearer token from
   `/tmp/konveyor/hub-report/` (provisioned by this image's entrypoint).
   With zero findings, still write the file (as `[]`) and run the
   reporter — it prints "no planning findings" and exits 0.
3. Record the outcome in `docs/plan.md` (a `## Hub reporting` section)
   and the handoff, verbatim from the script's output:
   - `reported to the MTA Hub as analysis <id>` (when it printed the JSON
     with an `analysis_id`), or
   - `hub reporting skipped: <the script's line>` (no token / no findings).
4. If the POST fails, report the error in the plan and continue — the
   git-committed plan still carries the findings.

Never hand-write the analysis manifest YAML — the reporter owns the
format.
