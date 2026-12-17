"""The daily proof (realtests.py): one proof a day of the test's plan, beside the round, taken from the worksheets of the test's lessons and
checked by the AI as a claim/reason table (photoq.py)."""
from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from mathly2 import clock
from mathly2.bank import load_bank
from mathly2.config import Settings
from mathly2.main import create_app
from mathly2.store import InMemoryStore
from mathly2.tests.test_photoq_api import FakeAI
from mathly2.tests.test_realtests_api import auth, uid

KID, TEACHER = "kid@school.test", "t@school.test"


def test_each_day_of_the_plan_gets_its_own_proof_from_the_worksheet_checked_by_the_ai(monkeypatch):
    bank, store = load_bank(), InMemoryStore()
    klass = store.create_class("setup", "A", lessons=["g", "z2"], teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    app = create_app(Settings(), bank=bank, store=store, reviewer=FakeAI())
    app.state.run_photoq = lambda target, app_, *args: target(app_, *args)
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc))
    client = TestClient(app)
    client.get("/api/me", headers=auth(KID))
    test = store.create_test(klass["id"], date(2026, 12, 28), ["g", "z2"], TEACHER)
    card = client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()
    sheet = next(u for u in bank.data["units"] if u["id"] == "g")["quiz"]["questions"]
    assert card["proofs"] == {"pool": len(sheet), "from": "2026-12-16", "days": {}}

    ask = lambda day: client.post(f"/api/tests/{test['id']}/daily-proof", headers=auth(KID), json={"day": day})
    first = ask("2026-12-18").json()
    assert first["made"] and ask("2026-12-18").json() == {"id": first["id"], "made": False}         # the same day: the same proof
    second = ask("2026-12-17").json()                                                                # a missed day is made up with the next one
    assert second["made"] and second["id"] != first["id"]
    assert ask("2026-12-28").status_code == 422                                                      # not on the test's day

    row = store.get_photo_question(first["id"])
    assert row["question"] == sheet[0]["question"] and row["answer"] == sheet[0]["answer"] and row["picture_id"] is None
    assert row["review"]["daily"]["key"] == "g:1" and store.get_photo_question(second["id"])["review"]["daily"]["key"] == "g:2"
    q = client.get(f"/api/photo-questions/{first['id']}", headers=auth(KID)).json()
    assert q["layout"] == "proof" and q["daily"]["day"] == "2026-12-18" and q["daily"]["book"] and "answer" not in q

    rows = [{"part": "", "claim": "AB = CD", "reason": "צלעות נגדיות במקבילית שוות"}]
    done = client.post(f"/api/photo-questions/{first['id']}/submit", headers=auth(KID), json={"proof": rows}).json()
    assert done["state"] == "checked" and done["grade"] == 80
    days = client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()["proofs"]["days"]
    assert days["2026-12-18"] == {"id": first["id"], "state": "checked", "grade": 80} and days["2026-12-17"]["state"] == "ready"

    app.state.reviewer = None
    assert ask("2026-12-19").status_code == 503


def test_a_test_without_a_worksheet_has_no_daily_proofs(monkeypatch):
    bank, store = load_bank(), InMemoryStore()
    klass = store.create_class("setup", "A", lessons=["z2"], teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    client = TestClient(create_app(Settings(), bank=bank, store=store, reviewer=FakeAI()))
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc))
    client.get("/api/me", headers=auth(KID))
    test = store.create_test(klass["id"], date(2026, 12, 28), ["z2"], TEACHER)
    assert client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()["proofs"] is None
    assert client.post(f"/api/tests/{test['id']}/daily-proof", headers=auth(KID), json={"day": "2026-12-18"}).status_code == 404


def test_the_lessons_worksheets_take_turns_and_an_algebra_exercise_is_solved_on_the_board_with_its_final_answer(monkeypatch):
    bank, store = load_bank(), InMemoryStore()
    klass = store.create_class("setup", "A", lessons=["t", "g", "r"], teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    app = create_app(Settings(), bank=bank, store=store, reviewer=FakeAI())
    monkeypatch.setattr(clock, "now", lambda: datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc))
    client = TestClient(app)
    client.get("/api/me", headers=auth(KID))
    test = store.create_test(klass["id"], date(2026, 12, 28), ["t", "g", "r"], TEACHER)
    from mathly2 import realtests
    pool = realtests.proof_pool(bank, test)
    units = {u["id"]: u for u in bank.data["units"]}
    assert len(pool) == len(units["t"]["sheet"]["questions"]) + len(units["g"]["quiz"]["questions"]) + len(units["r"]["sheet"]["questions"])
    assert [k for k, _, _ in pool[:4]] == ["t:1", "g:1", "r:1", "t:2"] and [p for _, _, p in pool[:3]] == [False, True, False]
    ids = [client.post(f"/api/tests/{test['id']}/daily-proof", headers=auth(KID), json={"day": d}).json()["id"] for d in ("2026-12-18", "2026-12-19")]
    first = client.get(f"/api/photo-questions/{ids[0]}", headers=auth(KID)).json()
    assert first["layout"] == "board" and first["daily"]["key"] == "t:1"                                       # an exercise: on the board
    from mathly2 import photoq
    assert photoq.finals(pool[3][1]["answer"]) == [{"part": "", "label": "x =", "unit": ""}]                    # t:2, "$x = −13$": a final box
    assert client.get(f"/api/photo-questions/{ids[1]}", headers=auth(KID)).json()["layout"] == "proof"        # the parallelogram's proof: the table


def test_every_worksheet_question_has_its_reference_answer_steps_and_skills_of_its_lesson():
    bank = load_bank()
    lesson_of = {s["id"]: s["unit"] for s in bank.skills}
    for unit in bank.data["units"]:
        for q in (unit.get("sheet") or {}).get("questions", []):
            assert q["question"] and q["answer"] and q["steps"] and q["skills"]
            assert {lesson_of[s] for s in q["skills"]} == {unit["id"]}, (unit["id"], q["question"])
