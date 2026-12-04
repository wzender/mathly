## ADDED Requirements

### Requirement: Closing the gaps is a practice test
The system SHALL offer, when lessons are behind, a practice test of 2 medium or hard questions on each skill of each lesson behind, the earliest first and at most 30 questions, answered without feedback until it is handed in.

#### Scenario: Two lessons behind
- **WHEN** a student with two lessons behind starts the test
- **THEN** it has 2 questions on each of their skills, and nothing says whether an answer is right until it is handed in

### Requirement: Each lesson closes at 90
The system SHALL grade each lesson of the test on its own and SHALL mark every skill of a lesson at 90 or more mastered, so that it is no longer behind.

#### Scenario: One lesson at 100, one at 83
- **WHEN** the test is handed in with 100 on one lesson and 83 on another
- **THEN** the first is no longer behind and the next test covers only the second
