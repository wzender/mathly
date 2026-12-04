## ADDED Requirements

### Requirement: Mastery in one day
The system SHALL mark a skill mastered when the student's last 3 counted answers on it (not given with help) are right, whatever days they were given on.

#### Scenario: Three right in a row today
- **WHEN** a student answers 3 questions of a skill right in a row on one day, without help
- **THEN** the skill is mastered and the path shows it as mastered

#### Scenario: Skills finished before the change
- **WHEN** the one-off migration runs
- **THEN** every skill whose last 3 counted answers are right is marked mastered, and no other
