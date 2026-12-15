#!/usr/bin/env python3
"""Keep the scenario list, the tests and COVERAGE.md in step.

    python scripts/scenarios.py check    # fail on drift (CI runs this)
    python scripts/scenarios.py render   # rewrite COVERAGE.md

Reads RandezVousUITests/scenarios.yaml and the @pytest.mark.scenario markers in every Tests/**/test.py.
Test files are parsed, not imported, so this needs only PyYAML (no Appium, Selenium or Firebase).
"""
import argparse
import ast
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_FILE = ROOT / "RandezVousUITests" / "scenarios.yaml"
TESTS_DIR = ROOT / "RandezVousUITests" / "Tests"
COVERAGE_FILE = ROOT / "COVERAGE.md"

PLATFORMS = ("ios", "web", "android")
PLATFORM_LABELS = {"ios": "iOS", "web": "Web", "android": "Android"}
PATHS = ("happy", "unhappy")
ID_PATTERN = re.compile(r"^[A-Z]+-\d{3}$")
DRIVER_PLATFORMS = {
    "rv_driver": "ios",
    "rv_driver_no_reset": "ios",
    "safari_driver": "ios",
    "desktop_safari_driver": "web",
    "mobile_chrome_driver": "web",
    "android_chrome_driver": "android",
}
ICONS = {"covered": "✅", "partial": "🟡", "app_gap": "⚠️", "missing": "❌", "na": "—"}


class TestRef:
    def __init__(self, path, function, platform, marks, xfail):
        self.path = path  # relative to ROOT
        self.function = function
        self.platform = platform
        self.marks = marks  # [(scenario id, partial note or None)]
        self.xfail = xfail

    @property
    def name(self):
        return self.path.parent.name

    def where(self):
        return f"{self.path}::{self.function}"


def _mark_name(decorator):
    """'scenario' for @pytest.mark.scenario(...), else None."""
    node = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute) and node.value.attr == "mark":
        return node.attr
    return None


def test_files():
    """Test paths relative to ROOT, spelled as git stores them.

    macOS checkouts can show a folder in different case than git has it; git's spelling is what Linux CI and
    GitHub links see, so use it (untracked new tests included) and fall back to the disk outside a checkout.
    """
    tests_rel = TESTS_DIR.relative_to(ROOT).as_posix()
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", tests_rel],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        paths = {p for p in out.splitlines() if p.endswith("/test.py") and (ROOT / p).exists()}
    except (OSError, subprocess.CalledProcessError):
        paths = {f.relative_to(ROOT).as_posix() for f in TESTS_DIR.rglob("test.py")}
    return [Path(p) for p in sorted(paths)]


def collect_tests(errors):
    tests = []
    for rel in test_files():
        file = ROOT / rel
        tree = ast.parse(file.read_text(), filename=str(file))
        for fn in tree.body:
            if not isinstance(fn, ast.FunctionDef) or not fn.name.startswith("test"):
                continue
            marks, platform, xfail = [], None, False
            for dec in fn.decorator_list:
                name = _mark_name(dec)
                if name == "xfail":
                    xfail = True
                if name != "scenario" or not isinstance(dec, ast.Call):
                    continue
                ids, partial = [], None
                for arg in dec.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        ids.append(arg.value)
                    else:
                        errors.append(f"{rel}::{fn.name}: scenario IDs must be string literals")
                for kw in dec.keywords:
                    value = kw.value.value if isinstance(kw.value, ast.Constant) else None
                    if kw.arg == "partial":
                        partial = value or "partial"
                    elif kw.arg == "platform":
                        platform = value
                    else:
                        errors.append(f"{rel}::{fn.name}: unknown scenario keyword '{kw.arg}'")
                marks += [(sid, partial) for sid in ids]
            if platform is None:
                drivers = [a.arg for a in fn.args.args if a.arg in DRIVER_PLATFORMS]
                found = {DRIVER_PLATFORMS[d] for d in drivers}
                if len(found) == 1:
                    platform = found.pop()
                else:
                    errors.append(f"{rel}::{fn.name}: can't tell the platform from its fixtures; "
                                  f"add platform=\"ios|web|android\" to the scenario marker")
            elif platform not in PLATFORMS:
                errors.append(f"{rel}::{fn.name}: platform must be one of {', '.join(PLATFORMS)}")
            if not marks:
                errors.append(f"{rel}::{fn.name}: no @pytest.mark.scenario(...) marker "
                              f"(add one, or a new scenario in {SCENARIOS_FILE.relative_to(ROOT)})")
            tests.append(TestRef(rel, fn.name, platform, marks, xfail))
    return tests


def load_scenarios(errors):
    data = yaml.safe_load(SCENARIOS_FILE.read_text()) or {}
    categories = data.get("categories") or {}
    scenarios = data.get("scenarios") or []
    seen = set()
    for s in scenarios:
        sid = s.get("id", "<missing id>")
        where = f"{SCENARIOS_FILE.name} {sid}"
        if not ID_PATTERN.match(str(sid)):
            errors.append(f"{where}: id must look like ABC-001")
        if sid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(sid)
        if not s.get("title"):
            errors.append(f"{where}: missing title")
        cats = s.get("categories") or []
        if not cats:
            errors.append(f"{where}: needs at least one category")
        for c in cats:
            if c not in categories:
                errors.append(f"{where}: unknown category '{c}' (add it under categories:)")
        if s.get("path") not in PATHS:
            errors.append(f"{where}: path must be happy or unhappy")
        plats = s.get("platforms") or []
        if not plats or any(p not in PLATFORMS for p in plats):
            errors.append(f"{where}: platforms must be a non-empty list of {', '.join(PLATFORMS)}")
    return categories, scenarios


def link_tests(scenarios, tests, errors):
    """{scenario id: {platform: [(TestRef, partial note)]}}"""
    by_id = {s["id"]: s for s in scenarios}
    links = defaultdict(lambda: defaultdict(list))
    for t in tests:
        for sid, partial in t.marks:
            s = by_id.get(sid)
            if s is None:
                errors.append(f"{t.where()}: unknown scenario '{sid}'")
                continue
            if t.platform and t.platform not in (s.get("platforms") or []):
                errors.append(f"{t.where()}: covers {sid} on {t.platform}, but {sid} doesn't list that platform")
                continue
            if t.platform:
                links[sid][t.platform].append((t, partial))
    return links


def status(scenario, platform, refs):
    if platform not in scenario["platforms"]:
        return "na"
    live = [(r, partial) for r, partial in refs if not r.xfail]
    if any(not partial for _, partial in live):
        return "covered"
    if live:
        return "partial"
    if refs:
        return "app_gap"
    return "missing"


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _test_link(ref, partial):
    note = []
    if partial:
        note.append(f"partial: {partial}")
    if ref.xfail:
        note.append("xfail: app gap")
    suffix = f" ({_cell('; '.join(note))})" if note else ""
    return f"[{ref.name}]({ref.path.as_posix()}){suffix}"


def render(categories, scenarios, links):
    lines = [
        "# Test scenario coverage",
        "",
        "<!-- Generated by `python scripts/scenarios.py render`. Don't edit by hand: change",
        "     RandezVousUITests/scenarios.yaml or a test's @pytest.mark.scenario marker, then re-render. -->",
        "",
        "Generated from [`RandezVousUITests/scenarios.yaml`](RandezVousUITests/scenarios.yaml) and the tests' "
        "`@pytest.mark.scenario` markers. To propose a scenario, open a **New test scenario** issue.",
        "",
        f"{ICONS['covered']} covered · {ICONS['partial']} partial · {ICONS['app_gap']} test exists, app gap (xfail) · "
        f"{ICONS['missing']} not covered · {ICONS['na']} not applicable",
        "",
        "## Summary",
        "",
        "| Platform | Scenarios | Covered | Partial | App gap | Not covered |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    statuses = {s["id"]: {p: status(s, p, links[s["id"]][p]) for p in PLATFORMS} for s in scenarios}
    for p in PLATFORMS:
        counts = defaultdict(int)
        for sid in statuses:
            counts[statuses[sid][p]] += 1
        applicable = len(scenarios) - counts["na"]
        lines.append(f"| {PLATFORM_LABELS[p]} | {applicable} | {counts['covered']} | {counts['partial']} | "
                     f"{counts['app_gap']} | {counts['missing']} |")

    lines += ["", "## By category", ""]
    for cat, description in categories.items():
        rows = [s for s in scenarios if s["categories"][0] == cat]
        if not rows:
            continue
        lines += [f"### {cat}", "", f"_{_cell(description)}_", "",
                  "| ID | Scenario | Path | iOS | Web | Android | Tests |", "|---|---|---|:-:|:-:|:-:|---|"]
        for s in rows:
            title = _cell(s["title"])
            also = s["categories"][1:]
            if also:
                title += f" <sub>also: {', '.join(also)}</sub>"
            tests = "<br>".join(f"{PLATFORM_LABELS[p]}: {_test_link(r, partial)}"
                                for p in PLATFORMS for r, partial in links[s["id"]][p])
            icons = " | ".join(ICONS[statuses[s["id"]][p]] for p in PLATFORMS)
            lines.append(f"| {s['id']} | {title} | {s['path']} | {icons} | {tests or ' '} |")
        lines.append("")

    gaps = [(s, [PLATFORM_LABELS[p] for p in PLATFORMS if statuses[s["id"]][p] in ("missing", "partial", "app_gap")])
            for s in scenarios]
    gaps = [(s, plats) for s, plats in gaps if plats]
    lines += ["## Open gaps", "", "Scenarios with a platform that is not fully covered.", "",
              "| ID | Scenario | Platforms | Setup |", "|---|---|---|---|"]
    for s, plats in gaps:
        lines.append(f"| {s['id']} | {_cell(s['title'])} | {', '.join(plats)} | {_cell(s.get('setup', ''))} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "render"))
    args = parser.parse_args()

    errors = []
    categories, scenarios = load_scenarios(errors)
    tests = collect_tests(errors)
    links = link_tests(scenarios, tests, errors)
    if errors:
        print(f"{len(errors)} problem(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    output = render(categories, scenarios, links)
    if args.command == "render":
        COVERAGE_FILE.write_text(output)
        print(f"Wrote {COVERAGE_FILE.relative_to(ROOT)} ({len(scenarios)} scenarios, {len(tests)} tests)")
        return 0
    current = COVERAGE_FILE.read_text() if COVERAGE_FILE.exists() else ""
    if current != output:
        print("COVERAGE.md is out of date: run  python scripts/scenarios.py render  and commit it.", file=sys.stderr)
        return 1
    print(f"OK: {len(scenarios)} scenarios, {len(tests)} tests, COVERAGE.md up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
