# Test fixtures — scanner regression set

This directory is the skill's **regression contract**: every scan pattern in
`scripts/scan-patterns.json` is exercised by a fixture file here, and
`scripts/run-tests.py` asserts the scanner's output matches
`expected-findings.json` exactly (both directions).

## Layout

- `broken-app/` — a minimal app tree carrying one construct per canonical
  rule class (imports, coordinates, descriptors, views, CLI scripts,
  Byteman, prose). The scanner must find each `(rule, file)` pair in the
  manifest.
- `clean-app/` — a fully migrated app. The scanner must emit **zero**
  findings — this is the false-positive guard (Java SE `javax.*` imports,
  explicit `bean-discovery-mode="all"`, jakarta namespaces, the
  `jboss-eap-ee` BOM, the unchanged `jbossxts` coordinate must NOT fire).
- `expected-findings.json` — the manifest: exact `(rule, file)` pairs per
  fixture. Line numbers and codeSnips are deliberately not compared.

## The contract

**Adding or amending a scan pattern / map row requires, in the same
change:**

1. a fixture file (in the fixture app whose shape it belongs to), and
2. a manifest entry in `expected-findings.json`.

A new pattern without a fixture cannot prove it fires; a fixture without a
manifest entry breaks the run. Run `python3 scripts/run-tests.py` before
committing any skill change that touches `scan-patterns.json`, the maps, or
`rule-slugs.md`.

**Fixtures are evidence, not decoration** — most classes here earned their
place in real campaign runs (the facelets blind spot, the client-BOM
verify→no-op nudges, the `jbossxts` false mandatory finding). When a
campaign run proves a new defect class, the fix wave that adds its map row
adds its fixture in the same commit.
