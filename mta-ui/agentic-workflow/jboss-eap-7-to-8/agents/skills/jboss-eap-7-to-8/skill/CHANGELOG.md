# Changelog — jboss-eap-7-to-8 skill

All notable skill revisions. The gap ledger (`references/gap-ledger.md`)
records per-row provenance; entries are folded from it here at revision
time (folded ledger rows are kept, pruned only at a major revision).

## 2.0.0 — 2026-12-10

Structural revision folding 18 campaign-earned gap-ledger rows plus four
new capabilities. No breaking changes to the findings JSON schema.

### Added

- **Deterministic planning scanner** (`scripts/eap-scan.py` +
  `scripts/scan-patterns.json`): the planning map-coverage greps as data;
  run first during planning, then review/extend its output. Eliminates the
  proven blind-spot variance (conditional scans forgotten, view-layer
  scans missed).
- **Scanner regression set** (`testdata/` + `scripts/run-tests.py`):
  broken-app fixtures per rule class, a clean-app false-positive guard,
  and an expected-findings manifest asserted in both directions. Adding a
  pattern or map row now requires a fixture + manifest entry in the same
  change.
- **Multi-module runbook** (`modules/multi-module.md`): topological
  migration order for reactors, per-module change-sets, gate strategy,
  shared-parent vs shared-library-module ownership, and the
  `dependency:tree`-from-aggregate rule.
- **Commit-per-change-set discipline** (`modules/execute.md`): base
  commit recorded at run start, one commit per gate-passed change-set —
  the unwind mechanism that prevents `websocket-hello`-style
  half-migrated trees.
- **Plan `Run status` field** (`modules/planning.md` template +
  `modules/execute.md`): `planned (not started)` → `in progress` →
  `completed` / `aborted (reverted)`; an abandoned plan can no longer be
  mistaken for applied work.
- New map rows: JSTL taglib URIs (`jstl-taglib-uri-update`), Spring 5.x
  EE-10 blocker (`spring-javax-ee10-blocker`, runtime-proven),
  legacy-security design-decision row (`security-domain-design`),
  IIOP/JTS verify rows (`iiop-openjdk-verify`), `jboss-web.xml` DOCTYPE
  form, generic EE descriptor-namespace row, `@JMSDestinationDefinition`
  verify note.
- New canonical slugs: `jstl-taglib-uri-update`,
  `spring-javax-ee10-blocker`, `security-domain-design`,
  `iiop-openjdk-verify`, `jboss-web-xml-namespace-update`,
  `javax-ee-coordinate-replace`, `modcluster-config-path-update`,
  `ejb-remote-port-scheme-update`, `jackson-annotations-1to2`,
  `jaxb-impl-package-relocate`, `jboss-logging-annotations-relocate`.
- Jakarta EE 10 XSD provisioning checklist (`modules/config.md`).

### Changed

- **Hub-reporting procedure moved from `SKILL.md` to
  `modules/planning.md`** — execute/verify runs no longer load (and must
  resist acting on) a planning-only procedure. Findings path
  parameterized as `<findings-path>` (campaign convention:
  `/tmp/opencode/eap-findings-<app>.json`; default `/tmp/eap-findings.json`).
- **`dependency-map.md` schema normalized**: `new_artifact` holds pure
  target coordinates; verdicts, BOM-management facts, pins, and evidence
  live in `notes`/`version_constraint` (conventions documented in the map
  header).
- Planning: mandatory effective-compiler-level check (inherited values
  count); Spring hard-blocker gate; verified provisioning coordinates
  recorded in plans; client-BOM findings pre-state the no-edit outcome;
  expected-green notes must state coupling explicitly; OQ-dependent
  riders isolated from mandatory change-sets; multi-module pointer.
- Execute: gate-outcomes-vs-item-statuses convention (unrelated breaks do
  not fail items); `gate: n/a (smoke test)` vocabulary; merged
  change-set `N files` disambiguation; `evaluated, deferred` evidence
  template; doc rows included in the plan-amendment path.
- Verify: proposed minimal Hub verification-outcome round-trip recorded
  for the tooling owner (no channel invented).

## 1.x — pre-revision

Campaign-era evolution tracked in `references/gap-ledger.md` (execute
module creation, verify-stage two-tier protocol, map corrections from
runtime evidence, upstream `8.1.x` benchmark). See the ledger's
"Resolved during the campaign" section for provenance.
