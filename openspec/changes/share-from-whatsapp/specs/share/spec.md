## ADDED Requirements

### Requirement: Sharing the teacher's message to Mathly
The system SHALL offer Mathly in Android's share sheet once it is added to the home screen, and SHALL open a page that reads the shared message (or a pasted one) for a test: its day and the class's lessons it covers.

#### Scenario: A test announced in WhatsApp
- **WHEN** a student shares "ב־16.12 מבחן על דלתון ומשולש שווה שוקיים" to Mathly
- **THEN** the page shows the message, the day 16.12 and the two lessons checked, ready to add

#### Scenario: No AI
- **WHEN** the AI is not available or fails
- **THEN** the page shows the same form empty, to fill by hand

### Requirement: A personal test
The system SHALL let a student add a test for themselves, on a coming day and on their class's lessons, which only they see and which works on their home, forecast and test card as a class test does.

#### Scenario: Only the owner sees it
- **WHEN** a student adds a personal test
- **THEN** their home counts down to it, and their classmates and their teacher do not see it

#### Scenario: Removing it
- **WHEN** the student taps "מחיקה" on its card
- **THEN** the test is gone from their home
