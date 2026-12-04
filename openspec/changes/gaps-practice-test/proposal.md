## Why

Closing the gaps should be a practice test that proves the lessons, with every skill checked, not a round of 5 questions a lesson with instant feedback.

## What Changes

- "מבחן השלמת פיגור": the quiz sheet, untimed, no feedback until handed in.
- 2 medium or hard questions on each skill of each lesson behind, the earliest first, at most 30 (the rest in the next one).
- Each lesson at 90 or more is closed (its skills mastered, no longer behind); the wrong questions go to the review list.

## Impact

`mathly2/rounds.py` (draw_gaps, GAP_PER_SKILL, GAP_MAX, GAP_PASS from 90), `mathly2/quizzes.py`, `mathly2/attempts.py`, `mathly2/static/quiz.js`, `mathly2/static/student.js`, `mathly2/static/home.js`, `mathly2/static/improve.js`. No new migration (the kind `gaps_round` stays).
