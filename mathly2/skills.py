"""Practicing a skill: the question on screen, answers and help, the path and the collection.
The server decides right and wrong, the day, and mastery; the browser never receives which choice is correct
for a practice question."""
from __future__ import annotations

import logging

from fastapi import Query, APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from . import attempts, clock, comets, quiz, reads, rounds
from .access import learner, my_classes
from .learning import (DAILY_GOAL, MASTERED, current_round, is_faded, is_mastered, last_counted, next_in_round, next_skill, skill_state, streak,
                       today_progress)

log = logging.getLogger("mathly2.skills")
router = APIRouter(prefix="/api")
RECENT = 30   # how many recently answered skills the "next skill" looks at


class Answer(BaseModel):
    question_key: str
    choice: int


def _skill(request: Request, skill_id: str, user: dict | None = None) -> dict:
    """The skill, or 404. With a user: also 404 when it is in a lesson they cannot see (a subject their classes do not study)."""
    skill = request.app.state.bank.skill(skill_id)
    shown = visible_lesson_ids(request, user) if user else None
    if not skill or (shown is not None and skill["unit"] not in shown):
        raise HTTPException(404, "המיומנות לא נמצאה")
    return skill


def _run(rows: list[dict]) -> int:
    """Correct answers in a row (up to 3) among the answers that count for mastery."""
    run = 0
    for answer in reversed(last_counted(rows)):
        if not answer["correct"]:
            break
        run += 1
    return run


def _current_question(request: Request, user: dict, skill_id: str, progress: dict | None, rows: list[dict]) -> tuple[dict | None, dict | None]:
    """The question on screen, picked and remembered if there is none. (served question or None when the round is done, progress)
    A student who practised before rounds existed begins a new round: their earlier answers are past rounds."""
    bank, store = request.app.state.bank, request.app.state.store
    keys = bank.practice_keys(skill_id)
    if not keys:
        return None, progress
    start = progress.get("round_start") if progress else None
    rnd = current_round(keys, rows, start)
    if rnd["done"]:
        return None, progress
    key = progress["current_key"] if progress else None
    if key not in rnd["left"] or start is None:
        key = next_in_round(rnd["left"])
        progress = store.save_progress(user["id"], skill_id, current_key=key, current_helped=False,
                                       **({"round_start": len(rows)} if start is None else {}))
    return bank.practice_question(skill_id, key), progress


def _named(bank, ids: list[str]) -> list[dict]:
    return [{"id": i, "name": bank.skill(i)["name"]} for i in ids if bank.skill(i)]


def _round_view(request: Request, skill_id: str, rows: list[dict], round_start: int | None) -> dict:
    """Where the student is in the round: how many answered, a result per answer, and when it is done, how it went (never the right answers)."""
    bank = request.app.state.bank
    keys = bank.practice_keys(skill_id)
    rnd = current_round(keys, rows, round_start)
    results = [r["correct"] for r in rnd["answers"]]
    view = {"total": len(keys), "answered": len(results), "results": results, "done": rnd["done"], "result": None}
    if rnd["done"]:
        missed = []
        for r in rnd["answers"]:
            if r["correct"]:
                continue
            served = bank.practice_question(skill_id, r["question_key"])
            mistake = bank.mistake(r.get("mistake_id"))
            back = bank.skill(mistake["back"]) if mistake and mistake["back"] else None
            missed.append({"question": served["question"] if served else "", "mistake": {"name": mistake["name"], "tip": mistake["tip"]} if mistake else None,
                           "back": {"id": back["id"], "name": back["name"]} if back and back["id"] != skill_id else None})
        view["result"] = {"right": sum(results), "total": len(keys), "missed": missed}
    return view


def studied_subjects(request: Request, user: dict) -> list[str] | None:
    """The subjects of the student's classes, in the bank's subject order; None means all (a teacher or a developer)."""
    from .access import my_classes
    classes = my_classes(request, user)
    if set(user["roles"]) - {"student"} and not classes:                 # a teacher or a developer who previews no class: everything
        return None
    mine = {s for c in classes for s in (c.get("subjects") or ["math"])}
    return [s["id"] for s in request.app.state.bank.subjects if s["id"] in mine]


LATE_DAYS = 14     # a student added this many days or more after a class's first student joined it mid-year


def late_join(added_at, first_added_at):
    """The school day a student joined a class mid-year (LATE_DAYS or more after its first student), else None. Lessons whose date in the
    curriculum came before it are catch-ups (השלמות): offered gently, never counted as behind."""
    from .store import _when
    try:
        mine, first = _when(added_at), _when(first_added_at)
        if not mine or not first:
            return None
        joined, started = clock.school_day(mine), clock.school_day(first)
    except (TypeError, ValueError):
        return None
    return joined if (joined - started).days >= LATE_DAYS else None


def joined_on(request: Request, user: dict):
    """The day the student joined mid-year (late_join), for a student in their own classes; None for anyone on time in some class, or
    for a teacher previewing a class. Lessons dated before it are catch-ups, not behind."""
    here = reads.of(request)
    own = here.classes_of_student(user["email"])
    if not own:
        return None
    days = []
    for c in own:
        members = here.members(c["id"])
        first = min((m["added_at"] for m in members if m.get("added_at")), default=None, key=str)
        day = late_join(c.get("added_at"), first)
        if day is None:
            return None
        days.append(day)
    return min(days)


def visible_lesson_ids(request: Request, user: dict) -> set[str] | None:
    """The lessons the student can see: every published lesson of the subjects their classes study, none before they are in a
    class. None means all (a teacher or a developer)."""
    subjects = studied_subjects(request, user)
    if subjects is None:
        return None
    return {lesson["id"] for lesson in request.app.state.bank.lessons if lesson.get("subject_id", "math") in subjects}


@router.get("/skills/{skill_id}")
def open_skill(skill_id: str, request: Request, user: dict = Depends(learner)) -> dict:
    bank, here = request.app.state.bank, reads.of(request)
    skill, uid = _skill(request, skill_id, user), user["id"]
    here.prefetch(("get_progress", uid, skill_id), ("answers_of", uid, skill_id), ("daily_correct", uid))      # one wait for all three
    rows = here.answers_of(uid, skill_id)
    question, progress = _current_question(request, user, skill_id, here.get_progress(uid, skill_id), rows)
    lesson = next(l for l in bank.lessons if l["id"] == skill["unit"])
    return {
        "id": skill_id, "name": skill["name"], "description": skill.get("description", ""),
        "lesson": {"id": lesson["id"], "name": lesson["name"]}, "subject_id": lesson.get("subject_id", "math"),
        "state": skill_state(progress), "question": question, "practice_available": bool(bank.question_keys(skill_id)),
        "round": _round_view(request, skill_id, rows, progress.get("round_start") if progress else None),
        "correct_in_row": _run(rows),
        "requires": _named(bank, skill.get("prereqs", [])),
        "opens": _named(bank, [s["id"] for s in bank.skills if skill_id in s.get("prereqs", [])]),
        "help": {"explanation": skill.get("description", ""), "solved_example": skill.get("worked_example")},
        "today": today_progress(here.daily_correct(uid), clock.school_day()),
        "tutor": hasattr(getattr(request.app.state, "reviewer", None), "tutor_reply"),     # 💬 the AI tutor (practice_tutor.py)
    }


@router.post("/skills/{skill_id}/help")
def open_help(skill_id: str, request: Request, user: dict = Depends(learner)) -> dict:
    """The student opened help for the question on screen: that answer will not count for mastery."""
    _skill(request, skill_id, user)
    request.app.state.store.save_progress(user["id"], skill_id, current_helped=True)
    return {"ok": True}


def _to_review(store, user_id: str, skill_id: str, key: str) -> None:
    try:
        store.add_review(user_id, [(skill_id, key, "practice")], clock.now())
    except Exception as exc:                                                         # bookkeeping never fails an answer
        log.warning("could not add a wrong answer to the review list: %s", type(exc).__name__)


@router.post("/skills/{skill_id}/answer")
def answer(skill_id: str, body: Answer, request: Request, user: dict = Depends(learner)) -> dict:
    """Grade one practice answer. The waits: the reads together, the answer written, the progress written once."""
    bank, store, here = request.app.state.bank, request.app.state.store, reads.of(request)
    _skill(request, skill_id, user)
    uid, today, now = user["id"], clock.school_day(), clock.now().isoformat()
    here.prefetch(("get_progress", uid, skill_id), ("answers_of", uid, skill_id), ("daily_correct", uid), ("reward_state", uid))
    progress = here.get_progress(uid, skill_id)
    if not progress or progress["current_key"] != body.question_key:
        raise HTTPException(409, "השאלה הזו כבר לא על המסך")
    graded = bank.grade(skill_id, body.question_key, body.choice)
    if graded is None:
        raise HTTPException(422, "תשובה לא חוקית")

    correct, counted = graded["correct"], not progress["current_helped"]
    mistake_id = graded["mistake"]["id"] if graded["mistake"] else None
    review = None if correct else reads.POOL.submit(_to_review, store, uid, skill_id, body.question_key)         # a wrong answer goes to חזרה, in parallel
    store.add_answer(uid, skill_id, body.question_key, correct, counted, mistake_id, today)
    before = here.answers_of(uid, skill_id)
    rows = before + [{"question_key": body.question_key, "correct": correct, "counted": counted, "day": today, "mistake_id": mistake_id}]
    start = progress.get("round_start")
    if start is None:                                                                   # practised before rounds: this answer begins one
        start = len(before)
    was_mastered = bool(progress.get("mastered_at"))
    mastered_now = not was_mastered and is_mastered(last_counted(rows))
    rnd = current_round(bank.practice_keys(skill_id), rows, start)
    following = next_in_round(rnd["left"], body.question_key)                           # None when the round is done: no question comes back
    changes = {"current_key": following, "current_helped": False, "round_start": start}
    if not progress.get("started_at"):
        changes["started_at"] = now                                                    # a first answer moves a skill out of "not started"
    if mastered_now:
        changes["mastered_at"] = now
    progress = store.save_progress(uid, skill_id, **changes)                           # one write, with everything this answer changed
    if review:
        review.result()

    mistake = graded["mistake"]
    if mistake and mistake["back"]:
        back = bank.skill(mistake["back"])
        mistake = {**mistake, "back_name": back["name"] if back else None}
    daily = dict(here.daily_correct(uid))
    if correct:
        daily[today] = daily.get(today, 0) + 1
    today_now = today_progress(daily, today)
    return {
        "comet": correct and _comet_due(request, uid, today_now, here.reward_state(uid)),
        "correct": correct, "mistake": mistake,
        "state": skill_state(progress), "mastered_now": mastered_now,
        "correct_in_row": _run(rows), "round": _round_view(request, skill_id, rows, start),
        "next_question": bank.practice_question(skill_id, following) if following else None,
        "today": today_now,
    }


@router.post("/skills/{skill_id}/round")
def new_round(skill_id: str, request: Request, user: dict = Depends(learner)) -> dict:
    """"סבב חדש": after a finished round, all the skill's practice questions again in a new order. Before the round is done it changes nothing."""
    bank, store, here = request.app.state.bank, request.app.state.store, reads.of(request)
    _skill(request, skill_id, user)
    uid = user["id"]
    here.prefetch(("get_progress", uid, skill_id), ("answers_of", uid, skill_id))
    keys, rows, progress = bank.practice_keys(skill_id), here.answers_of(uid, skill_id), here.get_progress(uid, skill_id)
    if keys and current_round(keys, rows, progress.get("round_start") if progress else None)["done"]:
        store.save_progress(uid, skill_id, round_start=len(rows), current_key=next_in_round(keys), current_helped=False)
    return {"ok": True}


def _comet_due(request: Request, user_id: str, today_now: dict, state: dict | None) -> bool:
    """After a right answer: does a comet cross? The day is stored at once, so a reload cannot bring a second one. The caught comets are
    read only when one could really be due (the first goal of all, or a lucky roll on a day without one)."""
    store, today = request.app.state.store, clock.school_day()
    roll_of = getattr(request.app.state, "comet_roll", None)
    roll = roll_of() if roll_of else None
    reached_now = today_now["done"] == DAILY_GOAL                 # this answer was the fifth right one of the day
    if comets.surely_not(state, today, reached_now, roll):
        return False
    if not comets.due(state, reads.of(request).comets_of(user_id), today, reached_now, roll if roll is not None else 0.0):
        return False
    store.save_reward_state(user_id, last_comet_day=today)
    return True


def lesson_rows(request: Request, user: dict, subject: str = "math") -> tuple[list[dict], list[str], dict]:
    """The student's lessons with their skills' states, whether each is completed (all skills mastered or its quiz passed) and behind the curriculum,
    and its quiz state. Shared by the path and the home. Returns (lessons, the skills in the bank's order, the skill states)."""
    store, here, uid = request.app.state.store, reads.of(request), user["id"]
    here.prefetch(("progress_of", uid), ("last_answered", uid), ("attempts_of", uid, "quiz"), ("attempts_of", uid, rounds.KIND), ("curriculum",))
    states = {p["skill_id"]: skill_state(p) for p in here.progress_of(uid)}
    round_facts = rounds.facts(here.attempts_of(uid, rounds.KIND))
    last, today = here.last_answered(uid), clock.school_day()
    quizzes_facts = quiz.facts(store, request.app.state.bank, uid, clock.now(), here)
    shown, dates = visible_lesson_ids(request, user), here.curriculum()
    joined = joined_on(request, user)
    lessons, order = [], []
    for lesson in request.app.state.bank.lessons_with_skills():
        if (shown is not None and lesson["id"] not in shown) or lesson["subject_id"] != subject:
            continue
        skills = [{"id": s["id"], "name": s["name"], "short": s["short"], "state": states.get(s["id"], "not_started"),
                   "faded": is_faded(states.get(s["id"], "not_started"), last.get(s["id"]), today)}
                  for s in lesson["skills"]]
        order += [s["id"] for s in skills]
        mastered = sum(1 for s in skills if s["state"] == MASTERED)
        fact = quizzes_facts.get(lesson["id"], {})
        passed = bool(fact.get("passed"))
        completed = passed or (bool(skills) and mastered == len(skills))
        due = dates.get(lesson["id"])
        catch_up = bool(due and joined and due < joined)              # dated before the student joined mid-year: offered, never behind
        lessons.append({"id": lesson["id"], "name": lesson["name"], "skills": skills, "mastered": mastered,
                        "completed": completed, "passed": passed, "due_date": due.isoformat() if due else None,
                        "behind": bool(due and due < today and not completed and not catch_up), "catch_up": catch_up,
                        "stars": rounds.stars([sk["state"] for sk in skills], round_facts.get(lesson["id"], {}).get("best")),
                        "round_open": bool(round_facts.get(lesson["id"], {}).get("open")),
                        "quiz": {"best": fact.get("best"), "open": bool(fact.get("open")), "due_at": fact["open"]["due_at"].isoformat() if fact.get("open") and fact["open"]["due_at"] else None}})
    return lessons, order, states


def when_due(rows: list[dict], today) -> str | None:
    """Mark each lesson by its date in the curriculum: "past" (its date has gone by), "current" (the first lesson whose date is today or
    later) or "later" (after it, or with no date). With no dated lesson every mark is None. Returns the current lesson's id, if any."""
    dated = [r for r in rows if r["due_date"]]
    if not dated:
        for r in rows:
            r["when"] = None
        return None
    coming = sorted((r for r in dated if r["due_date"] >= today.isoformat()), key=lambda r: (r["due_date"], r["number"]))
    current = coming[0]["id"] if coming else None
    for r in rows:
        r["when"] = "current" if r["id"] == current else "past" if r["due_date"] and r["due_date"] < today.isoformat() else "later"
    return current


def lesson_map(request: Request, user: dict, subject: str = "math") -> dict:
    """The home's map: every lesson with its stars, the next lesson to play, the stars collected and the daily goal with the streak.
    The next lesson: the one with an open round, else the earliest behind the curriculum, else the first with fewer than three stars."""
    here, uid, today = reads.of(request), user["id"], clock.school_day()
    lessons, _, _ = lesson_rows(request, user, subject)
    playable = [l for l in lessons if l["skills"]]
    rows = [{"id": l["id"], "name": l["name"], "number": i + 1, "stars": l["stars"], "mastered": l["mastered"], "total": len(l["skills"]),
             "completed": l["completed"], "behind": l["behind"], "catch_up": l["catch_up"], "due_date": l["due_date"], "round_open": l["round_open"]}
            for i, l in enumerate(playable)]
    behind = sorted((r for r in rows if r["behind"]), key=lambda r: (r["due_date"], r["number"]))
    nxt = (next((r for r in rows if r["round_open"]), None) or (behind[0] if behind else None)        # the current material before catch-ups
           or next((r for r in rows if r["stars"] < 3 and not r["catch_up"]), None) or next((r for r in rows if r["stars"] < 3), None))
    current = when_due(rows, today)
    daily = here.daily_correct(uid)
    return {"lessons": rows, "next": nxt["id"] if nxt else None, "current": current, "stars": sum(r["stars"] for r in rows), "max_stars": 3 * len(rows),
            "perfect": sum(1 for r in rows if r["stars"] == 3), "today": today_progress(daily, today), "streak": streak(daily, today)}


def today_skill(request: Request, user: dict, subject: str, the_map: dict) -> dict | None:
    """Home's one button: a skill of the path in the lesson due now (the curriculum's current lesson; without dates, the next lesson):
    one in learning, else one not started, else one fading. None when that lesson has nothing to do (home then takes the path's next)."""
    lessons, _, _ = lesson_rows(request, user, subject)
    by_id = {l["id"]: l for l in lessons if l["skills"]}
    for lesson_id in dict.fromkeys((the_map.get("current"), the_map.get("next"))):
        lesson = by_id.get(lesson_id)
        if lesson is None:
            continue
        skill = (next((k for k in lesson["skills"] if k["state"] == "learning"), None)
                 or next((k for k in lesson["skills"] if k["state"] == "not_started"), None)
                 or next((k for k in lesson["skills"] if k["faded"]), None))
        if skill:
            return {"id": skill["id"], "name": skill["name"], "short": skill["short"], "state": skill["state"],
                    "lesson": {"id": lesson["id"], "name": lesson["name"], "due_date": lesson.get("due_date"),
                               "current": lesson["id"] == the_map.get("current")},
                    "mastered": lesson["mastered"], "total": len(lesson["skills"])}
    return None


def catch_ups(request: Request, user: dict, subject: str = "math") -> dict | None:
    """A student who joined mid-year: the lessons dated before they joined, how many are done, and the earliest one not completed (the
    one to offer, one at a time). None for everyone else."""
    lessons, _, _ = lesson_rows(request, user, subject)
    mine = [l for l in lessons if l["catch_up"] and l["skills"]]
    if not mine:
        return None
    left = sorted((l for l in mine if not l["completed"]), key=lambda l: (l["due_date"], l["id"]))
    return {"done": len(mine) - len(left), "total": len(mine), "joined": joined_on(request, user).isoformat(),
            "next": {"id": left[0]["id"], "name": left[0]["name"]} if left else None}


def behind_lessons(request: Request, user: dict, subject: str = "math") -> list[dict]:
    """The lessons behind the curriculum for the home, the earliest date first: each with its quiz (the best grade so far and what passes it)."""
    lessons, _, _ = lesson_rows(request, user, subject)
    rows = []
    for l in lessons:
        if not l["behind"]:
            continue
        rows.append({"id": l["id"], "name": l["name"], "due_date": l["due_date"],
                     "quiz": {"best": l["quiz"]["best"], "open": l["quiz"]["open"], "pass_right": attempts.PASS_RIGHT, "size": attempts.QUIZ_SIZE}})
    return sorted(rows, key=lambda r: (r["due_date"], r["id"]))


def subject_param(request: Request, user: dict, subject: str) -> str:
    """The subject a student screen is about: one the student studies (any subject for a teacher or a developer), else 404."""
    known = [s["id"] for s in request.app.state.bank.subjects]
    mine = studied_subjects(request, user)
    if subject not in known or (mine is not None and subject not in mine):
        raise HTTPException(404, "המקצוע לא נמצא")
    return subject


def upcoming_tests(request: Request, user: dict, subject: str, class_ids: list[int]) -> list[dict]:
    """The student's coming tests of the subject, nearest first: the date, the days left and the lessons, for a link to each test's page
    (home shows only a test two weeks away or closer)."""
    today = clock.school_day()
    names = {l["id"]: l["name"] for l in request.app.state.bank.lessons}
    tests = [t for t in reads.of(request).tests_of_classes(class_ids, False, user["id"]) if t["date"] >= today and t.get("subject_id", "math") == subject]
    return [{"id": t["id"], "date": t["date"].isoformat(), "days_left": (t["date"] - today).days,
             "lessons": [names.get(l, l) for l in t.get("lessons") or []]} for t in sorted(tests, key=lambda t: (t["date"], t["id"]))]


@router.get("/path")
def path(request: Request, user: dict = Depends(learner), subject: str = Query("math", max_length=40)) -> dict:
    here, uid = reads.of(request), user["id"]
    subject = subject_param(request, user, subject)
    class_ids = [c["id"] for c in my_classes(request, user)]
    here.prefetch(("progress_of", uid), ("last_answered", uid), ("daily_correct", uid), ("recent_skills", uid, RECENT), ("attempts_of", uid, "quiz"),
                  ("attempts_of", uid, rounds.KIND), ("curriculum",), ("tests_of_classes", class_ids, False, uid))
    lessons, order, states = lesson_rows(request, user, subject)
    today = clock.school_day()
    daily = here.daily_correct(uid)
    return {"lessons": lessons, "behind": sum(1 for l in lessons if l["behind"]), "next": next_skill(order, states, here.recent_skills(uid, RECENT)),
            "today": today_progress(daily, today), "streak": streak(daily, today),
            "map": lesson_map(request, user, subject), "catch_up": catch_ups(request, user, subject),   # the lessons' rounds (moved from home)
            "behind_lessons": behind_lessons(request, user, subject),                                     # and completing the lessons left
            "tests": upcoming_tests(request, user, subject, class_ids)}                                   # a link to each test, the far ones too


@router.get("/my-subjects")
def my_subjects(request: Request, user: dict = Depends(learner)) -> list[dict]:
    """The cards of the first screen: each subject the student's classes study (every subject with lessons for a teacher or a
    developer), in order with math first, with its skills mastered of all its skills in the student's lessons."""
    bank, here, uid = request.app.state.bank, reads.of(request), user["id"]
    mine, shown = studied_subjects(request, user), visible_lesson_ids(request, user)
    mastered = {p["skill_id"] for p in here.progress_of(uid) if skill_state(p) == MASTERED}
    cards = []
    for subject in bank.subjects:
        lessons = [l for l in bank.lessons_with_skills() if l["subject_id"] == subject["id"] and (shown is None or l["id"] in shown)]
        if (mine is not None and subject["id"] not in mine) or (mine is None and not lessons):
            continue
        skills = [s["id"] for l in lessons for s in l["skills"]]
        cards.append({**subject, "total": len(skills), "mastered": sum(1 for s in skills if s in mastered)})
    return cards


@router.get("/collection")
def collection(request: Request, user: dict = Depends(learner), subject: str = Query("math", max_length=40)) -> dict:
    bank, here, uid = request.app.state.bank, reads.of(request), user["id"]
    subject = subject_param(request, user, subject)
    here.prefetch(("progress_of", uid), ("last_answered", uid))
    mastered_at = {p["skill_id"]: p["mastered_at"] for p in here.progress_of(uid) if p.get("mastered_at")}
    names = {lesson["id"]: lesson["name"] for lesson in bank.lessons}
    last, today = here.last_answered(uid), clock.school_day()
    skills = [{"id": s["id"], "name": s["name"], "lesson_id": s["unit"], "lesson_name": names[s["unit"]],
               "mastered_at": mastered_at[s["id"]], "faded": is_faded(MASTERED, last.get(s["id"]), today)}
              for s in bank.skills if s["id"] in mastered_at and bank.subject_of_skill(s["id"]) == subject]
    lessons = []
    for lesson in bank.lessons_of_subject(subject):
        ids = [s["id"] for s in bank.skills if s["unit"] == lesson["id"]]
        if ids and all(i in mastered_at for i in ids):
            lessons.append({"id": lesson["id"], "name": lesson["name"], "skills": len(ids)})
    return {"skills": skills, "lessons": lessons}


@router.get("/comets")
def comet_list(request: Request, user: dict = Depends(learner)) -> dict:
    """The twelve comets: the ones the student caught come with their symbol, name and fact; the others only their place."""
    caught = request.app.state.store.comets_of(user["id"])
    return {"comets": [{**c, "caught": True} if c["id"] in caught else {"id": c["id"], "caught": False} for c in comets.COMETS],
            "caught": len(caught), "total": len(comets.COMETS)}


@router.post("/comets/catch")
def comet_catch(request: Request, user: dict = Depends(learner)) -> dict:
    """Catch the comet that crossed today: one catch per crossing, a comet the student does not have, picked by the server."""
    store, today = request.app.state.store, clock.school_day()
    state = store.reward_state(user["id"]) or {}
    if state.get("last_comet_day") != today or state.get("last_catch_day") == today:
        raise HTTPException(409, "אין שביט לתפוס")
    roll = getattr(request.app.state, "comet_roll", None)
    comet = comets.pick(store.comets_of(user["id"]), roll() if roll else None)
    if comet is None:
        raise HTTPException(409, "אין שביט לתפוס")
    store.add_comet(user["id"], comet["id"])
    store.save_reward_state(user["id"], last_catch_day=today)
    return {"comet": comet}
