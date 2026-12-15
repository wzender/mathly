"""The progress MCP server (mcp_server.py): JSON-RPC over POST /api/dev/mcp, read by the developer or with MCP_TOKEN."""
from datetime import timedelta

from fastapi.testclient import TestClient

from mathly2 import clock
from mathly2.config import Settings
from mathly2.main import create_app
from mathly2.store import InMemoryStore
from mathly2.tests.test_boardwork_api import auth, uid

KID, KID2, TEACHER, DEV = "kid@school.test", "kid2@school.test", "t@school.test", "dev@school.test"
TOKEN = "a-long-random-mcp-token"
KEY = {"Authorization": f"Bearer {TOKEN}"}


def world(token=TOKEN):
    store = InMemoryStore()
    klass = store.create_class("setup", "ט מצוינות", lessons=["t"], teacher_email=TEACHER)
    for who in (KID, KID2):
        store.add_member(klass["id"], who)
    client = TestClient(create_app(Settings(teachers=frozenset({TEACHER}), developers=frozenset({DEV}), mcp_token=token), store=store))
    for who in (KID, KID2):
        client.get("/api/me", headers=auth(who))
    return client, store, klass


def rpc(client, method, params=None, headers=KEY, id_=1):
    return client.post("/api/dev/mcp", headers=headers, json={"jsonrpc": "2.0", "id": id_, "method": method, "params": params or {}})


def tool(client, name, **args):
    got = rpc(client, "tools/call", {"name": name, "arguments": args}).json()["result"]
    return got


def test_the_handshake_and_the_tools():
    client, _, _ = world()
    init = rpc(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}).json()
    assert init["result"]["protocolVersion"] == "2025-06-18" and "tools" in init["result"]["capabilities"]
    assert rpc(client, "initialize", {"protocolVersion": "1999-01-01"}).json()["result"]["protocolVersion"] == "2025-06-18"
    note = client.post("/api/dev/mcp", headers=KEY, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert note.status_code == 202 and note.content == b""
    names = {t["name"] for t in rpc(client, "tools/list").json()["result"]["tools"]}
    assert names == {"list_classes", "get_class_progress", "get_class_activity", "get_class_students", "get_class_tests", "get_student_progress"}
    assert rpc(client, "ping").json()["result"] == {}
    assert rpc(client, "nope").json()["error"]["code"] == -32601
    assert client.get("/api/dev/mcp", headers=KEY).status_code == 405


def test_progress_of_a_class_and_of_a_student():
    client, store, klass = world()
    yesterday = clock.school_day() - timedelta(days=1)
    for i in range(4):
        store.add_answer(uid(KID), "t_ext", f"t_ext:{i}", i != 3, True, None, yesterday)
    classes = tool(client, "list_classes")["structuredContent"]["classes"]
    assert classes == [{"id": klass["id"], "name": "ט מצוינות", "teacher": TEACHER, "students": 2}]
    board = tool(client, "get_class_progress", class_id=klass["id"])["structuredContent"]
    assert {s["email"] for s in board["students"]} == {KID, KID2}
    activity = tool(client, "get_class_activity", class_id=klass["id"], days=7)["structuredContent"]
    mine = next(s for s in activity["students"] if s["email"] == KID)
    assert mine["recent"]["answers"] == 4 and mine["recent"]["correct"] == 3
    me = tool(client, "get_student_progress", email=" KID@school.test ")
    assert me["structuredContent"]["email"] == KID and me["content"][0]["type"] == "text"
    [row] = me["structuredContent"]["classes"]
    assert row["class"]["name"] == "ט מצוינות" and row["signed_in"] and row["activity"]["recent"]["answers"] == 4


def test_a_tools_failure_and_bad_arguments():
    client, _, _ = world()
    assert tool(client, "get_class_progress", class_id=999)["isError"] is True
    assert tool(client, "get_student_progress", email="nobody@school.test")["isError"] is True
    assert tool(client, "get_class_activity", class_id=1, days=5)["isError"] is True
    assert rpc(client, "tools/call", {"name": "get_class_progress", "arguments": {}}).json()["error"]["code"] == -32602
    assert rpc(client, "tools/call", {"name": "drop_tables"}).json()["error"]["code"] == -32602
    bad = client.post("/api/dev/mcp", headers={**KEY, "Content-Type": "application/json"}, content=b"{not json")
    assert bad.status_code == 400 and bad.json()["error"]["code"] == -32700


def test_the_token_or_the_developer_and_nobody_else():
    client, _, _ = world()
    assert rpc(client, "ping", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert rpc(client, "ping", headers={}).status_code == 401
    assert rpc(client, "ping", headers=auth(TEACHER)).status_code == 403
    assert rpc(client, "ping", headers=auth(DEV)).status_code == 200
    assert rpc(client, "ping", headers={"X-MCP-Token": TOKEN}).status_code == 200                # its own header, beside another key
    assert rpc(client, "ping", headers={"X-MCP-Token": "wrong"}).status_code == 401
    no_token, _, _ = world(token="")
    assert rpc(no_token, "ping", headers={"Authorization": "Bearer "}).status_code == 401


# ---- /mcp: OAuth 2.1 through Supabase, as the teacher ----

OTHER = "t2@school.test"


def teacher_rpc(client, method, params=None, who=TEACHER, path="/mcp"):
    headers = auth(who) if who else {}
    return client.post(path, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def teacher_tool(client, name, who=TEACHER, **args):
    return teacher_rpc(client, "tools/call", {"name": name, "arguments": args}, who).json()["result"]


def test_without_a_token_the_client_is_told_where_to_sign_in(monkeypatch):
    monkeypatch.setenv("SPACE_HOST", "wzender-mathly.hf.space")
    client, _, _ = world()
    refused = teacher_rpc(client, "ping", who=None)
    assert refused.status_code == 401
    assert refused.headers["www-authenticate"] == 'Bearer resource_metadata="https://wzender-mathly.hf.space/.well-known/oauth-protected-resource/mcp"'
    assert teacher_rpc(client, "ping", who=None, path="/mcp/").status_code == 401                     # with or without the slash
    bad = client.post("/mcp", headers={"Authorization": "Bearer not-a-token"}, json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert bad.status_code == 401 and 'error="invalid_token"' in bad.headers["www-authenticate"]
    meta = client.get("/.well-known/oauth-protected-resource/mcp").json()
    assert meta["resource"] == "https://wzender-mathly.hf.space/mcp" and meta["bearer_methods_supported"] == ["header"]
    assert client.get("/.well-known/oauth-protected-resource").json() == meta


def test_the_metadata_names_supabases_oauth_server():
    import dataclasses
    client, _, _ = world()
    client.app.state.settings = dataclasses.replace(client.app.state.settings, supabase_url="https://abc.supabase.co")
    assert client.get("/.well-known/oauth-protected-resource/mcp").json()["authorization_servers"] == ["https://abc.supabase.co/auth/v1"]


def test_a_teacher_reads_only_their_classes_and_a_student_or_parent_cannot_connect():
    client, store, klass = world()
    other = store.create_class("setup", "ח", lessons=["t"], teacher_email=OTHER)
    store.add_member(other["id"], "else@school.test")
    assert teacher_rpc(client, "ping").status_code == 200
    assert [c["name"] for c in teacher_tool(client, "list_classes")["structuredContent"]["classes"]] == ["ט מצוינות"]
    assert teacher_tool(client, "get_class_progress", class_id=other["id"])["isError"] is True
    assert teacher_tool(client, "get_student_progress", email="else@school.test")["isError"] is True
    cards = teacher_tool(client, "get_class_students", class_id=klass["id"])["structuredContent"]["students"]
    assert {c["email"] for c in cards} == {KID, KID2} and all("investment" in c for c in cards)
    assert teacher_rpc(client, "ping", who=KID).status_code == 403
    store.add_parent(KID, "mom@family.test", TEACHER)
    assert teacher_rpc(client, "ping", who="mom@family.test").status_code == 403
    assert teacher_rpc(client, "ping", who=DEV).status_code == 200
    assert len(teacher_tool(client, "list_classes", who=DEV)["structuredContent"]["classes"]) == 2


def test_a_students_progress_has_the_stars_investment_and_parents():
    client, store, klass = world()
    store.add_parent(KID, "mom@family.test", TEACHER)
    store.create_test(klass["id"], clock.school_day() + timedelta(days=10), ["t"], TEACHER, created_at=clock.now() - timedelta(days=3))
    me = teacher_tool(client, "get_student_progress", email=KID)["structuredContent"]
    assert me["parents"] == ["mom@family.test"]
    [row] = me["classes"]
    assert row["investment"]["score"] == 0 and row["stars"]["days_left"] == 10 and row["catch_up"] is None
    assert row["stars"]["stars"] is None or 0 <= row["stars"]["stars"]["stars"] <= 5


def test_the_consent_page_carries_the_public_sign_in_settings_and_eligibility_is_for_teachers():
    store = InMemoryStore()
    store.create_class("setup", "A", lessons=["t"], teacher_email=TEACHER)
    client = TestClient(create_app(Settings(teachers=frozenset({TEACHER})), store=store))
    page = client.get("/oauth/consent")
    assert page.status_code == 200 and "אישור חיבור ל־Mathly" in page.text and "__SUPABASE" not in page.text
    assert page.headers["cache-control"] == "no-store"
    assert client.get("/api/oauth/eligibility", headers=auth(TEACHER)).json() == {"eligible": True}
    assert client.get("/api/oauth/eligibility", headers=auth(KID)).json() == {"eligible": False}
    assert client.get("/api/oauth/eligibility").status_code == 401


def test_a_classes_tests_with_their_plan():
    client, store, klass = world()
    today = clock.school_day()
    plan = [{"day": (today + timedelta(days=2)).isoformat(), "kind": "practice"}, {"day": (today + timedelta(days=5)).isoformat(), "kind": "simulation"}]
    coming = store.create_test(klass["id"], today + timedelta(days=10), ["t"], TEACHER, plan=plan)
    store.create_test(klass["id"], today - timedelta(days=3), ["t"], TEACHER)
    got = tool(client, "get_class_tests", class_id=klass["id"])["structuredContent"]
    [test] = got["tests"]
    assert test["id"] == coming["id"] and test["days_left"] == 10 and [(i["kind"], i["done"]) for i in test["plan"]] == [("practice", 0), ("simulation", 0)]
    assert len(test["students"]) == 2 and test["lessons"][0]["id"] == "t"
    assert len(tool(client, "get_class_tests", class_id=klass["id"], past=True)["structuredContent"]["tests"]) == 2
    assert tool(client, "get_class_tests", class_id=999)["isError"]
