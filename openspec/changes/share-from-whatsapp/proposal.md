## Why

The owner's son's teacher announces tests in WhatsApp, not in Mathly, so his home shows no test, no estimated grade and no daily mission. The owner asked to connect WhatsApp; reading a group automatically is not allowed, so the student shares the message to Mathly (Android's share sheet), or pastes it.

## What Changes

- The manifest's share_target and the service worker (registered on every visit) take a shared message or photo and open #/share.
- #/share: the AI reads the message's test (day, lessons of the class); the student checks and adds a personal test. A photo can be solved as a photographed question instead.
- Personal tests: m2_tests.owner_id; only the owner sees them; they work as class tests on the owner's home, forecast and test card, which can remove them.

## Impact

`mathly2/shared.py` (new), `store.py`, `realtests.py`, `rounds.py`, `ai.py`, `main.py`; `static/share.js` (new), `service-worker.js`, `manifest.webmanifest`, `app.js`, `student.js`, `home.js`, `testcard.js`, `app.css`. Migration `20261207090000_m2_personal_tests.sql` (owner_id, and the AI usage feature 'notice').
