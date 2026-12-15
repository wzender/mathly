"""The evening reminder (reminders.py): one notification at 18:00, only with a reason, never twice a day."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from mathly2 import clock, push, reminders
from mathly2.bank import load_bank
from mathly2.main import create_app
from mathly2.push import Pusher
from mathly2.store import InMemoryStore
from mathly2.tests.test_push_api import Recorder, auth, sub, uid

KID, KID2, TEACHER = "kid@school.test", "kid2@school.test", "t@school.test"
EVENING = datetime(2026, 12, 8, 16, 5, tzinfo=timezone.utc)          # 18:05 in Israel
TODAY = EVENING.date()


@pytest.fixture
def world(monkeypatch):
    from collections import Counter
    bank = load_bank()
    sizes = Counter(s["unit"] for s in bank.skills if bank.question_keys(s["id"]))
    lessons = [l for l, c in sizes.items() if c == 4][:2]
    store = InMemoryStore()
    klass = store.create_class("setup", "A", lessons=lessons, teacher_email=TEACHER)
    for email in (KID, KID2):
        store.add_member(klass["id"], email)
    recorder = Recorder()
    app = create_app(bank=bank, store=store, pusher=Pusher(store, push.new_private_key(), "mailto:dev@school.test", sender=recorder))
    client = TestClient(app)
    monkeypatch.setattr(clock, "now", lambda: EVENING)
    for email in (KID, KID2):
        client.get("/api/me", headers=auth(email))                   # signs in: the class's row learns the user id
    client.post("/api/push/subscribe", json=sub(1), headers=auth(KID))
    client.app_, client.store, client.recorder, client.lessons, client.class_id, client.bank = app, store, recorder, lessons, klass["id"], bank
    return client


def answers(world, n, day=TODAY, who=KID):
    skill = next(s["id"] for s in world.bank.skills if s["unit"] == world.lessons[0])
    for i in range(n):
        world.store.add_answer(uid(who), skill, f"{skill}:{i}", True, True, None, day)


def test_a_test_with_the_mission_left_reminds_how_many_answers_and_the_grade_at_stake(world):
    test = world.store.create_test(world.class_id, TODAY + timedelta(days=5), world.lessons, TEACHER, created_at=EVENING - timedelta(days=3))
    answers(world, 4)
    assert reminders.send_all(world.app_) == {"sent": 1, "quiet": 0, "skipped": 0, "failed": 0}
    [(endpoint, payload, ttl)] = world.recorder.sent
    assert endpoint.endswith("/1") and ttl == reminders.TTL
    assert payload["title"] == "⏳ עוד 5 ימים למבחן" and payload["body"].startswith("נשארו 16 תשובות למשימת היום.")  # 2 rounds of 10 in the last week
    assert "בלעדיהן יירדו 1 ★ (יש לך עכשיו 5 ★)." in payload["body"].replace("\u2066", "").replace("\u2069", "")   # 4 of 20 in the last week


def test_never_twice_an_evening(world):
    world.store.create_test(world.class_id, TODAY + timedelta(days=5), world.lessons, TEACHER)
    reminders.send_all(world.app_)
    assert reminders.send_all(world.app_)["skipped"] == 1 and len(world.recorder.sent) == 1


def test_the_mission_done_means_no_reminder(world):
    world.store.create_test(world.class_id, TODAY + timedelta(days=5), world.lessons, TEACHER)
    answers(world, 20)
    assert reminders.send_all(world.app_)["quiet"] == 1 and world.recorder.sent == []


def test_without_a_test_only_a_day_without_practice_reminds(world):
    assert reminders.send_all(world.app_)["sent"] == 1
    assert world.recorder.sent[0][1]["title"] == "💪 עוד לא תרגלת היום"
    world.recorder.sent.clear()
    world.store._reminders.clear()
    answers(world, 1)
    assert reminders.send_all(world.app_)["quiet"] == 1 and world.recorder.sent == []


def test_homework_due_tomorrow_reminds_with_its_page(world):
    answers(world, 3)                                                  # practised today, no test: only the homework is a reason
    row = world.store.create_shared(uid(KID), EVENING, kind="homework", state="saved", title="דף 3", due_date=TODAY + timedelta(days=1))
    q = world.store.create_photo_question(uid(KID), EVENING, state="ready", question="x")
    world.store.save_shared(row["id"], questions=[q["id"]])
    reminders.send_all(world.app_)
    payload = world.recorder.sent[0][1]
    assert payload["title"] == "📝 שיעורי בית למחר" and "דף 3" in payload["body"] and payload["url"] == f"/#/shared/{row['id']}"


def test_only_students_with_notifications_on_and_only_in_the_evening(world):
    assert reminders.send_all(world.app_)["sent"] == 1                # KID2 has no phone subscribed
    assert reminders.in_window(EVENING) and not reminders.in_window(EVENING - timedelta(hours=1))
    assert not reminders.in_window(EVENING + timedelta(hours=3))


def test_without_push_nothing_is_sent(world):
    world.app_.state.pusher.why = "no key"
    assert reminders.send_all(world.app_)["sent"] == 0 and world.recorder.sent == []


def test_on_a_planned_day_the_reminder_names_the_planned_activity_and_links_to_it(world):
    test = world.store.create_test(world.class_id, TODAY + timedelta(days=10), world.lessons, TEACHER, created_at=EVENING - timedelta(days=3),
                                   plan=[{"day": TODAY.isoformat(), "kind": "simulation"}])
    assert reminders.send_all(world.app_)["sent"] == 1
    [(_, payload, _)] = world.recorder.sent
    assert payload["body"].startswith("היום בתוכנית: מבחן סימולציה (או 10 תשובות).") and payload["url"] == f"/#/sim/{test['id']}"
