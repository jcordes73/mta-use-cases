# Verify phase — runtime validation of executed changes

Input: the execution artifacts of a completed execute run. Verify **owns no
change-sets of its own** (beyond fixes the plan names); it closes the items
execute carried forward, against a provisioned EAP 8 server (and, where in
scope, the MTA Hub).

## 1. Reconcile the handoffs first (the stage gate)

Verify starts by naming what it consumed — the reconciliation is the entry
gate, before any server is touched:

- Every item with a `carried to verify stage` or
  `applied, runtime verification pending` status in `docs/plan.md`'s
  execution log → the **run queue**.
- Every entry in `docs/review.md` under *Known gaps carried forward* and
  *Review focus* → cross-checked against the run queue (nothing left over,
  nothing invented).
- Every `verify-stage` row in `references/gap-ledger.md` belonging to this
  app → same queue.
- The plan's *Verification* section (planning's smoke/functional tests) →
  the test design.

If reconciliation finds a mismatch (a review.md gap with no execution-log
status, or vice versa), record it as a process finding — the previous stage
broke the handoff contract (SKILL.md "Knowledge flow between stages") —
before proceeding.

## 2. Run the validations against the provisioned server

### Server facts (record once per verify campaign; deviations recorded per app)
- **Non-default ports**: if the server runs with a port offset (common when
  8080/9990 are occupied), HTTP and management endpoints move accordingly
  (offset +200 → HTTP 8280, CLI 10190). Test every endpoint at the
  **effective** port and record the deviation — an app-side hardcoded 8080
  is not an app defect when the offset is a provisioning fact, but remote
  EJB/JMS client tests that point at 8080 must record the mismatch as a
  deviation (`verified with deviation`) or fail honestly if the client
  cannot be retargeted.
- **Deploy/undeploy on a shared running server**: do not use the
  wildfly-maven-plugin (it cannot target a running external instance).
  Copy the built artifact into `$JBOSS_HOME/standalone/deployments/`, watch
  for the `.deployed` marker, curl the endpoint, then **always undeploy**
  (delete artifact + marker) so the server stays clean for the next app.
  Check the server log (`grep -a` — ANSI escapes) for
  `WFLYSRV0027/0010` success lines and any deployment ERROR.
- `mvn verify -Dit` has an **N/A path**: modules with zero test sources
  record `not applicable (no test sources)` rather than a green claim.
- **Two-tier test execution** (the tiers have different prerequisites — do
  not collapse them into one item):
  - **Tier 1 — pure unit tests** (`*Test.java` under surefire, **no
    container needed**): run `mvn test` even without a server; it exercises
    test-compile + surefire only. Record `Tests run:` counts; a build with
    **0 tests run** is recorded as `no surefire tests (IT-only harness)` —
    never as a green test claim. Test-harness completeness **varies across
    quickstarts** (some carry only `*IT.java`, which surefire does not
    select; some lack failsafe profiles or concrete container adapters —
    see `gap-ledger.md`).
  - **Tier 2 — container-bound ITs** (`*IT.java` under failsafe/Arquillian):
    needs the server; see the Arquillian ITs item below, including the port
    -override pattern for non-default server ports.

With `JBOSS_HOME` set to the provisioned EAP 8 server:

- **Deployment smoke test**: build and deploy the migrated artifact; assert
  it starts and serves its primary endpoint. Record exact server version
  (`JBOSS_HOME/version` or management CLI `:product-info`).
- **Functional checks from the plan's Verification section**: run them in
  the plan's order; record actual vs expected per item.
- **Arquillian ITs**: `mvn verify -Dit` (or the plan's named profile). The
  `maven-compiler-plugin:3.8.1-jboss-1` test-classpath bug is **resolved**
  (root POM pins 3.13.0 + `proc=full`); test-compile failures now indicate
  real test-source defects. For non-default server ports: managed profiles
  boot their own container on default ports (conflicts with occupied 8080 —
  record `blocked: managed container port conflict`); remote profiles are
  retargetable via harness overrides of `arquillian.xml`
  (`managementPort`/`httpPort` — proven pattern, helloworld-mbean 4/4).
  If the quickstart lacks a concrete container adapter or failsafe profile,
  record `blocked: incomplete test harness` (upstream variance).
- **CLI batch re-validation**: execute every CLI item carried forward
  (`restore-configuration.cli`, security rewrites, subsystem migrations)
  against the server; a failed batch is a finding, not a failed run —
  record the command and error.
- **Review-focus confirmations**: for each semantic hunk in
  `docs/review.md`, confirm the assumed value exists in the running
  server's configuration (e.g. `applicationSSC` in the elytron subsystem).
- **Behavioral rows**: where the plan's *Behavioral risks* section lists
  applied behavioral changes (CDI discovery, RESTEasy charset, session-ID
  format), design the observable check the plan names.

Statuses: a queued item becomes `verified (evidence recorded)`,
`verified with deviation (describe)`, or `failed: <evidence>` — failures do
not block other items; each failure is triaged (app defect → fix per plan
item; skill defect → report to the orchestrator for `gap-ledger.md`).
**Reconciliation-only items** (carried decisions that stay deferred/blocked,
or out-of-verify-scope entries) record
`verified (reconciled — remains deferred/blocked)` with the queue entry —
they are accounted for, not silently dropped. Generic all-apps gap-ledger
rows count once in the reconciliation header (not once per app).

## 3. Hub round-trip

The Hub reporter runs **at planning only** (see SKILL.md) — the findings
file was already reported (or its skip line recorded) before any code
changed. Verify does **not** re-run the reporter and does not modify the
findings JSON. If verification outcomes should reach the Hub, that is a
new reporting requirement for the tooling owner — record it under the
plan's Notes, not as a reporter invocation.

**Proposed minimal round-trip (for the tooling owner's backlog):** each
verify campaign produces evidence the Hub never sees — false-positive
confirmations (e.g. `jbossxts-jakarta-replace` reported mandatory, verified
no-edit), no-op verify rows, and runtime-validated fixes. Until the
tooling defines a channel, do not invent one. The proposal on record: a
`POST <hub>/analyses/<id>/verification-outcomes` attachment carrying one
row per finding — `analysis_id`, `finding rule`, `outcome`
(`runtime-verified` / `verified no-edit` / `false-positive` / `failed`),
one-line evidence — so the Hub can learn which static findings to rank
down. Record outcomes per finding in the plan's `## Verification results`
table regardless, so the data exists when the channel does.

## 4. Record verification in the plan and close the loop

Append `## Verification results` to `docs/plan.md`:

```
## Verification results
Server: EAP <version> at <JBOSS_HOME> · date · reconciled: N handoffs (M from log, K from review.md, J from gap-ledger)
| queued item | source | outcome | evidence |
|-------------|--------|---------|----------|
| restore-configuration.cli batch | review.md Known gaps | verified | batch OK, listener on ssl-context=applicationSSC |
```

Report to the orchestrator: outcomes per queued item, failures with
evidence, any newly discovered gaps. The orchestrator updates
`references/gap-ledger.md` (verify-stage rows → resolved, new rows as
earned) — the same write-conflict protocol as execute.
