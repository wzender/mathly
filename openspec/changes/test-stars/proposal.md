## Why
A low grade on home discourages, and the student cannot see what each activity added.

## What Changes
- Home shows five stars for the nearest test instead of a grade, in halves: 5 when the test is set, kept by the daily mission, half a star lost on a day without it (a star in the last week; half of that when at least half the mission was done), half a star back for every two extra rounds.
- The test's page lists what each day of the last two weeks added to the forecast grade, and what it did to the stars.
- The 18:00 reminder speaks of stars.
- The held grade (target 25 above) is removed; the stars are counted from the test's start each time (`m2_held` is no longer read).

## Impact
`forecast.stars`, `realtests._with_stars` / `gains`, `reminders.message`, `home.js`, `improve.js`, `testcard.js`. No migration.
