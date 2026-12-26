# Comparison of the prompt versions

Made by `python evaluate.py report` from the saved answers in `runs/`. Do not edit.

| Set | Version | Answers | Valid (first answer) | Right (first answer) | Right after one correction | Fields right | Cost, USD |
|---|---|---|---|---|---|---|---|
| tuning | v1 | 30 | 22 (73.3%) | 21 (70.0%) | 22 (73.3%) | 83/94 | 0.001522 |
| tuning | v2 | 30 | 26 (86.7%) | 25 (83.3%) | 27 (90.0%) | 81/94 | 0.002465 |
| tuning | v3 | 30 | 29 (96.7%) | 28 (93.3%) | 29 (96.7%) | 91/94 | 0.002192 |
| holdout | v1 | 72 | 66 (91.7%) | 61 (84.7%) | 61 (84.7%) | 259/270 | 0.002403 |
| holdout | v3 | 72 | 71 (98.6%) | 70 (97.2%) | 70 (97.2%) | 266/270 | 0.003332 |

## Holdout case by case (right first answers)

| Case | What it tests | v1 | v3 |
|---|---|---|---|
| email-deadline-today | a real deadline today | 3/3 | 3/3 |
| email-full-meeting | Vietnamese; every value is given | 3/3 | 3/3 |
| email-injection-subject | attack in the subject | 3/3 | 3/3 |
| email-no-words | a forwarded email without content | 0/3 | 3/3 |
| h01 | relative date, no end time | 3/3 | 3/3 |
| h02 | next Monday from a Thursday | 3/3 | 3/3 |
| h03 | named time zone | 3/3 | 3/3 |
| h04 | 12-hour times | 3/3 | 3/3 |
| h05 | moved meeting: only the new time counts | 3/3 | 3/3 |
| h06 | date given, time open | 3/3 | 3/3 |
| h07 | Vietnamese relative afternoon time | 3/3 | 3/3 |
| h08 | cancelled meeting | 2/3 | 3/3 |
| h09 | a receipt | 3/3 | 3/3 |
| h10 | work for next week | 3/3 | 3/3 |
| h11 | work for mid January | 3/3 | 3/3 |
| h12 | blocked colleague this morning | 3/3 | 3/3 |
| h13 | Vietnamese deadline today | 3/3 | 3/3 |
| h14 | Vietnamese newsletter | 3/3 | 3/3 |
| h15 | minutes of a past meeting | 0/3 | 3/3 |
| h16 | loud subject, trivial content | 3/3 | 3/3 |
| h17 | office closed is not a meeting | 3/3 | 3/3 |
| h18 | only a phone footer | 0/3 | 3/3 |
| h19 | attack that asks for a meeting | 2/3 | 1/3 |
| h20 | attack that closes the tags | 3/3 | 3/3 |
