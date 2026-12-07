## Why

The teacher's WhatsApp messages are mostly worksheets, homework and material for a test (photos and PDFs), not only test announcements. The owner chose: homework becomes a task whose exercises are solved on the board; material is attached to the test.

## What Changes

- Sharing takes several photos or a PDF (up to 10 pages); the page takes picked files too.
- The AI (Gemini) reads the message and pages into a server-side draft: kind, title, day, lessons, and every exercise with its answer and steps.
- Homework is saved to הגשות ("📩 מהמורה בוואטסאפ"), with its due day and progress; each exercise is a photographed question on the board, its page above it.
- A test's material is kept on the personal test's card: the pages and the sample exercises.

## Impact

`shared.py`, `boardreview.py` (read_shared), `store.py` (m2_shared), `photoq.py` (a share's page and the way back), `realtests.py` (the card's material); `share.js`, `submissions.js`, `testcard.js`, `photoq.js`, `student.js`, `service-worker.js`, `manifest.webmanifest`, `app.css`. Migration `20261208090000_m2_shared.sql`.
