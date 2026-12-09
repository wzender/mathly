## Why
A low grade on home discourages, and the student cannot see what each activity added.

## What Changes
- Home shows ten stars for the nearest test instead of a grade: 10 when the test is set, kept by the daily mission, part of a star lost on a day without it (½ / 1 / 1½ by how near the test is, in proportion to what was left undone), a quarter back for each extra round.
- The test's page lists what each day of the last two weeks added to the forecast grade, and what it did to the stars.
- The 18:00 reminder speaks of stars.
- The held grade (target 25 above) is removed; the stars are counted from the test's start each time (`m2_held` is no longer read).

## Impact
`forecast.stars`, `realtests._with_stars` / `gains`, `reminders.message`, `home.js`, `improve.js`, `testcard.js`. No migration.
