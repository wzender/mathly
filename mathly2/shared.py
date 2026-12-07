"""Shared to Mathly (שיתוף): a student whose teacher writes in WhatsApp shares the message, or its photo, from Android's share sheet
(the manifest's share_target; the service worker keeps what was shared and opens #/share). The AI reads it: is it a test, on what
day, on which of the class's lessons. The student checks that and adds the test for themselves, a personal test (m2_tests.owner_id):
their home counts down to it and estimates its grade as for a test their Mathly teacher sets, and nobody else sees it.

A photo of a question goes to the photographed question (photoq.py) instead, from the page itself. Nothing here sends a name or an
email to the AI: the message, its photo, today's date and the lessons' names only."""
from __future__ import annotations

import logging
from datetime import date as Day
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from . import ai, clock
from .access import learner, my_classes

log = logging.getLogger("mathly2.shared")
router = APIRouter(prefix="/api")

READS_A_DAY = 10            # AI readings of shared messages, a student a day
PERSONAL_MAX = 6            # personal tests not yet past, a student
FAR = 200                   # a test more than this many days away is a mistake in the date


class ReadBody(BaseModel):
    text: str = Field(default="", max_length=4000)
    picture_id: str | None = Field(default=None, max_length=60)
    subject: str = Field(default="math", max_length=40)


class PersonalTest(BaseModel):
    date: Day
    lessons: list[str] = Field(min_length=1, max_length=60)
    note: str = Field(default="", max_length=500)
    subject: str = Field(default="math", max_length=40)


def _class_for(request: Request, user: dict, subject: str) -> dict:
    """The student's class that studies this subject: a personal test belongs to it (its lessons, its subject)."""
    klass = next((c for c in my_classes(request, user) if subject in (c.get("subjects") or ["math"])), None)
    if klass is None:
        raise HTTPException(409, "כדי להוסיף מבחן צריך להיות בכיתה שלומדת את המקצוע")
    return klass


def lessons_for(request: Request, klass: dict, subject: str) -> list[dict]:
    """The lessons a personal test can cover: the class's lessons of the subject, else every lesson of the subject."""
    of_subject = [l for l in request.app.state.bank.lessons if l.get("subject_id", "math") == subject]
    in_class = [l for l in of_subject if l["id"] in set(klass.get("lessons") or [])]
    return [{"id": l["id"], "name": l["name"]} for l in (in_class or of_subject)]


def _picture_bytes(request: Request, user: dict, picture_id: str | None) -> bytes | None:
    if not picture_id:
        return None
    picture = request.app.state.store.get_picture(picture_id)
    if picture is None or picture["owner_id"] != user["id"] or picture["deleted_at"]:
        raise HTTPException(404, "התמונה לא נמצאה")
    return request.app.state.pictures.get(picture["path"])


def _reads_today(store, user_id: str) -> int:
    since = clock.now() - timedelta(days=1)
    try:
        return store.ai_usage_count(user_id, "notice", since)
    except Exception:                                       # no count (the table refused): no limit this time
        return 0


@router.post("/shared/read")
def read_shared(body: ReadBody, request: Request, user: dict = Depends(learner)) -> dict:
    """What a shared message says about a test: {"is_test", "date" (or null), "lessons": [{id, name}], "note", "choices": [{id, name}]}.
    Without the AI (or when it fails) the student fills the same form by hand: "read": false."""
    from .skills import subject_param
    subject = subject_param(request, user, body.subject)
    klass = _class_for(request, user, subject)
    choices = lessons_for(request, klass, subject)
    today = clock.school_day()
    empty = {"read": False, "is_test": False, "date": None, "lessons": [], "note": "", "choices": choices}
    if not body.text.strip() and not body.picture_id:
        raise HTTPException(422, "לא הגיע טקסט או תמונה")
    image = _picture_bytes(request, user, body.picture_id)
    store = request.app.state.store
    if _reads_today(store, user["id"]) >= READS_A_DAY:
        return {**empty, "reason": "קראנו היום כבר הרבה הודעות. אפשר למלא את הפרטים בעצמכם."}
    try:
        got = request.app.state.ai.read_notice(body.text, image, today.isoformat(), choices)
    except ai.AIFailure as exc:
        log.info("reading a shared message failed: %s", exc)
        return {**empty, "reason": "לא הצלחנו לקרוא את ההודעה הפעם. אפשר למלא את הפרטים בעצמכם."}
    if got.get("usage"):
        try:
            store.add_ai_usage(ai.usage_row(got["usage"], "notice", None, user["id"]))
        except Exception:                                   # the count is a nicety: never lose the reading for it
            log.warning("could not record a notice's AI usage", exc_info=True)
    try:
        day = Day.fromisoformat(got.get("date") or "")
        day = day if today <= day <= today + timedelta(days=FAR) else None
    except ValueError:
        day = None
    names = {c["id"]: c["name"] for c in choices}
    lessons = [{"id": i, "name": names[i]} for i in dict.fromkeys(got.get("lessons") or []) if i in names]
    return {"read": True, "is_test": bool(got.get("is_test")), "date": day.isoformat() if day else None, "lessons": lessons,
            "note": (got.get("note") or "").strip()[:500], "choices": choices}


@router.post("/my-tests", status_code=201)
def add_personal_test(body: PersonalTest, request: Request, user: dict = Depends(learner)) -> dict:
    """A test the student adds for themselves (from the teacher's message): only they see it."""
    from .skills import subject_param
    subject = subject_param(request, user, body.subject)
    klass = _class_for(request, user, subject)
    today = clock.school_day()
    if not today <= body.date <= today + timedelta(days=FAR):
        raise HTTPException(422, "התאריך צריך להיות מהיום והלאה")
    known = {l["id"] for l in lessons_for(request, klass, subject)}
    lessons = [i for i in dict.fromkeys(body.lessons) if i in known]
    if not lessons:
        raise HTTPException(422, "בחרו לפחות נושא אחד של המבחן")
    store = request.app.state.store
    mine = [t for t in store.tests_of_classes([klass["id"]], False, user["id"]) if t.get("owner_id") == user["id"] and t["date"] >= today]
    if len(mine) >= PERSONAL_MAX:
        raise HTTPException(429, f"אפשר עד {PERSONAL_MAX} מבחנים שהוספתם בעצמכם. מחקו מבחן שכבר לא רלוונטי.")
    test = store.create_test(klass["id"], body.date, lessons, user["email"], note=body.note.strip(), subject_id=subject, owner_id=user["id"])
    return {"id": test["id"], "date": test["date"].isoformat(), "lessons": lessons}


@router.delete("/my-tests/{test_id}", status_code=204)
def remove_personal_test(test_id: int, request: Request, user: dict = Depends(learner)) -> None:
    store = request.app.state.store
    test = store.get_test(test_id)
    if test is None or test["removed_at"] or test.get("owner_id") != user["id"]:
        raise HTTPException(404, "המבחן לא נמצא")
    store.remove_test(test_id)
