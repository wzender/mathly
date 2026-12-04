## Why

The teacher's progress was tables by lesson; the focus should be the students, each with a short executive summary, and it should work on a phone.

## What Changes

- A "תלמידים" view, first and default: a class line, and a card a student with the investment score, the readiness (forecast grade) and the week (exercises, percent right, time, days).
- The investment score: the last 7 days, active days (5 = 40), time (90 min = 35), exercises (70 = 25).
- A tap opens the student's details: the investment's parts, the readiness in full, the week day by day, the lessons behind and started.
- New `GET /api/classes/{id}/students`.

## Impact

`mathly2/progress.py`, `mathly2/static/teacher_progress.js`, `mathly2/static/app.css`. No migration.
