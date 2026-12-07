## ADDED Requirements

### Requirement: The held grade does not drop for a student who does the daily mission
The system SHALL store a target per student and test, opened at the forecast plus 25 (at most 100), keep it on each day the daily mission is done, lower it by a quarter of the gap to the forecast on each day it is not, raise it with the forecast when the forecast passes it, and show the forecast itself on the test day.

#### Scenario: A diligent student
- **WHEN** a student does every daily mission for the 14 days before the test while the forecast rises from 65 to 79
- **THEN** the grade shown stays 90 every day until the test day, when it is the forecast

#### Scenario: The last week
- **WHEN** 7 days or fewer are left and the target is above the forecast
- **THEN** the home shows the target, the forecast and the points left to close

#### Scenario: A missed day
- **WHEN** a day passes without the mission, with target 90 and forecast 70
- **THEN** the target becomes 85

#### Scenario: A test set before the target was stored
- **WHEN** the student opens a test set before this change
- **THEN** its target opens at the grade the student already saw
