# Multi-module runbook — reactors and multi-app workspaces

How the migration applies to a checkout that is more than one flat
application. Three shapes, in increasing complexity:

1. **Single application, multiple Maven modules** (reactor with `lib`,
   `web`, `ear` sub-modules) — one plan, one execute run, ordered by
   dependency direction (below).
2. **Multi-application workspace with a shared parent POM** — one plan
   per application at each app's root directory (see `modules/planning.md`),
   shared-parent items applied once (see below).
3. **Multi-application workspace with shared library modules** — like (2),
   plus actual shared `lib` modules consumed as dependencies by several
   apps: the runbook's ownership rules decide who migrates them and when.

## Migration order (shape 1)

Migrate in **topological order over inter-module dependencies** — every
module before any module that depends on it:

```
mvn -q dependency:list | sort -u   # or read the <modules> + <dependencies> graph
```

- Library/API modules first, then WARs/JARs that consume them, the EAR last.
- Coupled items across modules (a shared spec-artifact swap and the
  imports that reference the old API) land in the **same change-set** even
  though they touch different modules — the coupled-compile-boundary rule
  (`modules/execute.md` step 4) extends across module boundaries: a
  change-set that swaps a shared module's API without migrating its
  consumers cannot gate green.
- **Change-sets do not span modules for unrelated items.** A module's
  items group into that module's change-sets; the ordering above decides
  the sequence.

## Gate strategy (shape 1)

- Gate from the **migrated module's directory** (`cd <module> && mvn
  compile`) while any sibling is unmigrated — the reactor blast-radius
  rule in `modules/execute.md` step 4 applies inside a single
  application's reactor exactly as it does across a workspace.
- Full-reactor builds (`mvn compile` at the aggregator) become the gate
  again only when every module in the reactor is migrated; record the
  switch in the execution log.
- `dependency:tree` runs **from the aggregate** (or with `-pl <module>
  -am`) when proving transitive dispositions — a single module's tree
  misses what the reactor supplies.

## Shared parents (shapes 2–3)

- Shared-parent findings (`jboss-eap-bom-rename`, `version-server-bom-update`,
  `compiler-release-update`) are emitted into **each** application's
  findings file with the blast-radius note in `message`.
- Shared-parent items are applied **once**, by the first execute run;
  later runs mark them `already applied (shared parent)` — see
  `modules/execute.md` step 1.

## Shared library modules (shape 3)

A shared `lib` module is **not** a parent POM — it is compiled, deployed,
and versioned independently, so the shared-parent rules do not decide its
ownership. Apply these:

- **Ownership:** the library belongs to the run whose application is the
  library's **primary consumer** (the app that pins its version or
  builds it in CI); record the assignment in every affected plan's Notes
  so runs don't race.
- **One migration, one run:** the library's migration items execute
  exactly once, in the owning run; other runs record their dependent
  items `blocked (shared lib <name>, owned by <run/app>)` until the
  library lands — then apply their consumer-side items.
- **API break discipline:** a library module that publishes APIs used by
  other modules must migrate its `javax.*`-dependent API surface in the
  same change-set as the coordinate swaps, and its consumers must gate
  only after it (topological order + coupled-compile-boundary rule).
- **Version notes:** if consumers pin the library by version, the BOM
  re-versioning (freeze semantics, `modules/build-system.md`) applies to
  those pins — record material re-versions under the plan's Notes, never
  re-pin to "preserve" old versions.

## Verify-stage notes (all shapes)

- Deployment smoke tests run per deployable unit (WAR/EAR), in
  topological order for EARs with nested sub-deployments.
- The two-tier test protocol (`modules/verify.md`) applies per module —
  a lib module with unit tests only closes its tier-1 items without a
  server.
