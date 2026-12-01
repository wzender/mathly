# Proposal

## Why

The developer wants to ask Claude about students' progress (who is behind, who is ready for the test, who practised) without opening the app.

## What Changes

- `POST /api/dev/mcp` is an MCP server (JSON-RPC 2.0 over streamable HTTP, without sessions) that only reads, with four tools:
  `list_classes`, `get_class_progress`, `get_class_activity` and `get_student_progress`. They give what the teacher's progress and
  activity screens give (`progress.py`), so a student is named by email, as there.
- It is called by the developer, or with an MCP key (`MCP_TOKEN` in the Space's settings), since an MCP client cannot sign in.

## Capabilities

### New Capabilities

### Modified Capabilities
- `system-status`: students' progress over MCP.

## Impact

- `mcp_server.py` (new), `config.py` (`MCP_TOKEN`), `main.py`. PRD DEV-8.
