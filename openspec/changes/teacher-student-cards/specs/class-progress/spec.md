## ADDED Requirements

### Requirement: The class's students as cards
The system SHALL open the teacher's progress on a card for each student of the class, showing the investment score of the last 7 days, the forecast grade for the class's nearest test, and the week's exercises, percent right, time and active days, sorted by default with the students who need attention first.

#### Scenario: A student who did not practise
- **WHEN** a student has no answers in the last 7 days
- **THEN** the card shows investment 0 and comes before a student who practised every day

### Requirement: The investment score
The system SHALL compute the investment score from the last 7 days as up to 40 points for 5 active days, up to 35 for 90 minutes of practice and up to 25 for 70 exercises, and SHALL show the parts.

#### Scenario: Five days of 14 exercises
- **WHEN** a student answered 14 exercises on each of 5 days
- **THEN** the days part is 40 and the exercises part is 25

### Requirement: A student's details
The system SHALL open, on a card's tap, the student's details: the investment's parts, the readiness in full, the week day by day, and the lessons behind and started.

#### Scenario: Opening a card
- **WHEN** the teacher taps a student's card
- **THEN** a sheet shows the investment's parts, the forecast grade with its range, the last 7 days and the lessons
