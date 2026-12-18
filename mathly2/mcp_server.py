"""An MCP server (Model Context Protocol) for reading students' progress from Claude or another MCP client.

    POST /mcp                JSON-RPC 2.0, the "streamable HTTP" transport without sessions or streams (each call is one answer),
                             signed in with OAuth 2.1: a client given only this address finds Supabase's OAuth server through
                             /.well-known/oauth-protected-resource/mcp, registers itself, and the teacher signs in with Google and
                             approves on /oauth/consent. A teacher reads the classes they teach; a developer every class.
    POST /api/dev/mcp        the same, with `Authorization: Bearer <MCP_TOKEN>` or `X-MCP-Token: <MCP_TOKEN>` (a header of its own, so
                             a client that already sends another key to the app can send this one too), or a signed-in developer: every class.

It only reads: every tool gives what the teacher's screens give (progress.py), so a student is named by email, as there.
Supabase's side (Authentication): the OAuth server on with dynamic client registration and the authorization path /oauth/consent,
the Site URL the app's address, and an asymmetric signing key."""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from . import progress
from .access import allowed

router = APIRouter(prefix="/api/dev")

PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")    # newest first; the client's is used if we know it
READER = {"email": "mcp", "roles": ["developer"]}         # who the tools read as: every class, nothing written

INSTRUCTIONS = ("Mathly: students' progress in mathematics, read only. Start with list_classes; then get_class_students (a card per "
                "student: investment, readiness, lateness, catch-ups, tests handed in), get_class_progress (lessons per period and "
                "readiness for the next test), get_class_activity (practice and time per student, day by day), get_class_tests (the tests, their plan of practice tests and simulations, and each student's readiness) or get_student_progress "
                "(one student by email: also the five stars they see for their next test, and their parents). A student who joined "
                "mid-year has catch-ups, which are not lateness. Students are named by email; do not repeat emails beyond the person asking.")


def _allowed(request: Request) -> None:
    """The MCP key, else a signed-in developer (as report.py)."""
    token = request.app.state.settings.mcp_token
    header = request.headers.get("authorization", "")
    given = header[7:].strip() if header.lower().startswith("bearer ") else ""
    own = request.headers.get("x-mcp-token", "").strip()
    if token and any(g and secrets.compare_digest(g, token) for g in (given, own)):
        return
    from .auth import signed_in
    from .status import developer
    developer(request, signed_in(request))


# ---- the tools: each reads as `reader` (a teacher: the classes they teach; a developer, or the MCP key: every class) ----

def _classes(request: Request, reader: dict) -> list[dict]:
    store = request.app.state.store
    return store.classes() if allowed(reader["roles"], "*") else store.classes_taught(reader["email"])


def list_classes(request: Request, reader: dict) -> dict:
    store = request.app.state.store
    return {"classes": [{"id": c["id"], "name": c["name"], "teacher": c.get("teacher_email"), "students": len(store.members(c["id"]))}
                        for c in sorted(_classes(request, reader), key=lambda c: c["name"])]}


def get_class_progress(request: Request, reader: dict, class_id: int, period: int | None = None) -> dict:
    return progress.class_progress(class_id, request, period=period, user=reader)


def get_class_activity(request: Request, reader: dict, class_id: int, days: int = 14) -> dict:
    return progress.class_activity(class_id, request, days=days, user=reader)


def get_class_students(request: Request, reader: dict, class_id: int) -> dict:
    return progress.class_students(class_id, request, user=reader)


def _stars(request: Request, klass: dict, uid: str | None) -> dict | None:
    """The student's nearest test of this class as the student sees it: the days left, the five stars and the forecast grade."""
    from . import clock
    from .realtests import card
    if not uid:
        return None
    today = clock.school_day()
    nearest = next((t for t in sorted(request.app.state.store.tests_of_classes([klass["id"]]), key=lambda t: t["date"]) if t["date"] >= today), None)
    if not nearest:
        return None
    c = card(request, uid, nearest, today)
    f = c["forecast"] or {}
    return {"date": c["date"], "days_left": c["days_left"], "lessons": [l["name"] for l in c["lessons"]],
            "forecast": f.get("grade"), "stars": f.get("stars")}


def get_student_progress(request: Request, reader: dict, email: str, period: int | None = None, days: int = 14) -> dict:
    email = email.strip().lower()
    store = request.app.state.store
    mine = {c["id"] for c in _classes(request, reader)}
    classes = [c for c in store.classes_of_student(email) if c["id"] in mine]
    if not classes:
        raise HTTPException(404, "התלמיד לא נמצא באף כיתה שלך")
    found = []
    for klass in classes:
        board = progress.class_progress(klass["id"], request, period=period, user=reader)
        activity = progress.class_activity(klass["id"], request, days=days, user=reader)
        cards = progress.student_cards(request, store.get_class(klass["id"]), only=email)["students"]
        me = next((s for s in board["students"] if s["email"] == email), None)
        names = {l["id"]: l for l in board["lessons"]}
        lessons = [{"id": i, "name": names[i]["name"], "due_date": names[i]["due_date"], **row}
                   for i, row in (me["lessons"].items() if me else []) if i in names]
        test = None
        if board["test"]:
            row = next((s for s in board["test"]["students"] if s["email"] == email), None)
            test = {k: v for k, v in board["test"].items() if k != "students"} | {"me": row}
        member = next((m for m in store.members(klass["id"]) if m["email"] == email), {})
        card = cards[0] if cards else {}
        found.append({"class": board["class"], "period": board["period"], "as_of": board["as_of"],
                      "signed_in": bool(me and me["signed_in"]), "lessons": lessons, "test": test,
                      "stars": _stars(request, klass, member.get("user_id")),
                      "investment": card.get("investment"), "behind": card.get("behind"),
                      "joined_mid_year": card.get("joined"), "catch_up": card.get("catch_up"), "tests_handed_in": card.get("tests"),
                      "activity": next((s for s in activity["students"] if s["email"] == email), None)})
    parents = [r["parent_email"] for r in store.parents_of(email)] if hasattr(store, "parents_of") else []
    return {"email": email, "parents": parents, "classes": found}


def get_class_tests(request: Request, reader: dict, class_id: int, past: bool = False) -> dict:
    """A class's tests as on the teacher's tests tab (realtests.teacher_view): the date, lessons, length, the plan of practice tests and
    simulations (how many did each day) and each student's forecast and readiness; the coming ones, or every one with `past`."""
    from . import clock
    from .realtests import teacher_view
    klass = next((c for c in _classes(request, reader) if c["id"] == class_id), None)
    if klass is None:
        raise HTTPException(404, "הכיתה לא נמצאה")
    today = clock.school_day()
    tests = [t for t in request.app.state.store.tests_of_classes([class_id]) if past or t["date"] >= today]
    return {"class": {"id": klass["id"], "name": klass["name"]}, "today": today.isoformat(),
            "tests": [teacher_view(request, t, klass, today) for t in sorted(tests, key=lambda t: (t["date"], t["id"]))]}


PERIOD = {"type": "integer", "enum": [1, 2], "description": "1: September–December, 2: January–June. Default: the current one"}
DAYS = {"type": "integer", "enum": list(progress.ACTIVITY_DAYS), "description": "The recent window in days (default 14)"}
TOOLS: dict[str, tuple[Callable[..., dict], dict]] = {
    "list_classes": (list_classes, {
        "description": "The classes you may read (a teacher: the ones they teach): id, name, teacher and number of students.",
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
    "get_class_students": (get_class_students, {
        "description": "A card for each student of a class, as on the teacher's screen: the investment score (0-100) of the last 7 "
                       "days and its parts, the forecast grade and readiness for the next test, the lessons (completed, behind; a "
                       "student who joined mid-year has catch-ups, which are not lateness), the quizzes and tests handed in over the "
                       "last 30 days (closing-the-gaps tests with each lesson's score). The weakest first.",
        "inputSchema": {"type": "object", "properties": {"class_id": {"type": "integer"}}, "required": ["class_id"]}}),
    "get_class_tests": (get_class_tests, {
        "description": "A class's tests, as on the teacher's tests tab: date, days left, lessons, number of questions and minutes, the "
                       "note, the plan of practice tests and simulations (day, kind, how many students did it), who took a simulation, "
                       "and each student's forecast grade and readiness. The coming tests, or every test with past=true.",
        "inputSchema": {"type": "object", "properties": {"class_id": {"type": "integer"},
                                                         "past": {"type": "boolean", "description": "Also the tests whose date passed"}},
                        "required": ["class_id"]}}),
    "get_student_progress": (get_student_progress, {
        "description": "One student's progress by email, in each of your classes they belong to: lessons of the period, readiness "
                       "for the next test, the five stars the student sees for it (kept by doing the daily mission), the investment, "
                       "lateness and catch-ups (if they joined mid-year), the tests handed in, recent activity, and the parents "
                       "who follow them.",
        "inputSchema": {"type": "object", "properties": {"email": {"type": "string"}, "period": PERIOD, "days": DAYS},
                        "required": ["email"]}}),
}
for _, spec in TOOLS.values():
    spec["annotations"] = {"readOnlyHint": True, "openWorldHint": False}


# ---- JSON-RPC ----

def _error(id_: Any, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def _call(request: Request, params: dict, reader: dict) -> dict:
    name, args = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS or not isinstance(args, dict):
        raise ValueError(f"unknown tool: {name}")
    tool, spec = TOOLS[name]
    allowed = set(spec["inputSchema"]["properties"])
    missing = [k for k in spec["inputSchema"].get("required", []) if k not in args]
    if missing or set(args) - allowed:
        raise ValueError(f"arguments: missing {missing}, unknown {sorted(set(args) - allowed)}")
    try:
        data = tool(request, reader, **args)
    except HTTPException as e:                                  # a tool's own failure: the model sees it and can try again
        return {"content": [{"type": "text", "text": str(e.detail)}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, default=str)}], "structuredContent": data}


def answer(request: Request, message: Any, reader: dict = READER) -> dict | None:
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
            return {"jsonrpc": "2.0", "id": id_, "result": _call(request, params, reader)}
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


# ---- the address a client is given (/mcp): OAuth 2.1 through Supabase, as the teacher ----

public = APIRouter()
CONSENT = Path(__file__).with_name("oauth_consent.html")


def _base(request: Request) -> str:
    """The app's public address: MCP_PUBLIC_URL (without /mcp), else the Space's host, else the request's own."""
    explicit = os.environ.get("MCP_PUBLIC_URL", "").strip().rstrip("/")
    if explicit:
        return explicit.removesuffix("/mcp")
    host = os.environ.get("SPACE_HOST", "").strip()
    return f"https://{host}" if host else str(request.base_url).rstrip("/")


def _metadata_url(request: Request) -> str:
    return _base(request) + "/.well-known/oauth-protected-resource/mcp"


def _refused(request: Request, error: str = "") -> HTTPException:
    """401 with where to sign in (RFC 9728), so a client given only the address can start OAuth."""
    value = f'Bearer resource_metadata="{_metadata_url(request)}"' + (f', error="{error}"' if error else "")
    return HTTPException(401, "sign in required", headers={"WWW-Authenticate": value})


def _reader(request: Request) -> dict:
    """The teacher (or developer) whose OAuth token this is, with roles decided now: a removed role stops the connector at once."""
    from .auth import AUTH_DOWN, AuthUnavailable
    header = request.headers.get("authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    if not token:
        raise _refused(request)
    try:
        user = request.app.state.authenticator.user(token)
    except AuthUnavailable:
        raise HTTPException(503, AUTH_DOWN, headers={"Retry-After": "5"}) from None
    if not user:
        raise _refused(request, "invalid_token")
    request.app.state.roles.forget(user["email"])
    roles = sorted(request.app.state.roles.resolve(user["email"]))
    if not allowed(roles, "class.teach"):
        raise HTTPException(403, "only a teacher can connect", headers={"WWW-Authenticate": 'Bearer error="insufficient_scope"'})
    return {**user, "roles": roles}


async def _serve(request: Request, reader: dict) -> Response:
    try:
        message = json.loads(await request.body())
    except ValueError:
        return JSONResponse(_error(None, -32700, "parse error"), status_code=400)
    from starlette.concurrency import run_in_threadpool        # the tools read the database without async
    reply = await run_in_threadpool(answer, request, message, reader)
    return Response(status_code=202) if reply is None else JSONResponse(reply)


@public.post("/mcp")
@public.post("/mcp/")
async def teacher_mcp(request: Request) -> Response:
    from starlette.concurrency import run_in_threadpool
    reader = await run_in_threadpool(_reader, request)
    return await _serve(request, reader)


@public.get("/mcp")
@public.get("/mcp/")
def teacher_mcp_stream(request: Request) -> Response:
    _reader(request)
    return Response(status_code=405, headers={"Allow": "POST"})


@public.get("/.well-known/oauth-protected-resource")
@public.get("/.well-known/oauth-protected-resource/mcp")
@public.get("/.well-known/oauth-protected-resource/mcp/")
def resource_metadata(request: Request) -> dict:
    """RFC 9728: this resource and its authorization server (Supabase's OAuth 2.1 server)."""
    supabase = request.app.state.settings.supabase_url.rstrip("/")
    return {"resource": _base(request) + "/mcp", "authorization_servers": [supabase + "/auth/v1"] if supabase else [],
            "bearer_methods_supported": ["header"], "resource_name": "Mathly"}


@public.get("/api/oauth/eligibility")
def eligibility(request: Request) -> dict:
    """For the consent page: may this signed-in person connect (a teacher or a developer)?"""
    from .auth import current_user
    return {"eligible": allowed(current_user(request)["roles"], "class.teach")}


@public.get("/oauth/consent")
def consent(request: Request) -> Response:
    """Supabase sends the teacher here to approve a client (its authorization path); the page signs in as the app does."""
    from fastapi.responses import HTMLResponse
    settings = request.app.state.settings
    html = CONSENT.read_text(encoding="utf-8").replace("__SUPABASE_URL_JSON__", json.dumps(settings.supabase_url)) \
                                              .replace("__SUPABASE_KEY_JSON__", json.dumps(settings.supabase_key))
    return HTMLResponse(html, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
