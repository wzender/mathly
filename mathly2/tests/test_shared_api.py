"""A message shared from WhatsApp (shared.py): the AI reads its test, the student adds it as a personal test only they see."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from mathly2 import clock
from mathly2.ai import FakeAI
from mathly2.main import create_app
from mathly2.store import InMemoryStore
from mathly2.tests.test_realtests_api import KID, KID2, MON, TEACHER, auth, bank  # noqa: F401  (bank: the module's fixture)


@pytest.fixture
def world(bank, monkeypatch):
    from collections import Counter
    sizes = Counter(s["unit"] for s in bank.skills if bank.question_keys(s["id"]))
    lessons = [l for l, c in sizes.items() if c == 4][:3]
    store = InMemoryStore()
    klass = store.create_class("setup", "A", lessons=lessons, teacher_email=TEACHER)
    for email in (KID, KID2):
        store.add_member(klass["id"], email)
    ai = FakeAI()
    client = TestClient(create_app(bank=bank, store=store, ai_client=ai))
    monkeypatch.setattr(clock, "now", lambda: MON)
    client.ai, client.store, client.lessons, client.class_id = ai, store, lessons, klass["id"]
    client.names = {l["id"]: l["name"] for l in bank.lessons}
    return client


def day(n):
    return (clock.school_day() + timedelta(days=n)).isoformat()


def test_a_message_announcing_a_test_is_read_with_its_day_and_lessons(world):
    first = world.lessons[0]
    text = f"שלום! ב־{day(9)} יהיה מבחן על {world.names[first]}. להביא מחשבון."
    got = world.post("/api/shared/read", json={"text": text}, headers=auth(KID))
    assert got.status_code == 200
    body = got.json()
    assert body["read"] and body["is_test"] and body["date"] == day(9)
    assert [l["id"] for l in body["lessons"]] == [first]
    assert {c["id"] for c in body["choices"]} == set(world.lessons)
    call = world.ai.calls[-1]
    assert call[0] == "read_notice" and call[1] == text and call[3] == clock.school_day().isoformat()
    assert not any("@" in str(part) for part in call)                     # no email goes to the AI
    assert [r["feature"] for r in world.store.ai_usage_rows()] == ["notice"]


def test_a_day_in_the_past_or_lessons_not_of_the_class_are_dropped(world):
    world.ai.read_notice = lambda *a, **k: {"is_test": True, "date": day(-3), "lessons": ["nope", world.lessons[1]], "note": "x"}
    body = world.post("/api/shared/read", json={"text": "מבחן"}, headers=auth(KID)).json()
    assert body["date"] is None and [l["id"] for l in body["lessons"]] == [world.lessons[1]]


def test_without_the_ai_the_student_fills_the_form_by_hand(world):
    world.ai.fail = "api_key_missing"
    body = world.post("/api/shared/read", json={"text": "מבחן ביום שלישי"}, headers=auth(KID)).json()
    assert body["read"] is False and body["reason"] and len(body["choices"]) == 3


def test_an_empty_share_is_refused(world):
    assert world.post("/api/shared/read", json={"text": "  "}, headers=auth(KID)).status_code == 422


def test_a_personal_test_is_on_its_owners_home_only(world):
    made = world.post("/api/my-tests", json={"date": day(10), "lessons": world.lessons[:2], "note": "עמ' 40"}, headers=auth(KID))
    assert made.status_code == 201
    test_id = made.json()["id"]
    mine = world.get("/api/home", headers=auth(KID)).json()["tests"]
    assert [t["id"] for t in mine] == [test_id] and mine[0]["personal"] and mine[0]["days_left"] == 10
    assert world.get("/api/home", headers=auth(KID2)).json()["tests"] == []
    assert world.get(f"/api/tests/{test_id}", headers=auth(KID2)).status_code == 404
    assert world.get(f"/api/tests/{test_id}", headers=auth(KID)).json()["personal"] is True
    teacher = world.get("/api/teaching/tests", headers=auth(TEACHER)).json()
    assert all(t["id"] != test_id for c in teacher for t in c["tests"])
    # its practice tests work as a class test's do
    assert world.post(f"/api/tests/{test_id}/practice/start", json={"mode": "balanced"}, headers=auth(KID)).status_code in (200, 201)


def test_a_personal_test_needs_a_coming_day_and_the_class_lessons(world):
    assert world.post("/api/my-tests", json={"date": day(-1), "lessons": world.lessons[:1]}, headers=auth(KID)).status_code == 422
    assert world.post("/api/my-tests", json={"date": day(3), "lessons": ["nope"]}, headers=auth(KID)).status_code == 422


def test_only_its_owner_removes_a_personal_test(world):
    test_id = world.post("/api/my-tests", json={"date": day(5), "lessons": world.lessons[:1]}, headers=auth(KID)).json()["id"]
    assert world.delete(f"/api/my-tests/{test_id}", headers=auth(KID2)).status_code == 404
    assert world.delete(f"/api/my-tests/{test_id}", headers=auth(KID)).status_code == 204
    assert world.get("/api/home", headers=auth(KID)).json()["tests"] == []


def test_a_class_test_cannot_be_removed_as_personal(world):
    test = world.store.create_test(world.class_id, clock.school_day() + timedelta(days=4), world.lessons[:1], TEACHER)
    assert world.delete(f"/api/my-tests/{test['id']}", headers=auth(KID)).status_code == 404


def test_the_manifest_offers_mathly_in_the_share_sheet_and_a_share_without_the_worker_opens_the_page(world):
    manifest = world.get("/static/manifest.webmanifest").json()
    assert manifest["share_target"]["action"] == "/share" and manifest["share_target"]["method"] == "POST"
    got = world.post("/share", data={"text": "מבחן"}, follow_redirects=False)
    assert got.status_code == 303 and got.headers["location"] == "/#/share"
