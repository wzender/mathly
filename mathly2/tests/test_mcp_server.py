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
    assert names == {"list_classes", "get_class_progress", "get_class_activity", "get_student_progress"}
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
    no_token, _, _ = world(token="")
    assert rpc(no_token, "ping", headers={"Authorization": "Bearer "}).status_code == 401
