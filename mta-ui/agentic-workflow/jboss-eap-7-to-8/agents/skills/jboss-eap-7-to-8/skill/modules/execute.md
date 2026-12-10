# Execute phase — apply the plan

Input: the application's `docs/plan.md` (from planning) and the findings file
recorded in it. The plan's **Change-sets** section is the authoritative
execution order; the phase modules (`build-system.md`, `code.md`, `config.md`,
`testing.md`, `additional.md`, `cleanup.md`) and their mapping tables are the
transformation recipes. This module defines **how** to run the pass; the
phase modules define **what** to change.

Execute is **write-scoped**: you may modify only files a plan item names, plus
`docs/plan.md`. Never re-run Hub reporting here (plan stage only), never edit
the findings JSON — it is the planning record the Hub already consumed.

## 1. Re-read the plan before touching anything

- Confirm every change-set's items still match the working tree (`git status`
  must be clean of unrelated edits before you start; if it is not, stop and
  ask the user).
- **Record the base commit** (`git rev-parse HEAD`) in the execution log —
  it anchors the run's diff scope and the unwind procedure (step 2).
- **Set the plan's `Run status` to `in progress`** (header field, see the
  plan template in `modules/planning.md`). A run that is interrupted or
  reverted must update it before stopping: `completed` or
  `aborted (reverted)` — an in-progress-or-stale status on an abandoned
  plan is how half-migrated trees happen silently (`websocket-hello`).
- Note the Open Questions: they are **frozen during execute**. If an item's
  correct change depends on an unresolved Open Question (e.g. an unverified
  BOM coordinate), skip the item, mark it `blocked (OQ-n)` in the execution
  log, and continue with independent items.
- Read the plan's **full knowledge sections**, not just Change-sets: the
  *Verification* section (planning's smoke/functional tests) becomes this
  run's verify-stage handoffs — every item must be either executed (when a
  runtime is available) or carried forward with a status in the execution
  log; the *Behavioral risks* section (applied and excluded rows) feeds the
  review report's Review focus; *Notes* (frozen-scope observations, blast
  radius) constrain what execute may touch.
- Check whether the shared-parent items (BOM rename, `version.server.bom`,
  `compiler-release-update`) are already applied — in a multi-app workspace
  they are applied **once**, by the first execute run; later runs mark them
  `already applied (shared parent)` instead of re-editing.

## 2. Apply change-sets in order, items in phase order

For each change-set from the plan, apply its items sorted by phase
(`build-system` → `code` → `config` → `testing` → `additional`):

- Use the phase module's before/after example for the row as the
  transformation recipe — same construct shape, minimal diff.
- One finding = one change in one file. Multiple findings in a file are
  applied in one editing pass but remain individually trackable.
- Never touch a construct no finding names (Change discipline in SKILL.md).
  If compilation or review reveals a needed change no item covers, do not
  improvise: revert the thought, record it under the plan's Notes, and let
  the gate verdict decide whether the run can continue.
- For rows whose target coordinate/value is marked `verify` in the map
  (client BOMs, JSTL impl, RESTEasy 6 coordinates), check the version exists
  in the local repository (`~/.m2`) **or resolves from the configured
  repositories** before editing; if it does not resolve, block the item per
  step 1 rather than guessing a version. The same check applies to
  **transitive** `verify`/`replace` targets (e.g. an old activation artifact
  expected to vanish): prove the disposition with `dependency:tree` /
  `build-classpath` evidence and record `verified, no edit required` — do
  not force an exclusion or an edit to justify the finding. If verification
  shows the item requires no edit at all (e.g. the coordinate is unchanged
  in EAP 8), record the evidence and that status — do not
  force a change to justify the finding.

**Commit per change-set.** After a change-set's gate passes and its diff
review is recorded, commit the change-set as its own commit:

```
git add -A && git commit -m "EAP8 CS<n> <app>: <change-set name> (gate: PASS)"
```

(When the user or orchestrator directs otherwise — e.g. a single squashed
commit — record the deviation in the execution log and follow it.) The
per-change-set commits are the unwind mechanism: a reverted or aborted run
rolls back change-set by change-set (`git revert` / `git reset` to the base
commit), instead of leaving an unbuildable half-state whose applied items
are only reconstructible from the execution log (`websocket-hello`).

## 3. Self-review the diff after each change-set

Before running the gate, review the complete diff of the change-set:

```
git diff --stat        # files touched
git diff               # every hunk
```

Every hunk must map to **at least one** plan item. A hunk that maps to
nothing is a discipline violation: revert it. Adjacent identical transforms
(e.g. four spec swaps in neighboring POM lines) may legitimately form one
hunk — record the many-to-one explicitly (e.g. `8/8 hunks mapped, 0
unmapped; one hunk ↔ 4 items`); it must never be the reverse (one item
spanning unrelated hunks). A plan item with no hunk is incomplete: finish
it before the gate. Record the change-set's file count in the execution
log.

## 4. Run the validation gate

Per the SKILL.md Validation gate, for the project type — after **each
change-set** (they are the atomic units; the phase gate runs when the last
change-set containing that phase's items completes):

- **Coupled compile boundary:** if a change-set's gate fails and the fix is
  itself a plan item in the immediately following change-set (typical for
  build-system/code pairs: the coordinate swap removes the old API before
  the import migration), merge the two change-sets and gate once — do not
  record a "failure" for a break the plan's own ordering implies. This
  includes **POM model-building errors** (e.g. `version missing for
  org.jboss.spec.javax.*` after the BOM rename), not just javac errors —
  the EE 10 BOM stops managing the old spec coordinates by design. The plan's
  per-change-set "expected green" notes are advisory; the classpath decides.
  A plan whose expected-green note contradicts its own coupling should be
  flagged in the execution log (plan-quality finding).

- Application repo: `mvn compile` (or the detected build tool). Read
  failures against the phase module's "Build gate" common-issues list.
  - BOM/artifact resolution failures: confirm the missing coordinate against
    the plan's Open Questions — if the target artifact is genuinely
    unavailable in this environment, stop and report (this is an
    environmental blocker, not a code error).
  - Compilation errors: fix only if the fix is itself a migration item in
    the plan (e.g. a missed import); otherwise stop and report.
  - `mvn test-compile` failures where javac drops **test-scope classpath
    entries** under `--release` are a known toolchain bug in the
    `jboss-parent`-pinned `maven-compiler-plugin:3.8.1-jboss-1` (upstream
    3.11.0 is clean): record it in the plan Notes for the verify stage —
    do not override the plugin version (no migration item names it).
  - **Reactor blast radius (shared-parent workspaces):** after the shared
    parent's BOM is swapped, a repo-root reactor build fails at POM
    model-building on **unmigrated sibling modules** (`version missing for
    org.jboss.spec.javax.*` errors naming apps with no changes in this run).
    These are not this run's failures: run the gate from the migrated
    module's directory (`cd <app> && mvn compile`) until the whole workspace
    is migrated, and note the reactor exposure in the execution log. **The
    blast-radius rule takes precedence over any plan instruction to
    validate at the parent level** (e.g. `-pl <app> -am`) — if the plan's
    gate instruction conflicts, follow the blast-radius rule and note the
    deviation. Full reactor builds become valid again only when every
    sibling is migrated.
  - Items whose static change is applied but whose runtime check needs a
    provisioned EAP 8 server (Arquillian ITs, CLI validation, smoke tests):
    apply the static change, record `applied, runtime verification pending
    (no server)` — the missing server is never a reason to block the edit.
  - **Server-home discovery:** before recording "no server provisioned",
    search beyond the standard globs (`~/jboss-eap*`, `/opt/*`) — ask the
    user/orchestrator for the workspace's server location if the standard
    search finds nothing. A false "no server" conclusion strands the verify
    stage's handoff queue. Record a discovered server home in the
    execution log (path + version) even when starting it is out of scope.
- Configuration-only repo: `xmllint --noout` per modified XML (vacuously
  passing when the change-set modifies no XML — record it as such, not as
  a generic PASS). CLI scripts: batch-validate against a migrated EAP 8
  server; if none is running, record one of:
  `untestable (no server provisioned)` or
  `untestable-with-server-available (server home on disk; start out of
  scope — carried to verify stage)`. The configuration-only analogue of
  the Maven verify-check is **static server-home inspection**: check the
  target server's standalone/domain XML on disk (e.g. subsystem presence,
  attribute defaults) and record the evidence without claiming runtime
  validation. Runtime-only findings with no static edit exist (e.g.
  re-validation mandates) get status `runtime-only, carried to verify
  stage`.

Record the gate outcome in the plan's execution log: `PASS` or
`FAIL: <first error>` — a failed gate stops the run before the next
change-set. **Gate outcomes are per change-set; item statuses are per
item** — a change-set whose gate fails for an *unrelated, unmapped* break
still records each item's own status normally (`applied`, etc.) plus the
FAIL line naming the unmapped error; the gate failure does not retroactively
fail the items (`spring-resteasy` evidence). For potential items whose
validation is a smoke test rather than a build step, use `gate: n/a (smoke
test — verify stage)` in the change-set header.

## 5. Cleanup phase runs as verification, not as a change source

`modules/cleanup.md` is a sweep: run its greps/checks to prove no plan item
was missed (leftover `javax.*` imports, legacy security references, stale
descriptor namespaces). It produces no new edits beyond items the plan
already names — **with one exception**: a sweep hit that matches a
*canonical map row* (e.g. `facelets-taglib-uri-update` URIs in a view, or a
documentation row `documentation-version-refs-update` in shipped prose)
may be applied via an explicit **plan amendment**: add the item to the
plan's Change-sets (marked `amended during execute (map-row: <slug>)`),
apply the row's transformation, and surface it in the review report's
change table. This applies equally to stale-doc sweep observations — a
doc hit matching the canonical documentation row is amendable, not just
`observed` (the doc-backfill wave authorization). The map row is the
authorization; anything **unmapped** still goes to the plan's Notes only —
never improvised. This closes the ownership gap for
mandatory, runtime-breaking defects that planning's scan missed (the
facelets blind spot hit 8 campaign apps) while keeping unmapped constructs
frozen.

## 6. Record execution in the plan

Append an `## Execution log` section to `docs/plan.md`:

```
## Execution log
Base commit: <git rev-parse HEAD recorded at run start>
### Change-set 1 — <name>            (gate: PASS, N files)
| item | finding rule | file | status |
|------|---------------|------|--------|
| 1.1  | jboss-eap-bom-rename | pom.xml | applied |
| 1.2  | version-server-bom-update | pom.xml | already applied (shared parent) |
### Change-set 2 — …                  (gate: FAIL: …, run stopped)
```

`N files` counts the files this run's edits touched. In a **merged
change-set containing pre-applied shared-parent items**, the count is
ambiguous by construction — disambiguate explicitly:

```
### Change-set 1+2 (merged) — build-system + code   (gate: PASS, 6 files this run; 2 of 8 items already applied (shared parent))
> CS1 gated alone failed at POM model-building (`version missing for
> org.jboss.spec.javax.*`) — the plan's own CS1→CS2 coupling, merged per
> execute.md step 4; single gate covers both.
```

For `evaluated, deferred (OQ-n)` items whose verification completed
against a `verify`-target, the status alone is not enough — record the
evidence inline so the verify stage can reconcile without re-deriving:

```
| 3.2 | eap-client-bom-replace | pom.xml | evaluated, deferred (OQ-1) — resolved 8.0.0.GA-redhat-00009 from jboss-eap-ee BOM (dependency:tree evidence 2026-06-12); application awaits OQ-1 owner decision |
```

Statuses: `applied` ·
`applied (supporting edit, see Notes)` (the gate revealed the item's target
state needs an unplanned supporting edit — e.g. a BOM-managed API dependency
whose old supplier was a removed spec jar; keep it minimal, same
declaration as the plan's other items, and cross-reference the Notes. The
supporting edit may be discovered from `rule-slugs.md` or a map row the
plan omitted — the covering row, not the plan, is what authorizes it.
**Timing:** when a coupled build-system swap predictably triggers the
failure and a verified map row covers the exact target (e.g.
`resteasy-jaxrs-replace`), apply proactively in the same pass; wait for
the gate when the target itself needs verification) ·
`applied (plan-amended, see amendment note)` (the plan's target predates a
map correction — e.g. a `verify` row resolved to a different coordinate
count — the current map row is authoritative; record the amendment in the
plan and the log) ·
`already applied (shared parent)` ·
`verified, no edit required` (verify-target item disproven during execute —
record the evidence) ·
`runtime-only, carried to verify stage` (no static edit exists; validation
needs a running server) ·
`evaluated, deferred (OQ-n)` (advisory item whose verification completed but
whose application awaits the Open-Question decision — record what was
verified) · `blocked (OQ-n)` · `not applicable (verified during planning)` ·
`skipped (gate stopped earlier)`.

The execution log is the handoff to any verify stage and to the user: after
the run it must be possible to reconstruct every applied change from the plan
alone. **Close the run status**: set the plan header's `Run status` to
`completed`, or — if the run was stopped and its changes reverted —
`aborted (reverted)` with a note naming what was unwound and the base
commit to re-execute from.

**Report skill gaps in your run reply** — constructs that needed a judgment
call no map row covers, statuses that didn't fit, plan-quality patterns.
The orchestrator triages them into `references/gap-ledger.md`; do not fold
fixes into the skill yourself (registry and map edits are orchestrator-owned,
see the write-conflict protocol).

## 7. Produce the code-review report

Write `docs/review.md` next to the plan — a **reviewer-facing** document.
The execution log answers "what was done"; the review report answers "where
should a human look, and in what order". Keep it grounded in the actual
diff (`git diff` is the source of truth, not memory):

```
# Code review: <app> — EAP 7.4 → 8.0 execution

Reviewed change: N files, +a/−b (`git diff <base>`). Plan: docs/plan.md ·
Execution log: docs/plan.md ## Execution log.

## Change summary            (one row per file — what and why, not how)
| file | change | plan items | class |
|-------|--------|------------|-------|

Class: `mechanical` (namespace/import/coordinate rewrites with a one-to-one
map row — safe to review by pattern) or `semantic` (anything with a chosen
value, ordering, or removal — review hunk by hunk).

## Hunk-level traceability
Every hunk maps to exactly one plan item: <n>/<m> hunks mapped, 0 unmapped.
Non-mechanical hunks shown below with before/after.

## Deliberately NOT changed   (so the reviewer doesn't file these as omissions)
- <item> — <status from the log: verified no edit / deferred OQ-n / blocked>
...

## Review focus              (ranked — the reviewer's reading order)
1. <riskiest hunk> — why it's risky, what to check (e.g. "confirm
   `applicationSSC` exists in the target server's configuration")
...

## Gate evidence
<commands run and outcomes, e.g. `mvn compile` PASS; `xmllint --noout` on
<files> OK; cleanup sweep: N checks, M observations (Notes)>

## Known gaps carried forward
<drawn from the plan's Verification section and every
`runtime verification pending` / `carried to verify stage` status in the
execution log — the verify stage must be able to reconcile this list against
the execution log with nothing left over — one line each>
```

Rules for the report:

- **Before/after snippets only for `semantic` hunks** — pasting every
  mechanical import rewrite buries the decisions a reviewer must make.
- **Never claim verification the gates didn't run** — untestable items
  appear under Known gaps, not Gate evidence.
- The report is generated from the executed tree; if the tree has changed
  since the run (sibling migrations, later waves), state the base commit
  or diff command the reviewer should use. **Scoping pattern for
  multi-run workspaces:** `git diff <base-commit> -- <app>/` — always
  scope to the app's directory so sibling runs' changes never appear as
  this run's hunks (record the base commit hash in the report header).
- A finding with no diff hunk (verified-no-edit, deferred, blocked) belongs
  in "Deliberately NOT changed" — the omission is the reviewable decision.

## 8. Workspace review index (multi-app runs)

After every per-app `docs/review.md`, the orchestrator updates a
workspace-level `docs/review-index.md` — one row per migrated app, so a
reviewer triaging N apps sees the aggregate without opening each report:

```
| app | files | +/− | mechanical | semantic | unmapped hunks | review.md | deferred risks (verify stage) | readiness |
```

Rules:
- **Derived, never hand-curated**: regenerate from the per-app reports
  (or execution logs); a row that disagrees with its `review.md` is a bug.
- `unmapped hunks` must be 0 everywhere — any non-zero value blocks the
  review sign-off for that app.
- `deferred risks` carries the count + one-line summary from Known gaps,
  so risk clusters (e.g. all apps awaiting server provisioning) are
  visible at a glance.
- Apps without a `review.md` are listed as `pending` — an absent report
  is itself review-visible, never silent.
- `readiness` mirrors the verify-stage verdict (verify.md §5: `ready` /
  `ready pending OQ-n` / `not ready` / blank until verified) — the index
  is the one-stop triage view: reviewers read unmapped hunks, the verify
  stage reads deferred risks, the owner reads readiness.
