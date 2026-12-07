## ADDED Requirements

### Requirement: An evening reminder only with a reason
The system SHALL send each student with notifications on at most one notification on an evening at 18:00 Israel time, and only when today's mission for a coming test is not done, homework is due tomorrow, or, without a coming test, nothing was practised today.

#### Scenario: The mission is left
- **WHEN** at 18:00 a student with a test in 5 days has answered 4 of today's 20
- **THEN** they get "⏳ עוד 5 ימים למבחן" with "נשארו 16 תשובות למשימת היום" and the grade at stake

#### Scenario: The mission is done
- **WHEN** at 18:00 the student already answered today's 20
- **THEN** no notification is sent

#### Scenario: Never twice
- **WHEN** the server checks again the same evening, or restarts
- **THEN** no second notification is sent
