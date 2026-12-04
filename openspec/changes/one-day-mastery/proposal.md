## Why

A student finished every question of a skill in one day and the path still showed it as "learning": mastery needed the last 3 right answers on 2 different days, and no screen said so.

## What Changes

- Mastery is 3 right answers in a row without help, on any days (MASTERY_DAYS = 1).
- A one-off migration marks mastered every skill whose last 3 counted answers are right.
- The words that spoke of two days are fixed (the collection, a round's result).

## Impact

`mathly2/learning.py`, `mathly2/rounds.py`, `mathly2/static/collection.js`, `mathly2/static/round.js`; migration `20261204090000_m2_one_day_mastery.sql`.
