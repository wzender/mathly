## Why
The held grade had a cap that shrank from 25 to 0 over the last 14 days, so a student who did every daily mission still lost about 1.8 points a day (90 → 80 while the real forecast rose 65 → 80), and the 18:00 reminder said the grade drops "without" the mission when it dropped with it too.

## What Changes
- A stored target per student and test (`m2_held`): the forecast plus 25 when the test is set, at most 100.
- A day with the mission keeps the target; a day without loses a quarter of the gap to the forecast; the target follows the forecast up past it. No shrinking cap.
- In the last week the home shows "מחזיקים 90 · כרגע 76 · עוד 14 נקודות לסגור"; on the test day the grade is the forecast itself.
- Tests already set open at the grade already shown.
- The reminder says "בלעדיהן היעד יורד מ־90 ל־86".

## Impact
- Code: `forecast.opening`/`forecast.held`, `realtests._with_held`, `store.held_of`/`save_held`, `reminders.message`, `home.js`, `improve.js`.
- Migration: `20261210090000_m2_held.sql`.
