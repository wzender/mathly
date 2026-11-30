## ADDED Requirements

### Requirement: No polling from background tabs
The system SHALL ask for photo requests on its timer only while the page is in view, and SHALL look at once when the page comes back into view or a notification arrives.

#### Scenario: A tab in the background
- **WHEN** the student's tab is hidden
- **THEN** no request for photo requests is sent until it is in view again

### Requirement: A light read for the held grade
The system SHALL count the student's answers per day for the held grade with one read of the answers by the student and day, not with the per-day practice view.

#### Scenario: Opening home
- **WHEN** home is opened with a test
- **THEN** the held grade reads only the days of the student's answers since the test was set
