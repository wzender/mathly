## ADDED Requirements

### Requirement: Homework from a shared worksheet
The system SHALL read a shared worksheet's exercises and, when the student saves it as homework, list it on הגשות with its due day and progress and open each exercise on the board as a graded photographed question.

#### Scenario: A worksheet of four exercises
- **WHEN** a student shares a photo of a worksheet with four exercises and saves it as homework due Thursday
- **THEN** הגשות shows it with "0/4 תרגילים", and each exercise opens on the board with the page above it

#### Scenario: Answers stay on the server
- **WHEN** the draft is shown to the student
- **THEN** it holds the exercises' wording only, not their answers or steps

### Requirement: A test's material on its card
The system SHALL keep the pages and sample exercises of a test's material on the personal test's card.

#### Scenario: Material with a sample question
- **WHEN** a student shares a test's material with one sample question and saves it as a test
- **THEN** the test's card shows the page and the sample question, solvable on the board
