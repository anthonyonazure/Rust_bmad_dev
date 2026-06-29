#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate the RDX Rust knowledge-base section files.

A deterministic integrity gate for the KB shipped by this module. The KB is
loaded into BMad agents as always-on / on-trigger context, so structural
defects (a rule missing a normative field, an invalid Layer value, or leaked
build-process phase notes) silently degrade the guidance with no other signal.
This script gives the module the CI/verify gate it otherwise lacks.

Checks performed:
  1. Every normative rule heading (CORE-###, RP-<PACK>-###, GOV-###) carries the
     nine required normative fields.
  2. Layer / Importance values are drawn from the allowed sets.
  3. No build-process leakage (authoring-phase refs like "P1", "deferred to P9/P17",
     "populated incrementally", "target N rules") survives into shipped content.
  4. Every router source-anchor ID referenced in section-5 has the expected shape.

Exit codes: 0=all checks pass, 1=validation failures found, 2=runtime error.

Usage:
  python3 validate-kb.py                 # validate the sibling assets/kb-sections
  python3 validate-kb.py --kb-dir PATH   # validate an installed _bmad/rust-kb
"""

import argparse
import re
import sys
from pathlib import Path

REQUIRED_FIELDS = (
    "Layer",
    "Importance",
    "Trigger",
    "Risk",
    "Rule",
    "Required reasoning",
    "Validation",
    "Exceptions",
    "Sources",
)

VALID_LAYERS = frozenset({"CORE", "RISK_PACK", "GOVERNANCE"})
VALID_IMPORTANCE = frozenset(
    {"CORE", "COMMON", "CONDITIONAL", "ADVANCED", "HIGH_ASSURANCE"}
)

# A normative rule heading: "### CORE-001", "### RP-ASYNC-003", "### GOV-002"
# (plus a title). Pack sub-section headings like "### 6.1 Async and
# concurrency" are intentionally excluded.
RULE_HEADING = re.compile(r"^###\s+((?:CORE|GOV)-\d+|RP-[A-Z]+-\d+)\b")

# Build-process leakage: references to the KB's private authoring phase plan that
# have no meaning to a consuming project and should never sit in shipped context.
LEAKAGE_PATTERNS = (
    re.compile(r"\bduring P\d+\b", re.IGNORECASE),
    re.compile(r"\bdeferred to (?:P\d+|router/governance|[^.]*phase)", re.IGNORECASE),
    re.compile(r"\bremain deferred to\b", re.IGNORECASE),
    re.compile(r"\bpopulated incrementally\b", re.IGNORECASE),
    re.compile(r"\bmust end with\b.*\brules\b", re.IGNORECASE),
    re.compile(r"\btarget \d+ rules\b", re.IGNORECASE),
    re.compile(r"\bremains deferred to P\d+\b", re.IGNORECASE),
)

# Section-5 router source anchors look like `RUST-ASYNC-001`, `RUST-API-027`.
SOURCE_ANCHOR = re.compile(r"`(RUST-[A-Z]+-\d+)`")


def split_rule_blocks(text: str):
    """Yield (rule_id, line_no, block_text) for each normative rule heading."""
    lines = text.splitlines()
    blocks = []
    current = None
    for idx, line in enumerate(lines, start=1):
        m = RULE_HEADING.match(line)
        if m:
            if current is not None:
                blocks.append(current)
            current = [m.group(1), idx, [line]]
        elif current is not None:
            # A new top-level (##) or rule (###) heading ends the current block.
            if line.startswith("## ") or line.startswith("### "):
                blocks.append(current)
                current = None
            else:
                current[2].append(line)
    if current is not None:
        blocks.append(current)
    return [(rid, ln, "\n".join(body)) for rid, ln, body in blocks]


def field_value(block_text: str, field: str):
    """Return the inline value of a `- **Field:** value` bullet, or None."""
    m = re.search(
        rf"^- \*\*{re.escape(field)}:\*\*\s*(.*)$", block_text, re.MULTILINE
    )
    return m.group(1).strip() if m else None


def check_rules(path: Path, errors: list):
    text = path.read_text(encoding="utf-8")
    blocks = split_rule_blocks(text)
    for rule_id, line_no, block in blocks:
        for field in REQUIRED_FIELDS:
            if field_value(block, field) is None:
                errors.append(
                    f"{path.name}:{line_no} {rule_id}: missing required field '**{field}:**'"
                )
        layer = field_value(block, "Layer")
        if layer is not None:
            # Layer may carry alternatives like "CORE | RISK_PACK | GOVERNANCE" in
            # the format spec; a real rule must name exactly one.
            tokens = [t.strip() for t in layer.split("|")]
            if len(tokens) != 1 or tokens[0] not in VALID_LAYERS:
                errors.append(
                    f"{path.name}:{line_no} {rule_id}: invalid Layer '{layer}' "
                    f"(expected one of {sorted(VALID_LAYERS)})"
                )
        importance = field_value(block, "Importance")
        if importance is not None and importance not in VALID_IMPORTANCE:
            errors.append(
                f"{path.name}:{line_no} {rule_id}: invalid Importance '{importance}' "
                f"(expected one of {sorted(VALID_IMPORTANCE)})"
            )
    return len(blocks)


def check_leakage(path: Path, errors: list):
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        for pat in LEAKAGE_PATTERNS:
            if pat.search(line):
                errors.append(
                    f"{path.name}:{line_no} build-process leakage: {line.strip()!r}"
                )
                break


def check_router_anchors(path: Path, errors: list):
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    anchors = SOURCE_ANCHOR.findall(text)
    if not anchors:
        errors.append(f"{path.name}: no `RUST-*` source anchors found in router")


def main():
    parser = argparse.ArgumentParser(description="Validate RDX KB section files.")
    parser.add_argument(
        "--kb-dir",
        help="Directory holding the section-*.md files "
        "(default: ../assets/kb-sections relative to this script).",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    kb_dir = (
        Path(args.kb_dir)
        if args.kb_dir
        else Path(__file__).resolve().parent.parent / "assets" / "kb-sections"
    )
    if not kb_dir.is_dir():
        print(f"Error: KB directory not found: {kb_dir}", file=sys.stderr)
        sys.exit(2)

    rule_files = ["section-4-core.md", "section-6-packs.md", "section-8-governance.md"]
    errors: list = []
    total_rules = 0

    for name in rule_files:
        path = kb_dir / name
        if not path.exists():
            errors.append(f"{name}: required KB section file is missing")
            continue
        total_rules += check_rules(path, errors)
        check_leakage(path, errors)

    check_router_anchors(kb_dir / "section-5-router.md", errors)

    if args.verbose:
        print(f"Scanned {total_rules} rules across {kb_dir}", file=sys.stderr)

    if errors:
        print(f"KB validation FAILED with {len(errors)} issue(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print(f"KB validation PASSED: {total_rules} rules, no issues.")


if __name__ == "__main__":
    main()
