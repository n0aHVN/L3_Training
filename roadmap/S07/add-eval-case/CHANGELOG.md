# Changelog - add-eval-case

Owner: n0aHVN. Versions follow semantic versioning: MAJOR when the draft format or a script's arguments change,
MINOR when the behaviour or the description changes, PATCH for wording fixes.

A version is deprecated when the next one is merged. The skill is retired when the Mock Project's case loader changes
so that `case_rules.py` no longer matches it, until it is updated.

## 1.1.0 - 2026-12-26

- Changed: the description now says what the skill does, when to use it (also in Vietnamese) and when not to, because
  the project's `testing` skill also mentions evaluation cases. The body and the scripts are unchanged.
- Routing (`../evaluation/trigger-1.1.0.json`, 24 prompts twice): precision 1.0, recall 1.0, the same as 1.0.0. **No
  measured improvement**, and no regression.
- Outcome (`../evaluation/outcome-1.1.0.json`), with the skill against no skill: new cases 18/18 against 18/18;
  broken drafts 6/6 against 1/6.

## 1.0.0 - 2026-12-26

- First release: workflow, `check_case.py`, `add_case.py`, references for the three case types.
- Release evaluation (`../evaluation/trigger-1.0.0.json`, `anthropic/claude-haiku-5.5`, 24 prompts twice):
  precision 1.0, recall 1.0.
