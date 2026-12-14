"""A student who joined a class mid-year (late-joiner): lessons dated before they joined are catch-ups, offered gently, never behind."""
from datetime import datetime, timedelta, timezone

from mathly2 import clock
from mathly2.skills import late_join
from mathly2.tests.test_assignments_api import KID, KID2, TEACHER, auth, bank, uid, world  # noqa: F401

STAMP = "2026-10-05T10:00:00+00:00"


def joined(world, email, days_ago):
    """Backdate when `email` was added to class A."""
    moment = datetime.combine(clock.school_day() - timedelta(days=days_ago), datetime.min.time(), timezone.utc) + timedelta(hours=10)
    world.store._members[(world.a["id"], email)]["added_at"] = moment.isoformat()


def lessons(world):
    return list(world.a["lessons"])


def dated(world):
    """The class's first lesson long past (before KID joined), the second past since KID joined; KID2 was there from the start."""
    today = clock.school_day()
    old, recent = lessons(world)
    world.store.set_lesson_dates({old: today - timedelta(days=40), recent: today - timedelta(days=2)})
    joined(world, KID2, 90)
    joined(world, KID, 20)
    return old, recent


def home(world, who=KID):
    return world.get("/api/home", headers=auth(who)).json()


def test_a_late_join_is_two_weeks_or_more_after_the_first_student():
    assert late_join("2026-11-01T10:00:00+00:00", "2026-09-01T08:00:00+00:00").isoformat() == "2026-11-01"
    assert late_join("2026-09-10T10:00:00+00:00", "2026-09-01T08:00:00+00:00") is None          # added in the first days: on time
    assert late_join(None, "2026-09-01T08:00:00+00:00") is None and late_join("then", "2026-09-01T08:00:00+00:00") is None


def test_lessons_before_joining_are_catch_ups_not_behind_and_the_current_ones_still_are(world):
    old, recent = dated(world)
    data = home(world)
    assert [r["id"] for r in data["behind"]] == [recent]                                         # only what was missed since joining
    rows = {l["id"]: l for l in data["map"]["lessons"]}
    assert rows[old]["catch_up"] is True and rows[old]["behind"] is False and rows[recent]["catch_up"] is False
    assert data["catch_up"] == {"done": 0, "total": 1, "joined": (clock.school_day() - timedelta(days=20)).isoformat(),
                                "next": {"id": old, "name": rows[old]["name"]}}
    assert (data["next_step"] or {}).get("lesson", {}).get("id") != old                          # the next step is never a catch-up
    path = world.get("/api/path", headers=auth(KID)).json()
    assert path["behind"] == 1


def test_a_student_there_from_the_start_has_no_catch_ups(world):
    old, recent = dated(world)
    data = home(world, KID2)
    assert data["catch_up"] is None and {r["id"] for r in data["behind"]} == {old, recent}


def test_a_completed_catch_up_is_counted_and_none_is_offered_after_it(world, bank):
    old, _ = dated(world)
    for s in (s["id"] for s in bank.skills if s["unit"] == old):
        world.store.save_progress(uid(KID), s, started_at=STAMP, mastered_at=STAMP)
    assert home(world)["catch_up"]["done"] == 1 and home(world)["catch_up"]["next"] is None


def test_the_teacher_sees_when_they_joined_and_the_catch_ups_apart_from_lateness(world):
    old, recent = dated(world)
    cards = {c["email"]: c for c in world.get(f"/api/classes/{world.a['id']}/students", headers=auth(TEACHER)).json()["students"]}
    me = cards[KID]
    assert me["joined"] == (clock.school_day() - timedelta(days=20)).isoformat() and me["behind"] == 1
    assert me["catch_up"] == {"done": 0, "total": 1}
    assert {l["id"]: l["catch_up"] for l in me["lessons"]} == {old: True, recent: False}
    assert cards[KID2]["joined"] is None and cards[KID2]["catch_up"] is None and cards[KID2]["behind"] == 2
