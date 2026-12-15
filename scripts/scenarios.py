#!/usr/bin/env python3
"""Keep the scenario list, the tests and COVERAGE.md in step.

    python scripts/scenarios.py check    # fail on drift (CI runs this)
    python scripts/scenarios.py render   # rewrite COVERAGE.md and coverage.html
    python scripts/scenarios.py open     # render, then open coverage.html (search, filter, sort, Claude prompts)
    python scripts/scenarios.py new      # add a scenario (prompts; or pass --title etc.), then render

Reads RandezVousUITests/scenarios.yaml and the @pytest.mark.scenario markers in every Tests/**/test.py.
Test files are parsed, not imported, so this needs only PyYAML (no Appium, Selenium or Firebase).
coverage.html also shows each test's latest local result, from reports/test_results.json (written by conftest.py).
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys
import webbrowser
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_FILE = ROOT / "RandezVousUITests" / "scenarios.yaml"
TESTS_DIR = ROOT / "RandezVousUITests" / "Tests"
COVERAGE_FILE = ROOT / "COVERAGE.md"
HTML_FILE = ROOT / "coverage.html"  # gitignored; CI publishes it to GitHub Pages
RESULTS_FILE = ROOT / "RandezVousUITests" / "reports" / "test_results.json"  # gitignored, local runs only
HTML_TEMPLATE = Path(__file__).resolve().parent / "coverage_template.html"
ISSUE_TEMPLATE = "test_scenario.yml"
ISSUE_TEMPLATE_FILE = ROOT / ".github" / "ISSUE_TEMPLATE" / ISSUE_TEMPLATE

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
GAP_STATUSES = ("missing", "partial", "app_gap")


@dataclass
class TestRef:
    path: Path  # relative to ROOT
    function: str
    platform: "str | None"
    marks: list  # [(scenario id, partial note or None)]
    xfail: bool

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


def check_issue_template(categories, errors):
    """The issue form's Categories dropdown lists the categories by hand; keep it in step with scenarios.yaml."""
    if not ISSUE_TEMPLATE_FILE.exists():
        return
    form = yaml.safe_load(ISSUE_TEMPLATE_FILE.read_text())
    field = next((f for f in form.get("body", []) if f.get("id") == "category"), None)
    options = [o for o in (field or {}).get("attributes", {}).get("options", []) if not o.startswith("Other")]
    if options != list(categories):
        errors.append(f"{ISSUE_TEMPLATE_FILE.relative_to(ROOT)}: the Categories options should be "
                      f"{', '.join(categories)} (in that order) plus 'Other', like scenarios.yaml")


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
    note = "; ".join(n for n in (partial and f"partial: {partial}", ref.xfail and "xfail: app gap") if n)
    suffix = f" ({_cell(note)})" if note else ""
    return f"[{ref.name}]({ref.path.as_posix()}){suffix}"


def render_markdown(categories, scenarios, links, statuses):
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
    for p in PLATFORMS:
        counts = Counter(st[p] for st in statuses.values())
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

    lines += ["## Open gaps", "", "Scenarios with a platform that is not fully covered.", "",
              "| ID | Scenario | Platforms | Setup |", "|---|---|---|---|"]
    for s in scenarios:
        plats = [PLATFORM_LABELS[p] for p in PLATFORMS if statuses[s["id"]][p] in GAP_STATUSES]
        if plats:
            lines.append(f"| {s['id']} | {_cell(s['title'])} | {', '.join(plats)} | {_cell(s.get('setup', ''))} |")
    return "\n".join(lines) + "\n"


def statuses_for(scenarios, links):
    return {s["id"]: {p: status(s, p, links[s["id"]][p]) for p in PLATFORMS} for s in scenarios}


def _git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def repo_info():
    """GitHub URL, and the branch links should point at: a PR's branch in CI (checked out detached, so git
    can't name it), else this one if it's on origin, else main."""
    remote = _git("remote", "get-url", "origin")
    match = re.search(r"github\.com[:/](.+?)(?:\.git)?$", remote)
    url = f"https://github.com/{match.group(1)}" if match else ""
    branch = os.environ.get("GITHUB_HEAD_REF")
    if not branch:
        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
        if branch == "HEAD" or not _git("rev-parse", "--verify", "-q", f"origin/{branch}"):
            branch = "main"
    return url, branch, _git("rev-parse", "--short", "HEAD") or "unknown"


def scenario_lines():
    """{scenario id: line number in scenarios.yaml}, for Edit links."""
    lines = {}
    for n, line in enumerate(SCENARIOS_FILE.read_text().splitlines(), 1):
        m = re.match(r"\s*-\s+id:\s*([A-Z]+-\d{3})", line)
        if m:
            lines[m.group(1)] = n
    return lines


def load_results():
    """{test path relative to RandezVousUITests/::function, lowercased: latest local result}. Lowercased because
    pytest spells paths as the disk does (tests/) and git as it was committed (Tests/)."""
    try:
        return {k.lower(): v for k, v in json.loads(RESULTS_FILE.read_text()).items()}
    except (OSError, ValueError):
        return {}


def render_html(categories, scenarios, links, statuses):
    url, branch, commit = repo_info()
    results = load_results()
    suite_root = TESTS_DIR.parent.relative_to(ROOT)
    yaml_rel = SCENARIOS_FILE.relative_to(ROOT).as_posix()
    line_of = scenario_lines()
    data = {
        "meta": {
            "branch": branch, "commit": commit, "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "yamlUrl": f"{url}/blob/{branch}/{yaml_rel}",
            "newIssueUrl": f"{url}/issues/new?template={ISSUE_TEMPLATE}",
            "hasResults": bool(results),
        },
        "platforms": PLATFORM_LABELS,
        "gapStatuses": GAP_STATUSES,
        "categories": categories,
        "scenarios": [{
            "id": s["id"], "title": s["title"], "categories": s["categories"], "path": s["path"],
            "setup": s.get("setup", ""), "notes": s.get("notes", ""), "status": statuses[s["id"]],
            "editUrl": f"{url}/edit/{branch}/{yaml_rel}#L{line_of.get(s['id'], 1)}",
            "tests": [{
                "platform": p, "name": r.name, "partial": partial, "xfail": r.xfail, "path": r.path.as_posix(),
                "url": f"{url}/blob/{branch}/{r.path.as_posix()}",
                "result": results.get(f"{r.path.relative_to(suite_root).as_posix()}::{r.function}".lower()),
            } for p in PLATFORMS for r, partial in links[s["id"]][p]],
        } for s in scenarios],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return HTML_TEMPLATE.read_text().replace("/*DATA*/", payload)


# ---- new scenario --------------------------------------------------------------------------------

def _yaml_scalar(value):
    """value as a one-line YAML scalar, quoted only when it needs to be."""
    value = " ".join(str(value).split())
    return yaml.safe_dump({"k": value}, width=10_000, allow_unicode=True)[3:].rstrip("\n")


def _ask(prompt, default=None):
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{prompt}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nCancelled, nothing added.")
    return answer or (default or "")


def _ask_categories(categories):
    names = list(categories)
    for i, name in enumerate(names, 1):
        print(f"  {i}. {name} - {categories[name]}")
    while True:
        picked = _ask("Categories (numbers, comma-separated; the first is where it's listed)")
        try:
            return [names[int(x) - 1] for x in picked.replace(" ", "").split(",") if x]
        except (ValueError, IndexError):
            print("  Enter numbers from the list, e.g. 3,1")


def add_scenario(args, categories, scenarios):
    interactive = sys.stdin.isatty()

    def need(value, flag, prompt, **kw):
        if value:
            return value
        if not interactive:
            sys.exit(f"Missing --{flag} (not a terminal, so I can't ask)")
        return _ask(prompt, **kw)

    title = need(args.title, "title", "Title (the expected behavior, one line)")
    cats = args.category or (_ask_categories(categories) if interactive else None)
    if not cats:
        sys.exit("Missing --category")
    unknown = [c for c in cats if c not in categories]
    if unknown:
        sys.exit(f"Unknown category {', '.join(unknown)}. Use one of: {', '.join(categories)} "
                 f"(or add a category at the top of {SCENARIOS_FILE.name})")
    path = need(args.path, "path", "Path (happy/unhappy)", default="happy")
    platforms = need(args.platforms, "platforms", "Platforms (ios,web,android)", default="ios,web")
    setup = need(args.setup, "setup", "Data setup")
    notes = args.notes if args.notes is not None else (_ask("Notes (optional)") if interactive else "")

    # Prefix: the one already used for scenarios listed under this category.
    used = Counter(s["id"].split("-")[0] for s in scenarios if s.get("categories", [None])[0] == cats[0])
    prefix = args.prefix or (used.most_common(1)[0][0] if used else "")
    if not prefix:
        prefix = need(None, "prefix", f"ID prefix for the new category {cats[0]} (e.g. PRF)").upper()
    numbers = [int(s["id"].split("-")[1]) for s in scenarios if s["id"].startswith(prefix + "-")]
    sid = f"{prefix}-{(max(numbers) if numbers else 0) + 1:03d}"

    block = [
        f"  - id: {sid}",
        f"    title: {_yaml_scalar(title)}",
        f"    categories: [{', '.join(cats)}]",
        f"    path: {path}",
        f"    platforms: [{', '.join(p.strip() for p in platforms.split(','))}]",
        f"    setup: {_yaml_scalar(setup)}",
    ]
    if notes:
        block.append(f"    notes: {_yaml_scalar(notes)}")

    original = SCENARIOS_FILE.read_text()
    lines = original.rstrip("\n").split("\n")
    # Insert after the last scenario with this prefix, so the file stays grouped; else at the end.
    last = max((n - 1 for i, n in scenario_lines().items() if i.startswith(prefix + "-")), default=None)
    at = len(lines)
    if last is not None:
        at = last + 1
        while at < len(lines) and not re.match(r"  (- id:|# )", lines[at]):
            at += 1
        while lines[at - 1].strip() == "":
            at -= 1
    lines[at:at] = [""] + block
    SCENARIOS_FILE.write_text("\n".join(lines) + "\n")

    errors = []
    load_scenarios(errors)
    if errors:
        SCENARIOS_FILE.write_text(original)
        sys.exit("Not added:\n  - " + "\n  - ".join(errors))
    print(f"Added {sid}: {title}")
    print(f'Link tests with  @pytest.mark.scenario("{sid}")')
    return sid


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "render", "open", "new"))
    new = parser.add_argument_group("new (anything left out is asked for)")
    new.add_argument("--title")
    new.add_argument("--category", action="append", help="repeat for several; the first is where it's listed")
    new.add_argument("--path", choices=PATHS)
    new.add_argument("--platforms", help="comma-separated: ios,web,android")
    new.add_argument("--setup")
    new.add_argument("--notes")
    new.add_argument("--prefix", help="ID prefix, only needed for a category with no scenarios yet")
    args = parser.parse_args()

    errors = []
    categories, scenarios = load_scenarios(errors)
    if args.command == "new":
        if errors:
            sys.exit("Fix scenarios.yaml first:\n  - " + "\n  - ".join(errors))
        add_scenario(args, categories, scenarios)
        categories, scenarios = load_scenarios(errors)
        args.command = "render"
    check_issue_template(categories, errors)
    tests = collect_tests(errors)
    links = link_tests(scenarios, tests, errors)
    if errors:
        print(f"{len(errors)} problem(s):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    statuses = statuses_for(scenarios, links)
    output = render_markdown(categories, scenarios, links, statuses)
    if args.command in ("render", "open"):
        COVERAGE_FILE.write_text(output)
        HTML_FILE.write_text(render_html(categories, scenarios, links, statuses))
        print(f"Wrote {COVERAGE_FILE.name} and {HTML_FILE.name} ({len(scenarios)} scenarios, {len(tests)} tests)")
        if args.command == "open":
            webbrowser.open(HTML_FILE.as_uri())
        return 0
    current = COVERAGE_FILE.read_text() if COVERAGE_FILE.exists() else ""
    if current != output:
        print("COVERAGE.md is out of date: run  python scripts/scenarios.py render  and commit it.", file=sys.stderr)
        return 1
    print(f"OK: {len(scenarios)} scenarios, {len(tests)} tests, COVERAGE.md up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
