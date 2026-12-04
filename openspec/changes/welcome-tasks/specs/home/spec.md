## ADDED Requirements

### Requirement: A welcome with two tasks on a new visit
The system SHALL show a student, once on each new visit, a sheet with a task to complete the lessons left (or a compliment when none is left) and a task that raises the readiness for the nearest test most, without the word "פיגור".

#### Scenario: A lesson to complete and a test
- **WHEN** a student with one lesson left and a test in 6 days opens home on a new visit
- **THEN** the sheet offers the completing test and the best round for the test

#### Scenario: Nothing left
- **WHEN** no lesson is left to complete
- **THEN** the sheet compliments the student instead of offering the completing test

### Requirement: The tasks not chosen stay on top
The system SHALL keep the welcome's tasks that were not chosen at the top of home for the rest of the visit, and SHALL not show the sheet again in the same visit.

#### Scenario: One task chosen
- **WHEN** the student chose the readiness task and came back home
- **THEN** only the completing task stays at the top, and the sheet does not open again
