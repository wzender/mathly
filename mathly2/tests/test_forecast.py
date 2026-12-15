"""The forecast grade (forecast.py): a chance per skill from its state and latest answers, averaged over the test's skills, with a range."""
from datetime import timedelta

from mathly2 import clock, forecast
from mathly2.tests.test_realtests_api import KID, TEACHER, auth, bank, covered, finished, set_test, uid, world  # noqa: F401  (fixtures)


def test_nothing_done_is_a_wide_guess_from_the_states():
    got = forecast.compute(["a", "b"], {}, set(), {})
    assert {k: got[k] for k in ("grade", "low", "high", "answers")} == {"grade": 30, "low": 5, "high": 55, "answers": 0}
    assert got["placement"] == {"done": 0, "need": forecast.PLACEMENT} and got["league"] == 0
    assert forecast.compute(["a", "b"], {"a": "mastered", "b": "learning"}, set(), {})["grade"] == round(100 * (0.85 + 0.5) / 2)
    assert forecast.compute([], {}, set(), {}) is None


def test_right_answers_raise_a_skill_and_wrong_ones_lower_it_the_newest_most():
    base = forecast.skill_chance("learning", False, [])
    up = forecast.skill_chance("learning", False, [(True, 1.0)] * 5)
    down = forecast.skill_chance("learning", False, [(False, 1.0)] * 5)
    assert down < base < up
    newest_right = forecast.skill_chance("learning", False, [(True, 1.0), (False, 1.0)])
    newest_wrong = forecast.skill_chance("learning", False, [(False, 1.0), (True, 1.0)])
    assert newest_right > newest_wrong


def test_a_test_answer_counts_double_a_mastered_skill_has_a_floor_and_a_faded_one_loses_a_tenth():
    assert forecast.skill_chance("learning", False, [(True, 2.0)]) > forecast.skill_chance("learning", False, [(True, 1.0)])
    assert forecast.skill_chance("mastered", False, [(False, 1.0)] * 12) == forecast.MASTERED_FLOOR
    assert forecast.skill_chance("mastered", True, []) == forecast.skill_chance("mastered", False, []) * 0.9


def test_placement_until_enough_answers_then_a_league_by_the_grade():
    few = forecast.compute(["a"], {}, set(), {"a": [(True, 1.0)] * 5})
    assert few["placement"] == {"done": 5, "need": 15}
    many = forecast.compute(["a", "b"], {}, set(), {"a": [(True, 1.0)] * 8, "b": [(True, 1.0)] * 8})
    assert many["placement"] is None and many["leagues"][many["league"]]["at"] <= many["grade"]
    assert [forecast.league_of(g) for g in (0, 54, 55, 69, 70, 84, 85, 100)] == [0, 0, 1, 1, 2, 2, 3, 3]


def test_the_range_narrows_with_answers():
    widths = []
    for n in (0, 5, 20, 80, 400):
        got = forecast.compute(["a"], {}, set(), {"a": [(True, 1.0)] * n} if n else {})
        widths.append(got["high"] - got["low"])
    assert widths == sorted(widths, reverse=True) and widths[-1] >= 2 * forecast.NARROWEST - 1


def test_helped_answers_do_not_count_and_tests_come_first():
    by = forecast.answers_by_skill([{"skill_id": "a", "correct": True, "counted": False}, {"skill_id": "a", "correct": False, "counted": True}],
                                   [("a", True)])
    assert by == {"a": [(True, forecast.TEST_WEIGHT), (False, 1.0)]}


# ---- the routes ----

def test_the_test_card_the_nearest_forecast_and_the_teacher_all_carry_it(world):
    client, store, lessons = world
    client.get("/api/me", headers=auth(KID))                                                  # signed in: the class knows the account
    test = set_test(client, lessons, days=14).json()
    skills = covered(client.app.state.bank, lessons[:2])
    first = client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()["forecast"]
    assert first["grade"] == 30 and first["answers"] == 0
    for s in skills:
        for n in range(3):
            store.add_answer(uid(KID), s, f"{s}:{n}", True, True, None, clock.school_day())
    later = client.get("/api/forecast", headers=auth(KID)).json()
    assert later["test"]["id"] == test["id"] and later["forecast"]["grade"] > 30 and later["forecast"]["answers"] == 3 * len(skills)
    assert later["forecast"]["high"] - later["forecast"]["low"] < first["high"] - first["low"]
    wrong = [{"skill_id": s, "key": f"{s}:x"} for s in skills for _ in range(2)]
    finished(store, test["id"], "exercise_test", f"{test['id']}:1", 0, questions=wrong)     # a practice test with every answer wrong
    after_test = client.get("/api/forecast", headers=auth(KID)).json()["forecast"]["grade"]
    assert after_test < later["forecast"]["grade"]                                            # honest: a bad test lowers it
    teacher = client.get("/api/teaching/tests", headers=auth(TEACHER)).json()
    row = next(s for c in teacher for t in c["tests"] for s in t["students"] if s["email"] == KID)
    assert row["forecast"]["grade"] == after_test


def test_no_test_means_no_forecast(world):
    client, store, lessons = world
    assert client.get("/api/forecast", headers=auth(KID)).json() == {"test": None, "forecast": None}


def test_home_carries_the_next_step_toward_the_tests_material(world):
    client, store, lessons = world
    set_test(client, lessons, days=30)
    step = client.get("/api/home", headers=auth(KID)).json()["next_step"]
    assert step["kind"] in ("league", "next") and step["href"].startswith("#/round/") and step["questions"] == 10 and step["test"] is True
    assert step["lesson"]["id"] in lessons


def test_the_way_up_picks_the_best_rounds_one_after_another():
    from mathly2 import forecast
    skills = ["a1", "a2", "b1", "b2"]
    states = {"a1": "mastered", "a2": "mastered", "b1": "learning", "b2": "not_started"}
    answers = {"b1": [(False, 1.0)] * 3}
    got = forecast.boost(skills, states, set(), answers, {"A": ["a1", "a2"], "B": ["b1", "b2"]})
    now = forecast.compute(skills, states, set(), answers)["grade"]
    assert got["gains"] and got["gains"][0] == max(forecast.gain_of_round(skills, states, set(), answers, g) for g in (["a1", "a2"], ["b1", "b2"]))
    assert got["grade"] == min(100, now + sum(got["gains"])) and len(got["gains"]) <= 3 and all(g > 0 for g in got["gains"])
    assert [r["gain"] for r in got["rounds"]] == got["gains"] and got["rounds"][0]["lesson"] in ("A", "B")
    assert forecast.boost(skills, states, set(), answers, {}) == {"gains": [], "rounds": [], "grade": now}


# --- the stars: 10 when the test is set, kept by the daily mission, part of a star lost on a day without it ---

def test_the_stars_start_at_five_and_move_in_halves():
    from datetime import date, timedelta
    from mathly2 import forecast
    test = date(2027, 1, 30)
    far, week, sprint = test - timedelta(days=20), test - timedelta(days=6), test - timedelta(days=2)
    assert forecast.stars(5, far, test, far, {})["stars"] == 5
    assert [forecast.day_change(d, 0) for d in (20, 6, 2, 0)] == [-0.5, -1.0, -1.0, 0.0]      # nothing done: a star in the last week
    assert forecast.day_change(20, 5) == 0 and forecast.day_change(6, 10) == -0.5 and forecast.day_change(2, 15) == -0.5   # half done: half
    assert forecast.day_change(6, 9) == -1.0                                                  # under half: all of it
    assert forecast.day_change(20, 10) == 0 and forecast.day_change(20, 20) == 0 and forecast.day_change(20, 30) == 0.5   # 2 extra rounds: ½
    idle = forecast.stars(5, week - timedelta(days=2), test, week, {})
    assert idle["stars"] == 3.5 and idle["kept"] == 3.5 and [d["change"] for d in idle["days"]] == [-1.0, -0.5]   # 7 days left, then 8
    assert idle["need"] == 20 and not idle["safe"] and idle["at_risk"] == 1.0
    kept = forecast.stars(4, sprint, test, sprint, {sprint: 50})
    assert kept["safe"] and kept["bonus"] == 0.5 and kept["stars"] == 4.5 and kept["kept"] == 4   # today's extra rounds show now
    assert forecast.stars(5, far, test, far, {far: 60})["stars"] == 5                         # never above 5
    assert forecast.stars(0.5, sprint - timedelta(days=1), test, sprint, {})["stars"] == 0    # never below 0
    assert [forecast.mission_rounds(d) for d in (20, 10, 5, 2, 0)] == [1, 1, 2, 3, 0]


def test_a_diligent_student_keeps_all_five_stars_to_the_test():
    from datetime import date, timedelta
    from mathly2 import forecast
    test = date(2026, 12, 31)
    set_on = test - timedelta(days=14)
    every_day = {test - timedelta(days=n): forecast.mission_rounds(n) * 10 for n in range(15)}
    for left in (14, 10, 7, 3, 1, 0):
        assert forecast.stars(5, set_on, test, test - timedelta(days=left), every_day)["stars"] == 5


def test_the_test_card_says_what_each_day_added_to_the_forecast(world):
    client, store, lessons = world
    client.get("/api/me", headers=auth(KID))
    test = set_test(client, lessons, days=14).json()
    skills = covered(client.app.state.bank, lessons[:2])
    today = clock.school_day()
    assert client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()["gains"] == []      # nothing done yet
    for s in skills:
        for n in range(3):
            store.add_answer(uid(KID), s, f"{s}:{n}", True, True, None, today - timedelta(days=1))
        store.add_answer(uid(KID), s, f"{s}:w", False, True, None, today)
    card = client.get(f"/api/tests/{test['id']}", headers=auth(KID)).json()
    yesterday, now = card["gains"][1], card["gains"][0]
    assert now["day"] == today.isoformat() and yesterday["day"] == (today - timedelta(days=1)).isoformat()
    assert yesterday["change"] > 0 and yesterday["what"] == ["תרגול"] and yesterday["answers"] == 3 * len(skills)   # right answers added
    assert now["change"] < 0 and now["answers"] == len(skills)                                   # honest: wrong ones took away
    assert card["forecast"]["stars"]["stars"] == 5                                               # a test set today starts with five stars
    assert "gains" not in client.get("/api/forecast", headers=auth(KID)).json()["forecast"]      # only the test's page counts them


def test_a_day_whose_planned_activity_was_handed_in_keeps_the_stars():
    from datetime import date, timedelta
    from mathly2.forecast import stars
    since, test_day = date(2026, 12, 14), date(2026, 12, 28)
    today = since + timedelta(days=2)
    plain = stars(5.0, since, test_day, today, {})
    planned = stars(5.0, since, test_day, today, {}, met={since, today})
    assert plain["kept"] == 4.0 and planned["kept"] == 4.5 and planned["safe"] and not plain["safe"]


def test_the_daily_log_marks_each_day_of_the_recommended_practice_up_to_two_weeks():
    from datetime import date, timedelta
    test_day, today = date(2026, 12, 28), date(2026, 12, 22)
    since = today - timedelta(days=20)
    log = forecast.daily_log(since, test_day, today, {date(2026, 12, 21): 25, date(2026, 12, 20): 12}, {date(2026, 12, 19)})
    assert len(log) == 14 and log[-1]["day"] == "2026-12-22"
    by = {r["day"]: r for r in log}
    assert by["2026-12-21"] == {"day": "2026-12-21", "need": 20, "done": 25, "ok": True}       # the last week: two rounds
    assert by["2026-12-20"]["need"] == 10 and by["2026-12-20"]["ok"]                            # eight days left: one round
    assert by["2026-12-19"]["ok"] and not by["2026-12-18"]["ok"]                                 # a planned test that day counts
    assert forecast.daily_log(today, test_day, today, {}) == [{"day": "2026-12-22", "need": 20, "done": 0, "ok": False}]
