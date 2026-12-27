---
name: dod-exercise
description: Completes the DoD checklist exercises of one AIM training module (G1 to G9) end to end - reads the criteria in the browser, builds evidence folders under DoD/, tests them, pushes to GitHub, then fills in the self-assessment, evidence links and notes. Use when the user asks to do DoD exercises, "làm bài DoD", "làm đề G2", or to fill in the page aim-training-tan.vercel.app/dod. Not for general questions about the roadmap.
---

# DoD exercise

Input: a module (for example G2 Skill) and the item numbers. If the module is missing, ask.

```
- [ ] 1. Read the criteria
- [ ] 2. Agree on model runs
- [ ] 3. Build the evidence
- [ ] 4. Test and score
- [ ] 5. Push
- [ ] 6. Fill in the page
- [ ] 7. Verify and report
```

## 1. Read the criteria

- Open `https://aim-training-tan.vercel.app/dod?m=m<number>` in the built-in browser. If it asks for a login, stop and let the user sign in.
- Copy the text of each item and open the lessons linked to it. The lesson text is on the public site `roadmap-knowledge-flow.vercel.app`, for example `/pe/12-structured-output.html`.
- Read the module section in `docs/L3a-roadmap.md` when that file exists.

## 2. Agree on model runs

List the items that need real measurements. If they need a model, ask which model and effort to use, because the runs use the user's quota. Use only what the user chose.

## 3. Build the evidence

- Folder: `DoD/G<number>-<Name>/<two digits>-<slug>/`, one per item, each with a `README.md` in Vietnamese: evidence links, result, how it was checked, what is missing.
- Graders open only the item's folder link, so each folder holds its own prompts, data, code, outputs, results and tests, and nothing links or imports outside it. Every number quoted in the folder's README or in the page note comes from a file inside that folder. Copy shared files into each folder that needs them, and test every folder on its own. `DoD/G1-Prompt` is the reference example.
- Freeze datasets and expected answers before any model run. If a scorer changes later, say so in the README.
- For a model run, give each subagent one prompt file and one output file, then check its transcript for other files it opened.
- If a provider refuses a run, record it as not measured. Do not reword the prompt to get around the refusal.

## 4. Test and score

Run the tests and the scorer. After 3 failed fix rounds on the same problem, stop and report it.

Self-assessment, compared with the full text of the criterion:

- **Đạt**: every part is done and has evidence in the folder.
- **Một phần**: a part is missing or was never executed. Name it and say what would complete it.
- **Chưa đạt**: no usable evidence.

Never invent numbers, and report results that show no improvement. A mentor confirms each Đạt.

## 5. Push

- The repository is public. Stage only the DoD folder and files the user agreed to publish, and check the staged list for secrets and internal documents.
- Commit and push, then check that each folder link opens without a login.

## 6. Fill in the page

- Evidence link: the item's own folder, `https://github.com/<owner>/<repo>/tree/main/DoD/<module>/<item>`. Never the repository home page.
- Note, in Vietnamese: what was done, the main result, the limits, and that AI helped.
- Do not change items outside the request. Save once.

## 7. Verify and report

Reload the page and compare every item with what was entered. Report the status per item, the items that are not Đạt with the next step, and anything the user has to do.
