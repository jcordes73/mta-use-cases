#!/usr/bin/env python3
"""run-tests.py — regression tests for the jboss-eap-7-to-8 skill's scanner.

Runs scripts/eap-scan.py over every fixture app in testdata/ and compares
the emitted (rule, file) pairs against testdata/expected-findings.json:

- a manifest pair with no finding  -> scanner regression (pattern broken)
- a finding with no manifest pair  -> false positive (pattern too broad)

Both directions fail the run. Adding a scan pattern requires a fixture file
and a manifest entry (see testdata/README.md).

Usage: python3 scripts/run-tests.py [--scan-only]
Exit codes: 0 = pass, 1 = failures.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TESTDATA = SKILL / "testdata"
SCAN = SKILL / "scripts" / "eap-scan.py"


def run_scan(app_dir: Path):
    proc = subprocess.run(
        [sys.executable, str(SCAN), "--root", str(app_dir),
         "--registry", str(SKILL / "references" / "rule-slugs.md")],
        capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"FAIL: scanner exited {proc.returncode} for {app_dir.name}:\n{proc.stderr}")
        sys.exit(1)
    findings = json.loads(proc.stdout)
    return {(f["rule"], f["file"]) for f in findings}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan-only", action="store_true",
                    help="print findings per fixture without comparing (for curation)")
    args = ap.parse_args()

    expected = json.loads((TESTDATA / "expected-findings.json").read_text(encoding="utf-8"))
    fixture_dirs = sorted(d for d in TESTDATA.iterdir() if d.is_dir())
    failures = 0

    for app in fixture_dirs:
        got = run_scan(app)
        exp = {tuple(pair) for pair in expected.get(app.name, [])}
        print(f"{app.name}: {len(got)} finding(s)")
        if args.scan_only:
            for rule, file in sorted(got):
                print(f"  {rule:45s} {file}")
            continue
        for pair in sorted(exp - got):
            print(f"  MISSING (scanner regression): {pair[0]} | {pair[1]}")
            failures += 1
        for pair in sorted(got - exp):
            print(f"  UNEXPECTED (false positive): {pair[0]} | {pair[1]}")
            failures += 1

    if args.scan_only:
        return 0
    if failures:
        print(f"\nFAIL: {failures} mismatch(es) — update patterns, fixtures, or the manifest.")
        return 1
    print("\nPASS: scanner output matches the expected-findings manifest in both directions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
