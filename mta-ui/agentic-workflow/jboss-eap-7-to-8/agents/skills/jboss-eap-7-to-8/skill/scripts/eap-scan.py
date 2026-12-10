#!/usr/bin/env python3
"""eap-scan.py — deterministic planning-scan for the jboss-eap-7-to-8 skill.

Implements the map-coverage scan patterns from modules/planning.md (step 2)
as data (scripts/scan-patterns.json), emitting findings JSON with the schema
from the planning module's "Report planning findings to the MTA Hub" section.

The scanner eliminates the proven planner blind-spot variance (conditional
scans forgotten, view-layer scans missed); it does NOT replace the model:
behavioral rows, transitive dependency analysis, and judgment calls stay
with the planner, who reviews and extends the scanner's output.

Known limitation: patterns match commented-out constructs (XML <!-- -->
blocks, Java comments) — dead code produces findings. Measured on the full
7.4.x quickstarts tree: 1 of 751 findings (helloworld-jms dead config
block, which upstream 8.1.x deleted anyway). Planner review filters these;
do not auto-apply findings without the review step.

Usage:
  python3 eap-scan.py --root <repo> [--out findings.json]
                      [--patterns scan-patterns.json]
                      [--registry references/rule-slugs.md]
                      [--app-path-prefix /prefix/for/hub]
                      [--exclude extra_dir]...

Exit codes: 0 = ran clean (findings or none), 1 = usage/config error.
"""

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path

# Generated build output and VCS internals are owned by the build, not by
# migration items (cleanup.md "exclude generated build output").
EXCLUDED_DIRS = {"target", ".git", ".svn", "node_modules", ".idea", ".settings", ".classroom"}


def load_patterns(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for p in data["patterns"]:
        if "pattern" in p:
            p["_re"] = re.compile(p["pattern"])
        # Pre-compile slug_map keys for fast lookup
        p["_slug_map"] = p.get("slug_map", {})
    return data["patterns"]


def load_registry_slugs(registry_path: Path):
    """Extract slug-shaped code spans from references/rule-slugs.md (table cells
    and inline prose mentions both carry canonical slugs)."""
    text = registry_path.read_text(encoding="utf-8")
    return set(re.findall(r"`([a-z][a-z0-9]+(?:-[a-z0-9]+)+)`", text))


def glob_match(rel_posix: str, globs) -> bool:
    base = rel_posix.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(rel_posix, g) or fnmatch.fnmatch(base, g) for g in globs)


def is_empty_beans_xml(text: str) -> bool:
    """CDI 4.0 finding class: a <beans> root with no bean-discovery-mode and no
    child elements (planning.md: only EMPTY beans.xml is a finding; an explicit
    bean-discovery-mode='all' is already compliant)."""
    root = re.search(r"<beans\b[^>]*>", text)
    if not root:
        return False
    if "bean-discovery-mode" in root.group(0):
        return False
    body = text[root.end():]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    return not re.search(r"<[A-Za-z!/]", body)


def find_pom(files):
    for f in files:
        if f.name == "pom.xml":
            return f
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="repository root to scan")
    ap.add_argument("--out", default=None, help="output JSON path (default: stdout)")
    ap.add_argument("--patterns", default=None,
                    help="scan-patterns.json path (default: alongside this script)")
    ap.add_argument("--registry", default=None,
                    help="references/rule-slugs.md — lint emitted rules against the canonical registry")
    ap.add_argument("--app-path-prefix", default=None,
                    help="prefix finding file paths (Hub app-path convention)")
    ap.add_argument("--exclude", action="append", default=[], help="extra directory names to skip")
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    patterns_path = Path(args.patterns) if args.patterns else script_dir / "scan-patterns.json"
    root = Path(args.root).resolve()
    if not patterns_path.is_file():
        print(f"error: patterns file not found: {patterns_path}", file=sys.stderr)
        return 1
    patterns = load_patterns(patterns_path)

    excluded = EXCLUDED_DIRS | set(args.exclude)
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if any(part in excluded for part in rel_parts[:-1]):
            continue
        files.append(p)

    findings = {}
    derived_rules = set()

    def emit(rule, path_rel, line_no, snip, pat):
        # Refine the rule BEFORE dedupe: one finding object per (mapping row,
        # affected file) pair — the mapping row is the *refined* slug (e.g.
        # jboss-jsf-spec-replace), not the base pattern rule, otherwise two
        # spec artifacts in the same pom collapse into one finding.
        rule_use = rule
        if pat.get("_slug_map"):
            for artifact, slug in pat["_slug_map"].items():
                if snip and artifact in snip:
                    rule_use = slug
                    break
        if rule_use != rule:
            derived_rules.add(rule_use)
        key = (rule_use, path_rel)
        if key in findings:
            return
        snippet = snip.strip() if snip else None
        findings[key] = {
            "rule": rule_use,
            "name": pat["name"],
            "description": pat["description"],
            "file": (args.app_path_prefix.rstrip("/") + "/" + path_rel) if args.app_path_prefix else path_rel,
            "line": line_no,
            "codeSnip": snippet,
            "message": pat["message"],
            "category": pat.get("category", "mandatory"),
            "effort": pat.get("effort", 3),
            "phase": pat.get("phase", "code"),
        }

    nearest_pom = find_pom(files)

    for f in files:
        rel = f.relative_to(root).as_posix()
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        for pat in patterns:
            if not glob_match(rel, pat["file_globs"]):
                continue
            if "content_test" in pat:
                if pat["content_test"] == "empty_beans_xml" and is_empty_beans_xml(text):
                    emit(pat["rule"], rel, 1, lines[0] if lines else None, pat)
                continue
            if pat.get("match_on") == "path":
                if pat["_re"].search(rel):
                    emit(pat["rule"], rel, 1, lines[0] if lines else None, pat)
                continue
            if pat.get("project_level"):
                # Anchor at the nearest pom.xml walking up from the matched
                # file (the module build file convention — SKILL.md findings
                # field rules). No break: every module whose pom matches gets
                # its own finding; emit() dedupes per (rule, anchor-pom).
                anchor = None
                d = f.parent
                while True:
                    if (d / "pom.xml").is_file():
                        anchor = d / "pom.xml"
                        break
                    if d == root:
                        break
                    d = d.parent
                if anchor is None:
                    continue
                anchor_rel = anchor.relative_to(root).as_posix()
                for i, line in enumerate(lines, 1):
                    if pat["_re"].search(line):
                        emit(pat["rule"], anchor_rel, 1, None, pat)  # no codeSnip, anchor pom.xml:1
                continue
            for i, line in enumerate(lines, 1):
                m = pat["_re"].search(line)
                if m:
                    emit(pat["rule"], rel, i, m.group(0), pat)

    result = list(findings.values())

    registry_status = "not checked"
    if args.registry:
        reg_path = Path(args.registry)
        if reg_path.is_file():
            known = load_registry_slugs(reg_path)
            used = {f["rule"] for f in result}
            unknown = sorted(used - known)
            registry_status = "all rules in registry" if not unknown else "derived (not in registry): " + ", ".join(unknown)
            for slug in unknown:
                print(f"warning: rule '{slug}' not in {reg_path.name} — derived slug; add it to the "
                      f"registry (same run) or map it to a canonical slug", file=sys.stderr)
        else:
            print(f"warning: registry not found: {reg_path}", file=sys.stderr)

    out_text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).write_text(out_text + "\n", encoding="utf-8")
        print(f"{len(result)} finding(s) -> {args.out} | registry: {registry_status}")
    else:
        print(out_text)
        if args.registry:
            print(f"registry: {registry_status}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
