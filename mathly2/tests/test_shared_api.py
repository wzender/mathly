"""What the teacher sent in WhatsApp, shared to Mathly (shared.py): read by the AI into a draft, saved as homework (its exercises solved on the
board as photographed questions) or as a personal test with its material."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from mathly2 import clock, shared
from mathly2.ai import FakeAI
from mathly2.main import create_app
from mathly2.store import InMemoryStore
from mathly2.tests.test_boardwork_api import png
from mathly2.tests.test_photoq_api import FakeAI as FakeReviewer
from mathly2.tests.test_realtests_api import KID, KID2, MON, TEACHER, auth, bank  # noqa: F401  (bank: the module's fixture)


def make(bank, monkeypatch, reviewer=None):
    from collections import Counter
    shared._reads.clear()
    sizes = Counter(s["unit"] for s in bank.skills if bank.question_keys(s["id"]))
    lessons = [l for l, c in sizes.items() if c == 4][:3]
    store = InMemoryStore()
    klass = store.create_class("setup", "A", lessons=lessons, teacher_email=TEACHER)
    for email in (KID, KID2):
        store.add_member(klass["id"], email)
    ai = FakeAI()
    app = create_app(bank=bank, store=store, ai_client=ai, reviewer=reviewer)
    app.state.run_photoq = lambda target, app_, *args: target(app_, *args)
    client = TestClient(app)
    monkeypatch.setattr(clock, "now", lambda: MON)
    client.ai, client.reviewer, client.store, client.lessons, client.class_id = ai, reviewer, store, lessons, klass["id"]
    client.names = {l["id"]: l["name"] for l in bank.lessons}
    return client


@pytest.fixture
def world(bank, monkeypatch):
    """Without Gemini: the Anthropic notice reader (a test's day and lessons, no exercises)."""
    return make(bank, monkeypatch)


@pytest.fixture
def gemini(bank, monkeypatch):
    return make(bank, monkeypatch, FakeReviewer())


def day(n):
    return (clock.school_day() + timedelta(days=n)).isoformat()


def upload(client, data=None, kind="image/png"):
    got = client.post("/api/shared/files", content=data or png(), headers={**auth(KID), "Content-Type": kind})
    assert got.status_code == 201, got.text
    return got.json()["pictures"]


# --- reading ---

def test_a_message_announcing_a_test_is_read_with_its_day_and_lessons(world):
    first = world.lessons[0]
    text = f"שלום! ב־{day(9)} יהיה מבחן על {world.names[first]}. להביא מחשבון."
    got = world.post("/api/shared/read", json={"text": text}, headers=auth(KID))
    assert got.status_code == 200
    body = got.json()
    assert body["read"] and body["kind"] == "test" and body["date"] == day(9) and body["exercises"] == []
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
    assert body["read"] is False and body["reason"] and len(body["choices"]) == 3 and body["id"]


def test_an_empty_share_is_refused(world):
    assert world.post("/api/shared/read", json={"text": "  "}, headers=auth(KID)).status_code == 422


def test_a_worksheet_is_read_into_exercises_without_their_answers(gemini):
    pages = upload(gemini)
    body = gemini.post("/api/shared/read", json={"text": "שיעורי בית ליום חמישי", "pictures": pages}, headers=auth(KID)).json()
    assert body["read"] and body["kind"] == "homework" and body["title"] == "דף עבודה"
    assert [x["n"] for x in body["exercises"]] == [1, 2] and body["exercises"][0]["page"] == 1
    assert "answer" not in str(body["exercises"]) and "x = 4" not in str(body)         # answers stay on the server
    call = gemini.reviewer.read[-1]
    assert call["images"] == 1 and call["today"] == clock.school_day().isoformat() and set(call["lessons"]) == set(gemini.lessons)


def test_a_pdf_becomes_pages(gemini):
    import io

    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for _ in range(2):
        doc.new_page(200, 300)
    out = io.BytesIO()
    doc.save(out)
    assert len(upload(gemini, out.getvalue(), "application/pdf")) == 2
    assert gemini.post("/api/shared/files", content=b"hello", headers={**auth(KID), "Content-Type": "text/plain"}).status_code == 415


def test_someone_elses_pages_are_refused(gemini):
    pages = upload(gemini)
    assert gemini.post("/api/shared/read", json={"pictures": pages}, headers=auth(KID2)).status_code == 404


# --- homework ---

def test_homework_is_saved_and_its_exercises_are_solved_on_the_board(gemini):
    pages = upload(gemini)
    draft = gemini.post("/api/shared/read", json={"text": "שיעורי בית", "pictures": pages}, headers=auth(KID)).json()
    saved = gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "homework", "title": "דף 3", "date": day(2)}, headers=auth(KID))
    assert saved.status_code == 200 and saved.json()["kind"] == "homework"
    listed = gemini.get("/api/shared", headers=auth(KID)).json()
    assert [(r["title"], r["days_left"], r["exercises"], r["done"]) for r in listed] == [("דף 3", 2, 2, 0)]
    one = gemini.get(f"/api/shared/{draft['id']}", headers=auth(KID)).json()
    first = one["items"][0]
    assert first["state"] == "ready" and first["page"] == pages[0] and one["pictures"] == pages
    q = gemini.get(f"/api/photo-questions/{first['id']}", headers=auth(KID)).json()
    assert q["picture_id"] == pages[0] and q["shared"] == draft["id"] and "answer" not in q          # its page above it, no answer yet
    # it does not use the day's photographed questions, and does not go to the teacher's bank
    assert gemini.get("/api/photo-questions", headers=auth(KID)).json()["left_today"] == 5
    assert gemini.store.photo_questions_of_classes([gemini.class_id], "pending") == []
    assert gemini.get("/api/shared", headers=auth(KID2)).json() == []
    assert gemini.get(f"/api/shared/{draft['id']}", headers=auth(KID2)).status_code == 404


def test_a_solved_exercise_counts_in_the_homework(gemini):
    draft = gemini.post("/api/shared/read", json={"pictures": upload(gemini)}, headers=auth(KID)).json()
    gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "homework"}, headers=auth(KID))
    qid = gemini.get(f"/api/shared/{draft['id']}", headers=auth(KID)).json()["items"][0]["id"]
    gemini.store.save_photo_question(qid, state="checked", grade=90)
    row = gemini.get("/api/shared", headers=auth(KID)).json()[0]
    assert row["done"] == 1 and row["average"] == 90 and row["title"] == "שיעורי בית" and row["due_date"] is None


def test_a_saved_share_is_not_saved_twice_and_can_be_removed(gemini):
    draft = gemini.post("/api/shared/read", json={"text": "דף"}, headers=auth(KID)).json()
    assert gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "homework"}, headers=auth(KID)).status_code == 200
    assert gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "homework"}, headers=auth(KID)).status_code == 409
    assert gemini.delete(f"/api/shared/{draft['id']}", headers=auth(KID)).status_code == 204
    assert gemini.get("/api/shared", headers=auth(KID)).json() == []


# --- a test and its material ---

def test_material_becomes_a_personal_test_with_its_pages_and_sample_exercises(gemini):
    gemini.reviewer.shared = {"kind": "material", "title": "חומר למבחן", "date": day(8), "lessons": [gemini.lessons[0]], "note": "",
                              "exercises": [{"question": "שאלה לדוגמה: $x + 1 = 2$", "answer": "$x = 1$", "steps": ["$x = 1$"], "skill": "", "page": 1}]}
    pages = upload(gemini)
    draft = gemini.post("/api/shared/read", json={"pictures": pages}, headers=auth(KID)).json()
    assert draft["kind"] == "material" and draft["date"] == day(8)
    saved = gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "material", "date": draft["date"], "lessons": [gemini.lessons[0]]},
                        headers=auth(KID)).json()
    card = gemini.get(f"/api/tests/{saved['test_id']}", headers=auth(KID)).json()
    assert card["personal"] and card["days_left"] == 8
    assert [(m["pages"], m["exercises"]) for m in card["material"]] == [(1, 1)]
    assert gemini.get("/api/shared", headers=auth(KID)).json() == []                       # material is on the test's card, not on הגשות
    # removing the test removes its material
    assert gemini.delete(f"/api/my-tests/{saved['test_id']}", headers=auth(KID)).status_code == 204
    assert gemini.get(f"/api/shared/{draft['id']}", headers=auth(KID)).status_code == 404


def test_a_test_needs_a_coming_day_and_the_class_lessons(gemini):
    draft = gemini.post("/api/shared/read", json={"text": "מבחן"}, headers=auth(KID)).json()
    url = f"/api/shared/{draft['id']}/save"
    assert gemini.post(url, json={"kind": "test", "date": day(-1), "lessons": gemini.lessons[:1]}, headers=auth(KID)).status_code == 422
    assert gemini.post(url, json={"kind": "test", "date": day(3), "lessons": ["nope"]}, headers=auth(KID)).status_code == 422
    assert gemini.post(url, json={"kind": "test", "date": day(3), "lessons": gemini.lessons[:1]}, headers=auth(KID)).status_code == 200


# --- personal tests ---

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
    assert world.post(f"/api/tests/{test_id}/practice/start", json={"mode": "balanced"}, headers=auth(KID)).status_code in (200, 201)


def test_only_its_owner_removes_a_personal_test(world):
    test_id = world.post("/api/my-tests", json={"date": day(5), "lessons": world.lessons[:1]}, headers=auth(KID)).json()["id"]
    assert world.delete(f"/api/my-tests/{test_id}", headers=auth(KID2)).status_code == 404
    assert world.delete(f"/api/my-tests/{test_id}", headers=auth(KID)).status_code == 204
    assert world.get("/api/home", headers=auth(KID)).json()["tests"] == []


def test_a_class_test_cannot_be_removed_as_personal(world):
    test = world.store.create_test(world.class_id, clock.school_day() + timedelta(days=4), world.lessons[:1], TEACHER)
    assert world.delete(f"/api/my-tests/{test['id']}", headers=auth(KID)).status_code == 404


def test_a_shared_page_is_kept_by_the_cleanup(gemini):
    from mathly2 import cleanup
    pages = upload(gemini)
    draft = gemini.post("/api/shared/read", json={"pictures": pages}, headers=auth(KID)).json()
    gemini.post(f"/api/shared/{draft['id']}/save", json={"kind": "homework"}, headers=auth(KID))
    later = MON + timedelta(days=3)
    assert cleanup.run(gemini.store, gemini.app.state.pictures, later)["orphans"] == 0


def test_the_manifest_takes_photos_and_pdfs_and_a_share_without_the_worker_opens_the_page(world):
    target = world.get("/static/manifest.webmanifest").json()["share_target"]
    assert target["action"] == "/share" and target["method"] == "POST"
    assert set(target["params"]["files"][0]["accept"]) >= {"image/*", "application/pdf"}
    got = world.post("/share", data={"text": "מבחן"}, follow_redirects=False)
    assert got.status_code == 303 and got.headers["location"] == "/#/share"
