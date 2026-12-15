"""A test's plan: the teacher sets days with a practice test or a simulation before the test; on such a day it is the student's daily
mission (forecast.stars `met`), home and the test's page show it, and the teacher sees how many did it."""
from datetime import datetime, timedelta, timezone

from mathly2 import clock
from mathly2.tests.test_realtests_api import KID, KID2, TEACHER, auth, bank, card_of, set_test, uid, world  # noqa: F401

MID_DEC = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)             # after STARS_FROM: the stars count past days


def day(n):
    return (clock.school_day() + timedelta(days=n)).isoformat()


def teacher_test(client, test_id):
    return next(t for c in client.get("/api/teaching/tests", headers=auth(TEACHER)).json() for t in c["tests"] if t["id"] == test_id)


def hand_in(store, test_id, kind, who=KID):
    scope = f"{test_id}:1" if kind == "exercise_test" else str(test_id)
    row = store.create_attempt(uid(who), kind, scope, clock.now(), clock.now() + timedelta(minutes=45), [])
    store.save_attempt(row["id"], submitted_at=clock.now() + timedelta(minutes=20), grade=70)


def test_a_teacher_sets_a_plan_and_the_teacher_and_the_student_see_it(world):
    client, store, lessons = world
    plan = [{"day": day(4), "kind": "practice"}, {"day": day(2), "kind": "simulation"}]
    test = set_test(client, lessons, days=10, plan=plan)
    assert test.status_code == 201
    assert [(i["day"], i["kind"], i["title"], i["done"]) for i in test.json()["plan"]] == [
        (day(2), "simulation", "מבחן סימולציה", 0), (day(4), "practice", "מבחן תרגול", 0)]
    assert [(i["day"], i["done"]) for i in card_of(client, test.json()["id"])["plan"]] == [(day(2), False), (day(4), False)]
    assert set_test(client, lessons, days=10, plan=[]).json()["plan"] == []                # an empty plan: none


def test_a_plan_day_must_be_before_the_test_not_past_and_one_a_day(world):
    client, _, lessons = world
    for plan in ([{"day": day(10), "kind": "practice"}], [{"day": day(-1), "kind": "practice"}],
                 [{"day": day(3), "kind": "practice"}, {"day": day(3), "kind": "simulation"}]):
        assert set_test(client, lessons, days=10, plan=plan).status_code == 422
    assert set_test(client, lessons, days=10, plan=[{"day": day(3), "kind": "quiz"}]).status_code == 422
    assert set_test(client, lessons, days=20, plan=[{"day": day(i), "kind": "practice"} for i in range(13)]).status_code == 422


def test_changing_the_plan_and_moving_the_test_earlier_drops_the_days_after_it(world):
    client, _, lessons = world
    test = set_test(client, lessons, days=10, plan=[{"day": day(2), "kind": "practice"}, {"day": day(8), "kind": "simulation"}]).json()
    moved = client.put(f"/api/tests/{test['id']}", json={"date": day(6)}, headers=auth(TEACHER)).json()
    assert [i["day"] for i in moved["plan"]] == [day(2)]
    again = client.put(f"/api/tests/{test['id']}", json={"plan": [{"day": day(5), "kind": "simulation"}]}, headers=auth(TEACHER)).json()
    assert [(i["day"], i["kind"]) for i in again["plan"]] == [(day(5), "simulation")]
    assert client.put(f"/api/tests/{test['id']}", json={"plan": []}, headers=auth(TEACHER)).json()["plan"] == []


def test_on_a_planned_day_the_activity_is_the_mission_and_keeps_the_stars(world):
    client, store, lessons = world
    client.set_time(MID_DEC)
    for who in (KID, KID2):
        client.get("/api/me", headers=auth(who))                         # signs in: the class's row learns the user id
    test = set_test(client, lessons, days=14, plan=[{"day": day(0), "kind": "simulation"}]).json()
    home = client.get("/api/home", headers=auth(KID)).json()
    stars = home["tests"][0]["forecast"]["stars"]
    assert stars["plan_today"] == {"kind": "simulation", "title": "מבחן סימולציה", "done": False} and not stars["safe"]
    hand_in(store, test["id"], "exercise_test")                         # a practice test is not the planned simulation
    assert not card_of(client, test["id"])["forecast"]["stars"]["safe"]
    hand_in(store, test["id"], "simulation")
    stars = card_of(client, test["id"])["forecast"]["stars"]
    assert stars["safe"] and stars["plan_today"]["done"] and stars["need"] == 10 and stars["done"] == 0
    assert teacher_test(client, test["id"])["plan"][0]["done"] == 1
    client.set_time(MID_DEC + timedelta(days=1))                         # the next day: KID kept every star, KID2 lost half of one
    assert card_of(client, test["id"])["forecast"]["stars"]["kept"] == 5.0
    assert card_of(client, test["id"], KID2)["forecast"]["stars"]["kept"] == 4.5
    assert card_of(client, test["id"])["plan"][0]["done"] is True



def test_a_test_set_without_a_plan_gets_the_suggested_one_from_the_day_it_is_set(world):
    client, _, lessons = world
    got = set_test(client, lessons, days=30).json()["plan"]                                 # weekly practice back from 9 days before
    assert [(i["day"], i["kind"]) for i in got] == [(day(7), "practice"), (day(14), "practice"), (day(21), "practice"),
                                                   (day(23), "simulation"), (day(27), "simulation"), (day(28), "practice")]
    short = set_test(client, lessons, days=5).json()["plan"]                                 # 5 days: only what is not past
    assert [(i["day"], i["kind"]) for i in short] == [(day(2), "simulation"), (day(3), "practice")]
