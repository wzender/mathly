## Why

The owner asked for a smart reminder for their son at 18:00: a nudge only when practice or homework is actually left.

## What Changes

- At 18:00 Israel time, at most one push notification a student and day, only with a reason: the test's daily mission not done (answers left and the grade at stake), WhatsApp homework due tomorrow, or no practice at all on a day without a coming test.
- Claimed per student and day (m2_reminders), checked every five minutes until 20:30.
- The notifications switch says what it brings; the morning report shows whether push is on.

## Impact

`mathly2/reminders.py` (new), `main.py`, `store.py`, `report.py`, `static/notifications.js`. Migration `20261209090000_m2_reminders.sql`.
