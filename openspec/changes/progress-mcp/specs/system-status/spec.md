## ADDED Requirements

### Requirement: Progress over MCP
The system SHALL offer a read-only MCP server whose tools list the classes and give a class's progress, a class's activity and one student's progress in each of their classes, as the teacher's progress and activity screens give them. It SHALL NOT change anything.

#### Scenario: One student
- **WHEN** an MCP client asks for a student's progress by email
- **THEN** it gets, for each of the student's classes, the lessons of the period, the readiness for the next test and the recent activity

### Requirement: Who calls the MCP server
The developer SHALL call the MCP server, and so SHALL a request with the MCP key set in the server's settings; anyone else SHALL be refused, and without a key set only the developer SHALL call it.

#### Scenario: A teacher
- **WHEN** a teacher calls the MCP server
- **THEN** it is refused
