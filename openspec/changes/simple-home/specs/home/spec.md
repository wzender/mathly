## ADDED Requirements

### Requirement: A simple home in a fixed order
The system SHALL show the student's home as the nearest test's card (the days, the estimated grade and tomorrow's grade without the mission; the phase with today's mission; the way to raise the grade; completing the lessons left; practice test and simulation), then the current lesson, then all the lessons folded in one line.

#### Scenario: A test in 5 days and lessons to complete
- **WHEN** a student with a test in 5 days and lessons left opens home
- **THEN** the card shows the numbers, the phase, "איך מעלים את הציון", the completing row with "עזרו לי להשלים" and the two tests, and below it the current lesson

#### Scenario: No test
- **WHEN** no test is set
- **THEN** home shows a quiet line, the completing row and the current lesson

### Requirement: New assignments on the הגשות tab
The system SHALL show the number of new assignments as a badge on the הגשות tab, marked when one is late, instead of a chip on home.

#### Scenario: Three new assignments, one late
- **WHEN** a student has three new assignments and one is late
- **THEN** the הגשות tab shows 3 with ⚠
