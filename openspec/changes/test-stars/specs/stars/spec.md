## ADDED Requirements

### Requirement: Five stars kept by the daily mission
The system SHALL show the nearest test on home as five stars in halves that start full, stay on each day the daily mission is done, lose half a star on a day it is not (a star in the last week, half of that when at least half was done), and get half a star back for every two rounds beyond the mission, between 0 and 5.

#### Scenario: A diligent student
- **WHEN** a student does every daily mission until the test
- **THEN** home shows 5 stars every day

#### Scenario: A missed day in the last week
- **WHEN** a day in the last week passes with nothing done
- **THEN** one star is lost

### Requirement: What each day added
The system SHALL show on the test's page, for each day of the last two weeks with activity, how many points it added to the forecast grade and what was done.

#### Scenario: Right answers yesterday
- **WHEN** the student answered right yesterday
- **THEN** yesterday's row shows a positive change and "תרגול"
