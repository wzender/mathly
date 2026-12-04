"""An MCP server (Model Context Protocol) for reading students' progress from Claude or another MCP client.

    POST /api/dev/mcp        JSON-RPC 2.0, the "streamable HTTP" transport without sessions or streams (each call is one answer)

Read by the developer, or with `Authorization: Bearer <MCP_TOKEN>` (an MCP client cannot sign in with Google). Without MCP_TOKEN set,
only the developer can read it. It only reads: every tool gives what the teacher's progress and activity screens give (progress.py),
so a student is named by email, as there."""
from __future__ import annotations

import json
import secrets
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from . import progress

router = APIRouter(prefix="/api/dev")

PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")    # newest first; the client's is used if we know it
READER = {"email": "mcp", "roles": ["developer"]}         # who the tools read as: every class, nothing written

INSTRUCTIONS = ("Mathly: students' progress in mathematics, read only. Start with list_classes; then get_class_progress (lessons per "
                "period and readiness for the next test), get_class_activity (practice and time per student) or get_student_progress "
                "(one student by email, in each of their classes). Students are named by email; do not repeat emails beyond the person asking.")


def _allowed(request: Request) -> None:
    """The MCP key, else a signed-in developer (as report.py)."""
    token = request.app.state.settings.mcp_token
    header = request.headers.get("authorization", "")
    given = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if token and given and secrets.compare_digest(given, token):
        return
    from .auth import signed_in
    from .status import developer
    developer(request, signed_in(request))


# ---- the tools ----

def list_classes(request: Request) -> dict:
    store = request.app.state.store
    return {"classes": [{"id": c["id"], "name": c["name"], "teacher": c.get("teacher_email"), "students": len(store.members(c["id"]))}
                        for c in sorted(store.classes(), key=lambda c: c["name"])]}


def get_class_progress(request: Request, class_id: int, period: int | None = None) -> dict:
    return progress.class_progress(class_id, request, period=period, user=READER)


def get_class_activity(request: Request, class_id: int, days: int = 14) -> dict:
    return progress.class_activity(class_id, request, days=days, user=READER)


def get_student_progress(request: Request, email: str, period: int | None = None, days: int = 14) -> dict:
    email = email.strip().lower()
    classes = request.app.state.store.classes_of_student(email)
    if not classes:
        raise HTTPException(404, "התלמיד לא נמצא באף כיתה")
    found = []
    for klass in classes:
        board = progress.class_progress(klass["id"], request, period=period, user=READER)
        activity = progress.class_activity(klass["id"], request, days=days, user=READER)
        mine = next((s for s in board["students"] if s["email"] == email), None)
        names = {l["id"]: l for l in board["lessons"]}
        lessons = [{"id": i, "name": names[i]["name"], "due_date": names[i]["due_date"], **row}
                   for i, row in (mine["lessons"].items() if mine else []) if i in names]
        test = None
        if board["test"]:
            row = next((s for s in board["test"]["students"] if s["email"] == email), None)
            test = {k: v for k, v in board["test"].items() if k != "students"} | {"me": row}
        found.append({"class": board["class"], "period": board["period"], "as_of": board["as_of"],
                      "signed_in": bool(mine and mine["signed_in"]), "lessons": lessons, "test": test,
                      "activity": next((s for s in activity["students"] if s["email"] == email), None)})
    return {"email": email, "classes": found}


PERIOD = {"type": "integer", "enum": [1, 2], "description": "1: September–December, 2: January–June. Default: the current one"}
DAYS = {"type": "integer", "enum": list(progress.ACTIVITY_DAYS), "description": "The recent window in days (default 14)"}
TOOLS: dict[str, tuple[Callable[..., dict], dict]] = {
    "list_classes": (list_classes, {
        "description": "Every class: id, name, teacher and number of students.",
        "inputSchema": {"type": "object", "properties": {}}}),
    "get_class_progress": (get_class_progress, {
        "description": "A class's progress, as its teacher sees it: for each student and each lesson of the period, its state "
                       "(completed, learning, not_started), the percent of skills mastered, the best quiz grade and whether the student is "
                       "behind the lesson's date; and each student's readiness for the class's next test.",
        "inputSchema": {"type": "object", "properties": {"class_id": {"type": "integer"}, "period": PERIOD}, "required": ["class_id"]}}),
    "get_class_activity": (get_class_activity, {
        "description": "A class's activity: for each student, practice answers (and right ones), estimated minutes, quizzes and tests "
                       "handed in and active days, since the school year began and over the recent days, day by day.",
        "inputSchema": {"type": "object", "properties": {"class_id": {"type": "integer"}, "days": DAYS}, "required": ["class_id"]}}),
    "get_student_progress": (get_student_progress, {
        "description": "One student's progress by email, in each class they belong to: lessons of the period, readiness for the next "
                       "test and recent activity.",
        "inputSchema": {"type": "object", "properties": {"email": {"type": "string"}, "period": PERIOD, "days": DAYS},
                        "required": ["email"]}}),
}
for _, spec in TOOLS.values():
    spec["annotations"] = {"readOnlyHint": True, "openWorldHint": False}


# ---- JSON-RPC ----

def _error(id_: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _call(request: Request, params: dict) -> dict:
    name, args = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS or not isinstance(args, dict):
        raise ValueError(f"unknown tool: {name}")
    tool, spec = TOOLS[name]
    allowed = set(spec["inputSchema"]["properties"])
    missing = [k for k in spec["inputSchema"].get("required", []) if k not in args]
    if missing or set(args) - allowed:
        raise ValueError(f"arguments: missing {missing}, unknown {sorted(set(args) - allowed)}")
    try:
        data = tool(request, **args)
    except HTTPException as e:                                  # a tool's own failure: the model sees it and can try again
        return {"content": [{"type": "text", "text": str(e.detail)}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, default=str)}], "structuredContent": data}


def answer(request: Request, message: Any) -> dict | None:
    """One JSON-RPC message's answer; None for a notification."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        return _error(message.get("id") if isinstance(message, dict) else None, -32600, "invalid request")
    method, params, id_ = message["method"], message.get("params") or {}, message.get("id")
    if "id" not in message:
        return None
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"jsonrpc": "2.0", "id": id_, "result": {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "mathly-progress", "version": "1.0"}, "instructions": INSTRUCTIONS}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": id_, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": id_, "result": {"tools": [{"name": n, **spec} for n, (_, spec) in TOOLS.items()]}}
    if method == "tools/call":
        try:
            return {"jsonrpc": "2.0", "id": id_, "result": _call(request, params)}
        except (ValueError, TypeError) as e:
            return _error(id_, -32602, str(e))
    return _error(id_, -32601, f"unknown method: {method}")


@router.post("/mcp")
async def mcp(request: Request) -> Response:
    _allowed(request)
    try:
        message = json.loads(await request.body())
    except ValueError:
        return JSONResponse(_error(None, -32700, "parse error"), status_code=400)
    from starlette.concurrency import run_in_threadpool        # the tools read the database without async
    reply = await run_in_threadpool(answer, request, message)
    return Response(status_code=202) if reply is None else JSONResponse(reply)


@router.get("/mcp")
def mcp_stream(request: Request) -> Response:
    """No server-to-client stream: the spec's answer for a server without one."""
    _allowed(request)
    return Response(status_code=405, headers={"Allow": "POST"})
