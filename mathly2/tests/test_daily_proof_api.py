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
