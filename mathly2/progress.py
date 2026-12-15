"""A class's progress for its teacher (PRD TCH-7, TCH-10): per lesson, never per skill, with the periods and the readiness per
student. Nothing is stored: it is all read from the students' progress, quizzes and tests, the lessons' dates and the bank."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request

from . import attempts, clock, readiness, reads
from .access import need
from .learning import LEARNING, MASTERED, NOT_STARTED, skill_state
from .realtests import _my_class, facts_for, prime_students, readiness_for
from .store import _when

router = APIRouter(prefix="/api/classes")

MONTHS = {"ספטמבר": 9, "אוקטובר": 10, "נובמבר": 11, "דצמבר": 12, "ינואר": 1, "פברואר": 2, "מרץ": 3, "אפריל": 4, "מאי": 5, "יוני": 6}
PERIODS = ({"id": 1, "label": "ספט׳–דצמ׳"}, {"id": 2, "label": "ינו׳–יוני"})


def period_of_month(month: int) -> int:
    return 1 if 9 <= month <= 12 else 2


def school_year(today: date) -> int:
    """The calendar year in which this school year began (it starts in September)."""
    return today.year if today.month >= 9 else today.year - 1


def period_end(period: int, today: date) -> date:
    year = school_year(today)
    return date(year, 12, 31) if period == 1 else date(year + 1, 6, 30)


def lesson_period(lesson: dict, due: date | None) -> int:
    """By the lesson's date in the curriculum or, without one, by the last month of the bank's month for it."""
    if due:
        return period_of_month(due.month)
    month = MONTHS.get(str(lesson.get("when", "")).split("–")[-1].strip())
    return period_of_month(month) if month else 2


def _day(value) -> date | None:
    if not value:
        return None
    try:
        moment = value if isinstance(value, datetime) else _when(value)
    except ValueError:
        return None
    return clock.school_day(moment) if moment.tzinfo else moment.date()


def state_on(progress: dict | None, end: date, today: date) -> str:
    """The skill's state at the end of a period (today's state while the period has not ended). Mastery never goes away, so the stored times say."""
    if end >= today:
        return skill_state(progress)
    if progress:
        mastered, started = _day(progress.get("mastered_at")), _day(progress.get("started_at"))
        if mastered and mastered <= end:
            return MASTERED
        if (started and started <= end) or (mastered and mastered <= end):
            return LEARNING
    return NOT_STARTED


def joined_days(members: list[dict]) -> dict[str, date]:
    """The students who joined the class mid-year (skills.late_join), by email: the day each joined."""
    from .skills import late_join
    first = min((m["added_at"] for m in members if m.get("added_at")), default=None, key=str)
    days = {m["email"]: late_join(m.get("added_at"), first) for m in members}
    return {e: d for e, d in days.items() if d}


def best_quiz(rows: list[dict], end: date, today: date) -> int | None:
    """The best grade of the quizzes handed in by the end of the period."""
    grades = [r["grade"] for r in rows if r.get("submitted_at") and r.get("grade") is not None and (end >= today or _day(r["submitted_at"]) <= end)]
    return max(grades) if grades else None


@router.get("/{class_id}/progress")
def class_progress(class_id: int, request: Request, period: int | None = None, user: dict = Depends(need("class.teach"))) -> dict:
    klass = _my_class(request, user, class_id)
    store, bank, here = request.app.state.store, request.app.state.bank, reads.of(request)
    today = clock.school_day()
    current = period_of_month(today.month)
    if period is None:
        period = current
    if period not in (1, 2):
        raise HTTPException(422, "תקופה לא מוכרת")
    end = period_end(period, today)
    members = store.members(klass["id"])
    ids = [m["user_id"] for m in members if m["user_id"]]
    here.prefetch(("curriculum",), ("tests_of_classes", [klass["id"]]))
    prime_students(request, ids, kinds=("exercise_test", "simulation", "quiz"))
    dates = here.curriculum()
    lessons = [l for l in bank.lessons_with_skills() if lesson_period(l, dates.get(l["id"])) == period]
    now_view = end >= today
    joined = joined_days(members)
    students = []
    for m in members:
        uid, came = m["user_id"], joined.get(m["email"])
        states = {p["skill_id"]: p for p in here.progress_of(uid)} if uid else {}
        quizzes: dict[str, list[dict]] = {}
        for row in (here.attempts_of(uid, "quiz") if uid else []):
            quizzes.setdefault(row["scope"], []).append(row)
        coverage = {}
        for lesson in lessons:
            mine = {s["id"]: state_on(states.get(s["id"]), end, today) for s in lesson["skills"]}
            best = best_quiz(quizzes.get(lesson["id"], []), end, today)
            mastered = sum(1 for v in mine.values() if v == MASTERED)
            passed = any(r.get("submitted_at") and r["grade"] is not None and r["grade"] >= attempts.PASS_GRADE and (now_view or _day(r["submitted_at"]) <= end)
                         for r in quizzes.get(lesson["id"], []))
            completed = passed or (bool(mine) and mastered == len(mine))
            due = dates.get(lesson["id"])
            started = best is not None or any(v != NOT_STARTED for v in mine.values())
            catch_up = bool(due and came and due < came)
            coverage[lesson["id"]] = {"state": "completed" if completed else "learning" if started else "not_started",
                                      "percent": round(100 * mastered / len(mine)) if mine else 0, "best": best, "completed": completed,
                                      "behind": bool(now_view and due and due < today and not completed and not catch_up), "catch_up": catch_up}
        students.append({"email": m["email"], "signed_in": bool(uid), "lessons": coverage, "joined": came.isoformat() if came else None})
    nearest = next((t for t in sorted(store.tests_of_classes([klass["id"]]), key=lambda t: t["date"]) if t["date"] >= today), None)
    test = None
    if nearest:
        rows = []
        for m in members:
            facts = facts_for(request, m["user_id"], nearest, today)
            ready = readiness_for(facts)
            covered = len(facts["covered"])
            rows.append({"email": m["email"], "signed_in": bool(m["user_id"]), "readiness": ready,
                         "mastery": round(100 * facts["mastered"] / covered) if covered else None,          # shown beside it; not part of it
                         "practice": ready["practice_best"], "simulation": ready["simulation_best"],
                         "practices": ready["practices"], "simulations": ready["simulations"]})
        names = {l["id"]: l["name"] for l in bank.lessons}
        test = {"id": nearest["id"], "date": nearest["date"].isoformat(), "days_left": (nearest["date"] - today).days,
                "lessons": [names.get(i, i) for i in nearest["lessons"]], "students": rows}
    return {"class": {"id": klass["id"], "name": klass["name"]}, "period": period, "current_period": current, "as_of": min(end, today).isoformat(),
            "periods": [{**p, "current": p["id"] == current} for p in PERIODS],
            "lessons": [{"id": l["id"], "name": l["name"], "due_date": dates[l["id"]].isoformat() if l["id"] in dates else None} for l in lessons],
            "students": students, "test": test}


# ---- each student's activity: how much and how long, in all and day by day ----

ACTIVITY_DAYS = (7, 14, 30)
TEST_KINDS = ("quiz", "exercise_test", "simulation", "gaps_round")
TEST_TITLES = {"quiz": "בוחן", "exercise_test": "מבחן תרגול", "simulation": "מבחן סימולציה", "gaps_round": "מבחן השלמת פערים"}
RECENT_TESTS = 30                    # the student's card lists the tests handed in over this many days
TEST_CAP = 120 * 60                  # a quiz or test counts at most two hours (one left open is not time spent)


@router.get("/{class_id}/activity")
def class_activity(class_id: int, request: Request, days: int = 14, user: dict = Depends(need("class.teach"))) -> dict:
    """For each student of the class: practice answers (right ones too), the estimated time, and quizzes and tests handed in, since the
    school year began and over the last `days` days, with each of those days. Time: practice from the view m2_daily_practice (the gaps
    between answers), quizzes and tests from start to hand-in."""
    if days not in ACTIVITY_DAYS:
        raise HTTPException(422, "טווח לא מוכר")
    klass = _my_class(request, user, class_id)
    today = clock.school_day()
    members = request.app.state.store.members(klass["id"])
    prime_students(request, [m["user_id"] for m in members if m["user_id"]], kinds=TEST_KINDS)
    students = activity_rows(request, members, days, today)
    students.sort(key=lambda s: (-s["recent"]["answers"], s["email"]))
    return {"class": {"id": klass["id"], "name": klass["name"]}, "days": days, "since": date(school_year(today), 9, 1).isoformat(), "students": students}


def activity_rows(request: Request, members: list[dict], days: int, today: date, since: date | None = None) -> list[dict]:
    """Each member's activity (as class_activity): the totals since the school year began (or `since`, a lighter read), the last `days`
    days and each of those days."""
    store, here = request.app.state.store, reads.of(request)
    start = since or date(school_year(today), 9, 1)
    first = today - timedelta(days=days - 1)
    ids = [m["user_id"] for m in members if m["user_id"]]
    practice: dict[str, dict[date, dict]] = {}
    for r in store.daily_practice(ids, start):
        practice.setdefault(r["user_id"], {})[r["day"]] = r
    students = []
    for m in members:
        uid = m["user_id"]
        by_day: dict[date, dict] = {d: {"answers": r["answers"], "correct": r["correct"], "seconds": r["seconds"], "tests": 0}
                                    for d, r in (practice.get(uid, {}) if uid else {}).items()}
        for kind in TEST_KINDS:
            for row in (here.attempts_of(uid, kind) if uid else []):
                done, began = _when(row.get("submitted_at")), _when(row.get("started_at"))
                if not done or not began:
                    continue
                day = clock.school_day(began)
                if day < start:
                    continue
                cell = by_day.setdefault(day, {"answers": 0, "correct": 0, "seconds": 0, "tests": 0})
                cell["tests"] += 1
                cell["seconds"] += int(min(max((done - began).total_seconds(), 0), TEST_CAP))

        def total(cells: list[dict]) -> dict:
            return {"answers": sum(c["answers"] for c in cells), "correct": sum(c["correct"] for c in cells),
                    "minutes": round(sum(c["seconds"] for c in cells) / 60), "tests": sum(c["tests"] for c in cells),
                    "days": sum(1 for c in cells if c["answers"] or c["tests"])}

        recent = [(first + timedelta(days=i)) for i in range(days)]
        empty = {"answers": 0, "correct": 0, "seconds": 0, "tests": 0}
        active = [d for d, c in by_day.items() if c["answers"] or c["tests"]]
        students.append({"email": m["email"], "signed_in": bool(uid), "total": total(list(by_day.values())),
                         "recent": total([by_day.get(d, empty) for d in recent]), "last_day": max(active).isoformat() if active else None,
                         "daily": [{"day": d.isoformat(), **{k: v for k, v in by_day.get(d, empty).items() if k != "seconds"},
                                    "minutes": round(by_day.get(d, empty)["seconds"] / 60)} for d in recent]})
    return students


def handed_in(request: Request, uid: str | None, today: date) -> list[dict]:
    """The quizzes and tests the student handed in over the last RECENT_TESTS days, newest first: kind, title, date, grade, questions,
    and for closing the gaps each lesson with its score and whether it closed."""
    if not uid:
        return []
    from .rounds import GAPS, _graded, gap_results
    bank, here, since = request.app.state.bank, reads.of(request), today - timedelta(days=RECENT_TESTS - 1)
    names = {l["id"]: l["name"] for l in bank.lessons}
    out = []
    for kind in TEST_KINDS:
        for row in here.attempts_of(uid, kind):
            done = _when(row.get("submitted_at"))
            if not done or clock.school_day(done) < since:
                continue
            item = {"kind": kind, "title": TEST_TITLES[kind], "date": clock.school_day(done).isoformat(), "at": done.isoformat(),
                    "grade": row.get("grade"), "questions": len(row.get("questions") or [])}
            if kind == "quiz":
                item["title"] = f"בוחן: {names.get(row['scope'], row['scope'])}"
            if kind == GAPS:
                item["lessons"] = [{"name": g["name"], "right": g["right"], "total": g["total"], "closed": g["closed"]}
                                   for g in gap_results(bank, _graded(bank, row))]
            out.append(item)
    out.sort(key=lambda t: t["at"], reverse=True)
    return out


# ---- the students as cards: a summary of each (the teacher's "תלמידים" view) ----

WEEK = 7
INVEST = {"days": (5, 40), "minutes": (90, 35), "answers": (70, 25)}   # over the week: (the target, its points); 100 in all


def investment(week: dict) -> dict:
    """How much the student put in over the last week, 0-100: active days (5 for 40 points), time (90 minutes for 35) and practice
    (70 answers for 25), each up to its target. With each part, so the teacher sees what it is made of."""
    parts = {k: round(points * min(1.0, week[k] / target)) for k, (target, points) in INVEST.items()}
    return {"score": sum(parts.values()), "parts": parts, "targets": {k: {"target": t, "points": pts} for k, (t, pts) in INVEST.items()}}


@router.get("/{class_id}/students")
def class_students(class_id: int, request: Request, user: dict = Depends(need("class.teach"))) -> dict:
    """A card for each student: the last 7 days (answers, right ones, time, active days, each day), the investment score, the forecast
    grade for the class's nearest test with the readiness, and the lessons (completed, behind). The weakest first."""
    return student_cards(request, _my_class(request, user, class_id))


def student_cards(request: Request, klass: dict, only: str | None = None) -> dict:
    """The students' cards of a class (class_students); with `only` (an email), that student's card alone (a parent's view, parents.py)."""
    from .realtests import forecast_for
    store, bank, here, today = request.app.state.store, request.app.state.bank, reads.of(request), clock.school_day()
    everyone = store.members(klass["id"])
    members = [m for m in everyone if only is None or m["email"] == only]
    ids = [m["user_id"] for m in members if m["user_id"]]
    here.prefetch(("curriculum",), ("tests_of_classes", [klass["id"]]))
    prime_students(request, ids, kinds=TEST_KINDS)
    activity = {a["email"]: a for a in activity_rows(request, members, WEEK, today)}
    dates = here.curriculum()
    wanted = set(klass.get("lessons") or [])
    lessons = [l for l in bank.lessons_with_skills() if not wanted or l["id"] in wanted]
    nearest = next((t for t in sorted(store.tests_of_classes([klass["id"]]), key=lambda t: t["date"]) if t["date"] >= today), None)
    names = {l["id"]: l["name"] for l in bank.lessons}
    joined = joined_days(everyone)                                       # mid-year is against the whole class
    cards = []
    for m in members:
        uid, act, came = m["user_id"], activity[m["email"]], joined.get(m["email"])
        states = {p["skill_id"]: skill_state(p) for p in here.progress_of(uid)} if uid else {}
        passed = {r["scope"] for r in (here.attempts_of(uid, "quiz") if uid else [])
                  if r.get("submitted_at") and r["grade"] is not None and r["grade"] >= attempts.PASS_GRADE}
        rows = []
        for lesson in lessons:
            skills = [s["id"] for s in lesson["skills"]]
            mastered = sum(1 for s in skills if states.get(s) == MASTERED)
            completed = lesson["id"] in passed or (bool(skills) and mastered == len(skills))
            due = dates.get(lesson["id"])
            started = completed or any(states.get(s, NOT_STARTED) != NOT_STARTED for s in skills)
            catch_up = bool(due and came and due < came)                 # dated before a mid-year join: a catch-up, not lateness
            rows.append({"id": lesson["id"], "name": lesson["name"], "state": "completed" if completed else "learning" if started else "not_started",
                         "percent": round(100 * mastered / len(skills)) if skills else 0, "due_date": due.isoformat() if due else None,
                         "behind": bool(due and due < today and not completed and not catch_up), "catch_up": catch_up})
        test = None
        if nearest:
            facts = facts_for(request, uid, nearest, today)
            f = forecast_for(request, uid, facts, today)
            ready = readiness_for(facts)
            covered = len(facts["covered"])
            test = {"forecast": {k: f[k] for k in ("grade", "low", "high", "answers")} if f else None, "readiness": ready,
                    "mastery": round(100 * facts["mastered"] / covered) if covered else None,
                    "practice": ready["practice_best"], "practices": ready["practices"],
                    "simulation": ready["simulation_best"], "simulations": ready["simulations"]}
        week = {**act["recent"], "daily": act["daily"]}
        cards.append({"email": m["email"], "signed_in": bool(uid), "week": week, "investment": investment(week),
                      "last_day": act["last_day"], "total": act["total"], "test": test, "lessons": rows, "tests": handed_in(request, uid, today),
                      "completed": sum(1 for r in rows if r["state"] == "completed"), "behind": sum(1 for r in rows if r["behind"]),
                      "joined": came.isoformat() if came else None,
                      "catch_up": {"done": sum(1 for r in rows if r["catch_up"] and r["state"] == "completed"),
                                   "total": sum(1 for r in rows if r["catch_up"])} if came else None})
    def needs_attention(c):                                              # the lower of investment and readiness first
        f = (c["test"] or {}).get("forecast")
        return (min(c["investment"]["score"], f["grade"] if f else 100), c["email"])
    cards.sort(key=needs_attention)
    return {"class": {"id": klass["id"], "name": klass["name"]}, "days": WEEK, "lessons": len(lessons),
            "test": {"id": nearest["id"], "date": nearest["date"].isoformat(), "days_left": (nearest["date"] - today).days,
                     "lessons": [names.get(i, i) for i in nearest["lessons"]]} if nearest else None,
            "students": cards}
