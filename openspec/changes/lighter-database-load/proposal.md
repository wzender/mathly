## Why

Database reads timed out ("The read operation timed out") for part of the requests: open tabs polled for photo requests every 5 seconds even in the background, and each home load read a view that times every answer.

## What Changes

- Polling for photo requests only while the page is in view (it looks at once when it comes back, and on a notification).
- The held grade counts answers per day with one light read of m2_answers (`answers_per_day`) instead of the m2_daily_practice view.

## Impact

`mathly2/static/phone.js`, `mathly2/store.py`, `mathly2/realtests.py`. No migration.
