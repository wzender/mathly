"""The week's investment on the student's home (realtests.my_investment): days, minutes and answers of the last 7 days, 0-100."""
from datetime import timedelta

from mathly2 import clock
from mathly2.tests.test_assignments_api import KID, KID2, auth, bank, uid, world  # noqa: F401


def practise(world, who, day, n):
    for i in range(n):
        world.store.add_answer(uid(who), "t1", f"q{day}-{i}", True, True, None, day)


def investment(world, who=KID):
    return world.get("/api/home", headers=auth(who)).json()["investment"]


def test_no_practice_is_zero_with_the_targets(world):
    inv = investment(world)
    assert inv["score"] == 0 and inv["week"] == {"days": 0, "minutes": 0, "answers": 0}
    assert inv["targets"] == {"days": {"target": 5, "points": 40}, "minutes": {"target": 90, "points": 35},
                              "answers": {"target": 70, "points": 25}}


def test_the_last_seven_days_count_and_older_ones_do_not(world):
    today = clock.school_day()
    practise(world, KID, today, 20)
    practise(world, KID, today - timedelta(days=6), 15)
    practise(world, KID, today - timedelta(days=7), 50)                  # a week ago: outside the window
    inv = investment(world)
    assert inv["week"]["days"] == 2 and inv["week"]["answers"] == 35
    assert inv["parts"]["days"] == 16 and inv["parts"]["answers"] == round(25 * 35 / 70)
    assert inv["score"] == sum(inv["parts"].values())
    assert investment(world, KID2)["score"] == 0                          # each student their own


def test_a_full_week_is_a_hundred(world):
    today = clock.school_day()
    for d in range(5):
        practise(world, KID, today - timedelta(days=d), 20)
    inv = investment(world)
    assert inv["parts"]["days"] == 40 and inv["parts"]["answers"] == 25
