#!/usr/bin/env python3
"""Scan a project for mechanical tells of unreviewed, generated-looking work.

This is a smell detector, not a verdict. A finding means "look here and decide";
a clean scan does not mean the work is good. Standard library only.

Usage:
    python slop_scan.py [PATH]            scan PATH (default: current folder)
    python slop_scan.py PATH --strict     exit 1 if any high finding exists
    python slop_scan.py PATH --json       machine-readable output

Silence a deliberate choice by writing `slop-ok` and a reason on that line,
for example:  // slop-ok: this CLI prints to stdout on purpose
"""
from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", "out", "target", "vendor", "coverage",
    ".next", ".nuxt", ".turbo", ".cache", ".venv", "venv", "env", "__pycache__",
}
SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock",
    "Cargo.lock", "composer.lock", "Gemfile.lock",
}
MAX_BYTES = 1_000_000

CODE = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".rb", ".go", ".java",
        ".php", ".cs", ".rs", ".kt", ".swift", ".vue", ".svelte"}
MARKUP = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".erb", ".ejs", ".hbs",
          ".njk", ".astro", ".php"}
STYLE = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".vue", ".svelte"}
DOCS = {".md", ".mdx", ".rst", ".txt"}

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
SQL = re.compile(r"\b(?:SELECT\s.+\sFROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b")
SQL_INTERPOLATION = re.compile(
    r"\$\{[^}]+\}|\bf[\"'].*\{[^}]+\}|[\"']\s*\+\s*\w|\w\s*\+\s*[\"']|\.format\(|[\"']\s*%\s*[\w(]"
)
PLACEHOLDER_SECRET = re.compile(r"your|xxx|changeme|example|<|\$\{|process\.env|os\.environ|getenv", re.I)
GENERIC_FILE_STEMS = {"utils", "util", "helpers", "helper", "common", "misc", "stuff", "manager", "temp", "tmp"}
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
GRADIENT = re.compile(r"(?:linear|radial|conic)-gradient\(([^;{}]*)\)")
COMMENTED_CODE = re.compile(
    r"^\s*(?://|#)\s*(?:(?:const|let|var|return|if|for|while|import|from|await|console\.|print\(|def |class |function ).*[;{})]"
    r"|(?:def|class|if|for|while|elif|else) .*:)\s*$"
)

# (id, severity, kinds, pattern, message, min_count, skip_tests, unless)
RULES = [
    ("truncation-marker", "high", {"code", "markup", "style"},
     r"(?://|#|/\*|<!--)\s*\.\.\.\s*(?:rest|existing|other|remaining|same|your|more)\b|\(rest of (?:the )?(?:code|file|implementation)",
     "Looks like a truncated-code marker. The real code is missing.", 1, False, None),
    ("secret", "high", {"code", "markup", "docs"},
     r"\b(?:sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|xox[baprs]-[A-Za-z0-9-]{10,})",
     "Looks like a real key or token in source. Move it to an environment variable and rotate it.", 1, False, None),
    ("hardcoded-credential", "medium", {"code", "markup"},
     r"(?i)\b(?:api[_-]?key|secret|passwd|password|token)\w*\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']",
     "Possible hardcoded credential. Use an environment variable.", 1, True, None),
    ("empty-catch", "medium", {"code"},
     r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|except[^\n:]*:\s*(?:pass\b|\n\s*pass\b)|^\s*except\s*:",
     "Error swallowed or bare except. Handle it, or let it propagate to one handler.", 1, False, None),
    ("clickable-div", "medium", {"markup"},
     r"<(?:div|span)\b[^>]*\s(?:onClick|onclick)=",
     "Clickable div/span. Use a button or link so keyboard and screen readers work.", 1, False, None),
    ("img-no-alt", "medium", {"markup"},
     r"<img\b(?![^>]*\balt\b)[^>]*>",
     "Image without alt text. Describe it, or use alt=\"\" if purely decorative.", 1, False, None),
    ("focus-removed", "medium", {"style"},
     r"outline\s*:\s*(?:none|0)\b",
     "Focus outline removed and no :focus-visible style in this file.", 1, False, r":focus-visible"),
    ("stub", "medium", {"code"},
     r"(?i)\bTODO:?\s*(?:implement|add|fill|replace|your)\b|raise NotImplementedError|throw new Error\([\"']Not implemented",
     "Stub left in the code.", 1, True, None),
    ("fake-data", "medium", {"code", "markup"},
     r"\b(?:mockData|dummyData|fakeData|sampleData|MOCK_[A-Z_]+|DUMMY_[A-Z_]+)\b",
     "Fake data in non-test code. Use a real source, or seed data that is clearly labelled.", 1, True, None),
    ("placeholder-content", "medium", {"code", "markup", "docs"},
     r"(?i)lorem ipsum|\b(?:John|Jane) (?:Doe|Smith)\b|\bAcme(?: Inc| Corp)?\b|\bYour (?:Company|Name|Brand)\b"
     r"|\b(?:Sarah (?:Chen|Johnson)|Michael (?:Chen|Rodriguez)|Emily (?:Rodriguez|Chen)|Alex (?:Johnson|Chen))\b",
     "Placeholder or stock-sample content. Use real content or clearly marked sample data.", 1, True, None),
    ("invented-stat", "medium", {"markup", "docs"},
     r"\b\d{1,3}(?:,\d{3})*\+?\s+(?:happy |satisfied )?(?:customers|users|clients|teams|companies)\b",
     "A user or customer count. Is it real? Remove it if you cannot source it.", 1, True, None),
    ("tls-off", "medium", {"code"},
     r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false",
     "TLS verification turned off.", 1, True, None),
    ("open-cors", "medium", {"code"},
     r"allow_origins\s*=\s*\[\s*[\"']\*[\"']|origin\s*:\s*[\"']\*[\"']|Access-Control-Allow-Origin[\"']?\s*[:,]\s*[\"']\*",
     "CORS open to every origin. Name the real origins.", 1, True, None),
    ("debug-mode", "medium", {"code"},
     r"\.run\([^)]*debug\s*=\s*True|\bbreakpoint\(\)|\bimport pdb\b|\bpdb\.set_trace\(|^\s*debugger;?\s*$",
     "Debug mode or debugger statement left in.", 1, True, None),
    ("raw-html", "medium", {"code", "markup"},
     r"\.innerHTML\s*\+?=|dangerouslySetInnerHTML",
     "Raw HTML insertion. Check the content cannot come from a user (XSS).", 1, True, None),
    ("purple-gradient-tw", "low", {"markup", "style"},
     r"bg-gradient-to-\w+[^\"'`\n]*\b(?:from|via|to)-(?:purple|violet|indigo|fuchsia)-\d{2,3}",
     "Indigo/violet gradient. If it is a deliberate choice for this product, say why in DESIGN.md.", 1, False, None),
    ("gradient-text", "low", {"markup", "style"},
     r"background-clip\s*:\s*text|\bbg-clip-text\b",
     "Gradient text. Does it carry meaning, or is it decoration?", 1, False, None),
    ("transition-all", "low", {"markup", "style"},
     r"\btransition\s*:\s*all\b|\btransition-all\b",
     "transition: all animates everything. Name the properties that should move.", 1, False, None),
    ("z-index-war", "low", {"markup", "style"},
     r"z-index\s*:\s*\d{4,}",
     "Huge z-index. Define a small layer scale instead.", 1, False, None),
    ("copy-cliche", "low", {"markup", "docs"},
     r"(?i)\b(?:seamless(?:ly)?|elevate your|unleash|supercharge|revolutioni[sz]e|game-?changer|cutting-edge|next-level"
     r"|state-of-the-art|empower(?:s|ing)?|unlock the (?:power|potential)|in today'?s (?:fast-paced|digital)"
     r"|robust and scalable|delve|tapestry|all-in-one|one-stop|effortless(?:ly)?)\b",
     "Stock marketing phrase. Say what it does, in the user's words.", 1, True, None),
    ("welcome-heading", "low", {"markup", "docs"},
     r"(?im)(?:<h1[^>]*>|^#\s+)\s*Welcome to\b",
     "\"Welcome to X\" heading. Lead with what the product does.", 1, True, None),
    ("useless-error-copy", "low", {"code", "markup"},
     r"(?i)something went wrong|an (?:unexpected )?error (?:has )?occurred|\boops[!,]",
     "Error message that does not say what failed or how to fix it.", 1, True, None),
    ("decorative-emoji", "low", {"code", "markup", "docs", "style"},
     "[\u2728\U0001F680\u2705\u274C\u26A1\U0001F525\U0001F4A1\U0001F389\U0001F512\U0001F4E6\U0001F31F\U0001F4AF\U0001F3AF\U0001F6E0\U0001F9E0]",
     "Decorative emoji (headings, icons, log prefixes). Use real icons or none.", 3, True, None),
    ("debug-output", "low", {"code"},
     r"\bconsole\.(?:log|debug)\(",
     "Debug output? Use the project's logger, or remove it.", 1, True, None),
    ("restating-comment", "low", {"code"},
     r"(?m)^\s*(?://|#)\s*(?:Import|Define|Initiali[sz]e|Loop through|Iterate over|Create (?:a|an|the) new|Increment|Decrement"
     r"|Return the|Set the|Get the|Call the|Handle the)\b",
     "Comments that restate the code. Keep comments for why, not what.", 3, True, None),
    ("generic-name", "low", {"code"},
     r"\b(?:def|function|const|let|var|func)\s+(?:processData|handleData|doStuff|doSomething|getData|helperFunction|helper|temp|tmp|foo|bar|myFunction|data1|data2|result1|result2)\b",
     "Generic name. Name it for what it means in this domain.", 1, True, None),
    ("silenced-tools", "low", {"code"},
     r"eslint-disable|@ts-ignore|@ts-nocheck|#\s*type:\s*ignore|#\s*noqa|# pylint: disable",
     "Many silenced linter/type checks. Fix the cause instead.", 5, True, None),
    ("any-type", "low", {"code"},
     r":\s*any\b|\bas any\b",
     "Many `any` types. Type the data that crosses boundaries.", 5, True, None),
]
COMPILED = [(i, s, k, re.compile(p), m, n, t, re.compile(u) if u else None) for i, s, k, p, m, n, t, u in RULES]


@dataclass
class Finding:
    file: str
    line: int
    rule: str
    severity: str
    message: str


def is_test_path(path: Path) -> bool:
    parts = {p.lower() for p in path.parts}
    name = path.name.lower()
    return bool(parts & {"test", "tests", "__tests__", "spec", "specs", "e2e", "fixtures", "mocks", "__mocks__", "stories"}) \
        or ".test." in name or ".spec." in name or name.startswith("test_") or name.endswith(("_test.py", "_test.go"))


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def line_text(text: str, line: int) -> str:
    return text.splitlines()[line - 1] if text else ""


def iter_files(root: Path):
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        if path.is_file() and path.name not in SKIP_FILES and path.stat().st_size <= MAX_BYTES:
            yield path


def kinds_for(path: Path) -> set[str]:
    ext = path.suffix.lower()
    kinds = set()
    for name, exts in (("code", CODE), ("markup", MARKUP), ("style", STYLE), ("docs", DOCS)):
        if ext in exts:
            kinds.add(name)
    return kinds


def scan_rules(rel: str, text: str, kinds: set[str], test_file: bool) -> list[Finding]:
    found = []
    for rule_id, sev, rule_kinds, pattern, message, min_count, skip_tests, unless in COMPILED:
        if not (kinds & rule_kinds) or (skip_tests and test_file):
            continue
        if unless and unless.search(text):
            continue
        hits = [m for m in pattern.finditer(text) if "slop-ok" not in line_text(text, line_of(text, m.start()))]
        if rule_id == "hardcoded-credential":
            hits = [m for m in hits if not PLACEHOLDER_SECRET.search(m.group(1))
                    and not re.match(r"sk-|AKIA|ghp_|xox", m.group(1))]
        if len(hits) < min_count:
            continue
        if min_count > 1:
            found.append(Finding(rel, line_of(text, hits[0].start()), rule_id, sev, f"{message} ({len(hits)} in this file)"))
            continue
        for m in hits[:5]:
            found.append(Finding(rel, line_of(text, m.start()), rule_id, sev, message))
        if len(hits) > 5:
            found.append(Finding(rel, line_of(text, hits[5].start()), rule_id, sev, f"...and {len(hits) - 5} more of the same"))
    return found


def scan_special(rel: str, path: Path, text: str, kinds: set[str], test_file: bool) -> list[Finding]:
    found = []
    lines = text.splitlines()
    if "code" in kinds and not test_file:
        for n, line in enumerate(lines, 1):
            if SQL.search(line) and SQL_INTERPOLATION.search(line) and "slop-ok" not in line:
                found.append(Finding(rel, n, "sql-interpolation", "high",
                                     "SQL built from interpolated values. Use parameterized queries."))
        run = 0
        for n, line in enumerate(lines, 1):
            run = run + 1 if COMMENTED_CODE.match(line) else 0
            if run == 3:
                found.append(Finding(rel, n - 2, "commented-out-code", "low",
                                     "Commented-out code. Delete it; version control remembers."))
        if path.stem.lower() in GENERIC_FILE_STEMS:
            found.append(Finding(rel, 1, "catch-all-module", "low",
                                 "Catch-all module name. Name files for the concept they hold."))
    if "style" in kinds:
        for m in GRADIENT.finditer(text):
            for hexcode in HEX.findall(m.group(1)):
                h = hexcode if len(hexcode) == 6 else "".join(c * 2 for c in hexcode)
                r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
                hue, light, sat = colorsys.rgb_to_hls(r, g, b)
                if 235 <= hue * 360 <= 330 and sat >= 0.3 and 0.2 <= light <= 0.85:
                    found.append(Finding(rel, line_of(text, m.start()), "purple-gradient", "low",
                                         "Indigo/violet gradient. If it is a deliberate choice for this product, say why in DESIGN.md."))
                    break
        if len(re.findall(r"!important", text)) > 5:
            found.append(Finding(rel, 1, "important-sprawl", "low",
                                 "More than five !important. Fix the specificity problem instead."))
    return found


def css_metrics(files: list[tuple[Path, str]]) -> list[str]:
    limits = {"border-radius": 4, "font-size": 8, "box-shadow": 4}
    seen = {name: Counter() for name in limits}
    for path, text in files:
        if path.suffix.lower() not in STYLE:
            continue
        for name in limits:
            for value in re.findall(rf"(?<![-\w]){name}\s*:\s*([^;}}{{]+)", text):
                value = re.sub(r"\s+", " ", value.replace("!important", "")).strip().lower()
                if value and not re.search(r"var\(|inherit|unset|initial|none|^0(?:px|rem)?$", value):
                    seen[name][value] += 1
    return [f"distinct {name} values: {len(counter)} (aim for {limits[name]} or fewer; use tokens)"
            for name, counter in seen.items() if len(counter) > limits[name]]


def scan(root: Path):
    findings, metrics_input, scanned = [], [], 0
    base = root if root.is_dir() else root.parent
    for path in iter_files(root):
        kinds = kinds_for(path)
        if not kinds:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        rel = str(path.relative_to(base))
        test_file = is_test_path(path.relative_to(base))
        findings += scan_rules(rel, text, kinds, test_file)
        findings += scan_special(rel, path, text, kinds, test_file)
        metrics_input.append((path, text))
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.file, f.line))
    return findings, css_metrics(metrics_input), scanned


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any high finding exists")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        print(f"slop_scan: {root} does not exist", file=sys.stderr)
        return 2
    findings, metrics, scanned = scan(root)
    counts = Counter(f.severity for f in findings)
    if args.json:
        print(json.dumps({"scanned": scanned, "counts": counts, "findings": [asdict(f) for f in findings],
                          "css_metrics": metrics}, indent=2))
    else:
        print(f"slop_scan: {scanned} files scanned, {len(findings)} findings "
              f"({counts['high']} high, {counts['medium']} medium, {counts['low']} low)")
        for sev in ("high", "medium", "low"):
            group = [f for f in findings if f.severity == sev]
            if group:
                print(f"\n{sev.upper()}")
                for f in group:
                    print(f"  {f.file}:{f.line}  {f.rule}  {f.message}")
        if metrics:
            print("\nCSS consistency")
            for line in metrics:
                print(f"  {line}")
        print("\nThese are smells, not verdicts. Decide each one; a clean scan does not mean the work is good.")
    return 1 if args.strict and counts["high"] else 0


if __name__ == "__main__":
    sys.exit(main())
