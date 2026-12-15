# Open-source scenario tooling: plan

Generalize this repo's scenario tracking and agent workflow into a project-agnostic open-source tool. Fielder (`Fielder-1.0/e2e/scenarios.yaml`) is the second adopter and drives what's generic. No paid version for now.

## Goal

A team writes intended behaviour as scenarios; agents propose scenarios from tickets and PRs, write and fix tests, and triage failures; coverage is checked in CI. Works with any test framework and repo layout.

## Generic core (extract from here)

- Scenario schema: `scenarios.yaml` + fields added for Fielder: `layer`, `priority`, `ui` (stable/unstable), `status` (proposed/approved), `known_bug`, `source` (ticket/PR).
- `scenarios.py` → CLI: `check`, `render`, `new`, `open`.
- Coverage page (`coverage_template.html`) and `COVERAGE.md`.
- CI workflow, "New test scenario" issue template.
- Test readers: pytest markers (here) and Playwright tags (Fielder); others later.
- Platform mapping from config, not hard-coded driver fixtures.

## Stays here

Appium/Selenium fixtures, Firebase cleanup and seeding, helpers, RandezVous scenarios and conventions.

## Per-project config

One file per repo: scenario file path, test globs + framework, platforms, how to start/reset/seed the app, test accounts.

## Steps

1. Schema v2 here: add the Fielder fields; `pending`/`known_bug` column on the coverage page.
2. Fielder adopts it by copy; note every change needed. That diff is the real generic boundary.
3. Extract into its own repo + package; both repos depend on it.
4. Claude Code plugin: scenario-designer, test-writer and triager agents; `/scenario` command; reads project config.
5. Cross-repo trigger: feature PR → proposed scenarios PR for review.
6. Publish: README, example project, license. Decide on paid features only if outside teams adopt it.

## Principles

- The scenario spec is the durable asset; test code is replaceable.
- People approve scenarios and evidence; agents may fix how a test gets somewhere, never what it checks.
- No vendor or model lock-in in the schema.

## Open questions

- Name and license.
- Python CLI vs Node CLI (Fielder is Node).
- Where results live outside a local run (CI artifacts vs a small hosted store).
