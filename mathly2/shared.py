"""Shared to Mathly (שיתוף): what the teacher sent in WhatsApp (worksheets, homework, a test's material, a test's announcement), shared from
Android's share sheet (the manifest's share_target; the service worker keeps it and opens #/share) or pasted on that page.

1. The pages are uploaded (POST /shared/files: photos, or a PDF rendered to pages), stored as the student's pictures (kind "page").
2. The AI reads the message and its pages (POST /shared/read; boardreview.read_shared, or without Gemini the Anthropic notice reader with
   no exercises): what it is (test, material, homework, other), its day, title, the class's lessons, and every exercise with its answer and
   steps. The reading is kept on the server as a draft m2_shared row: the browser gets the exercises' wording only.
3. The student checks it and saves (POST /shared/{id}/save):
   - homework: a task on "הגשות" with its due day; each exercise becomes a photographed question (photoq.py) solved on the board and graded.
   - a test or its material: a personal test (m2_tests.owner_id, only the student sees it; their home counts down to it and estimates its
     grade), with the pages and the sample exercises kept on the test's card.
The exercises made from a share are not photographs of one question: they do not count in photoq's daily limit and do not go to the teacher's
bank. Nothing here sends a name or an email to the AI: the message, its pages, today's date and the names of lessons and skills only."""
from __future__ import annotations

import logging
from datetime import date as Day
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from . import ai, clock, pictures
from .access import learner, my_classes
from .mathtext import tidy
from .pictures import PictureError

log = logging.getLogger("mathly2.shared")
router = APIRouter(prefix="/api")

READS_A_DAY = 10            # AI readings of shared messages, a student a day
PERSONAL_MAX = 6            # personal tests not yet past, a student
FAR = 200                   # a day more than this many days away is a mistake in the date
MAX_PAGES = 10              # pages a share can have (photos, or a PDF's pages)
MAX_EXERCISES = 30
_reads: dict[tuple[str, str], int] = {}     # (user, day) -> readings: a process count is enough for a daily courtesy limit


class ReadBody(BaseModel):
    text: str = Field(default="", max_length=4000)
    pictures: list[str] = Field(default_factory=list, max_length=MAX_PAGES)
    picture_id: str | None = Field(default=None, max_length=60)      # the first version's single photo
    subject: str = Field(default="math", max_length=40)


class SaveBody(BaseModel):
    kind: Literal["test", "material", "homework"]
    title: str = Field(default="", max_length=120)
    date: Day | None = None
    lessons: list[str] = Field(default_factory=list, max_length=60)
    note: str = Field(default="", max_length=500)


class PersonalTest(BaseModel):
    date: Day
    lessons: list[str] = Field(min_length=1, max_length=60)
    note: str = Field(default="", max_length=500)
    subject: str = Field(default="math", max_length=40)


# ---- the student's class, its lessons and skills ----

def _class_for(request: Request, user: dict, subject: str) -> dict:
    """The student's class that studies this subject: a personal test belongs to it (its lessons, its subject)."""
    klass = next((c for c in my_classes(request, user) if subject in (c.get("subjects") or ["math"])), None)
    if klass is None:
        raise HTTPException(409, "כדי להוסיף מהודעה של המורה צריך להיות בכיתה שלומדת את המקצוע")
    return klass


def lessons_for(request: Request, klass: dict, subject: str) -> list[dict]:
    """The lessons a share can be about: the class's lessons of the subject, else every lesson of the subject."""
    of_subject = [l for l in request.app.state.bank.lessons if l.get("subject_id", "math") == subject]
    in_class = [l for l in of_subject if l["id"] in set(klass.get("lessons") or [])]
    return [{"id": l["id"], "name": l["name"]} for l in (in_class or of_subject)]


def _subject(request: Request, user: dict, subject: str) -> str:
    from .skills import subject_param
    return subject_param(request, user, subject)


def _page_bytes(request: Request, user: dict, ids: list[str]) -> list[bytes]:
    store, out = request.app.state.store, []
    for pid in ids:
        picture = store.get_picture(pid)
        if picture is None or picture["owner_id"] != user["id"] or picture["deleted_at"]:
            raise HTTPException(404, "התמונה לא נמצאה")
        out.append(request.app.state.pictures.get(picture["path"]))
    return out


# ---- 1. the pages ----

@router.post("/shared/files", status_code=201)
async def upload_files(request: Request, user: dict = Depends(learner)) -> dict:
    """One shared file (raw bytes; the Content-Type says which): a photo is one page, a PDF one page per page. -> {"pictures": [ids]}."""
    kind = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
    declared = request.headers.get("content-length")
    limit = pictures.MAX_PDF if kind == "application/pdf" else pictures.MAX_IMAGE
    if declared and declared.isdigit() and int(declared) > limit + 1024:
        raise HTTPException(413, "הקובץ גדול מדי")
    data = await request.body()

    def work() -> list[str]:
        pages = pictures.render_pdf(data)[:MAX_PAGES] if kind == "application/pdf" else [pictures.clean_image(data, kind)]
        store, backend = request.app.state.store, request.app.state.pictures
        return [pictures.store_picture(store, backend, user["id"], "page", page)["id"] for page in pages]
    try:
        ids = await run_in_threadpool(work)
    except PictureError as exc:
        words = {"pdf_too_many_pages": "בקובץ יותר מדי עמודים", "image_too_large": "התמונה גדולה מדי", "pdf_too_large": "הקובץ גדול מדי",
                 "unsupported_image": "אפשר לשתף תמונות או PDF"}
        raise HTTPException(exc.status, words.get(exc.code, "לא הצלחנו לקרוא את הקובץ")) from exc
    return {"pictures": ids}


# ---- 2. the reading ----

def _day(value: str | None, today: Day) -> Day | None:
    try:
        day = Day.fromisoformat(value or "")
    except ValueError:
        return None
    return day if today <= day <= today + timedelta(days=FAR) else None


def _exercise(x: dict, skill_ids: set[str], pages: int) -> dict | None:
    question = tidy(str(x.get("question") or "")).strip()
    if not question:
        return None
    page = int(x.get("page") or 0)
    return {"question": question[:4000], "answer": tidy(str(x.get("answer") or ""))[:1000], "steps": [tidy(str(s))[:400] for s in (x.get("steps") or [])][:12],
            "proof": bool(x.get("proof")), "skill": x.get("skill") if x.get("skill") in skill_ids else None,
            "page": page if 1 <= page <= pages else 0}


def draft_view(request: Request, row: dict, choices: list[dict], extra: dict | None = None) -> dict:
    """A draft as the browser sees it: never an exercise's answer or steps."""
    names = {c["id"]: c["name"] for c in choices}
    return {"id": row["id"], "kind": row["kind"], "title": row["title"], "date": row["due_date"].isoformat() if row["due_date"] else None,
            "lessons": [{"id": i, "name": names[i]} for i in (extra or {}).get("lessons", []) if i in names], "note": row["note"],
            "exercises": [{"n": n, "question": x["question"], "page": x["page"]} for n, x in enumerate(row["exercises"], 1)],
            "pictures": row["pictures"], "choices": choices, **{k: v for k, v in (extra or {}).items() if k != "lessons"}}


@router.post("/shared/read")
def read_shared(body: ReadBody, request: Request, user: dict = Depends(learner)) -> dict:
    """Read a shared message and its pages into a draft. Without the AI (or when it fails) the draft is empty and "read" is false: the
    student fills the same form by hand."""
    from .photoq import reviewer, subject_skills
    subject = _subject(request, user, body.subject)
    klass = _class_for(request, user, subject)
    choices = lessons_for(request, klass, subject)
    ids = list(dict.fromkeys(body.pictures + ([body.picture_id] if body.picture_id else [])))[:MAX_PAGES]
    if not body.text.strip() and not ids:
        raise HTTPException(422, "לא הגיע טקסט או תמונה")
    images = _page_bytes(request, user, ids)
    store, today = request.app.state.store, clock.school_day()
    row = store.create_shared(user["id"], clock.now(), subject_id=subject, text=body.text.strip(), pictures=ids)
    key = (user["id"], today.isoformat())
    if _reads.get(key, 0) >= READS_A_DAY:
        return draft_view(request, row, choices, {"read": False, "reason": "קראנו היום כבר הרבה הודעות. אפשר למלא את הפרטים בעצמכם."})
    _reads[key] = _reads.get(key, 0) + 1
    skills = subject_skills(request.app.state.bank, subject, {c["id"] for c in choices})
    subject_name = next((s["name"] for s in request.app.state.bank.subjects if s["id"] == subject), "")
    try:
        gemini = reviewer(request)
        if gemini is not None:
            got = gemini.read_shared(body.text, images, today.isoformat(), choices, skills, subject_name)
        else:                                               # the Anthropic notice reader: a test's day and lessons, no exercises
            got = request.app.state.ai.read_notice(body.text, images[0] if images else None, today.isoformat(), choices)
            got = {**got, "kind": "test" if got.get("is_test") else "other", "title": "", "exercises": []}
            if got.get("usage"):
                try:
                    store.add_ai_usage(ai.usage_row(got["usage"], "notice", None, user["id"]))
                except Exception:
                    log.warning("could not record a notice's AI usage", exc_info=True)
    except Exception as exc:                                # ai.AIFailure, boardreview.ReviewFailure, a network error
        log.info("reading a shared message failed: %s", getattr(exc, "reason", type(exc).__name__))
        return draft_view(request, row, choices, {"read": False, "reason": "לא הצלחנו לקרוא את ההודעה הפעם. אפשר למלא את הפרטים בעצמכם."})
    skill_ids = {s["id"] for s in skills}
    exercises = [e for e in (_exercise(x, skill_ids, len(ids)) for x in (got.get("exercises") or []) if isinstance(x, dict)) if e][:MAX_EXERCISES]
    kind = got.get("kind") if got.get("kind") in ("test", "material", "homework") else "other"
    if kind == "test" and (exercises or ids):
        kind = "material"
    row = store.save_shared(row["id"], kind=kind, title=str(got.get("title") or "").strip()[:120], note=str(got.get("note") or "").strip()[:500],
                            due_date=_day(got.get("date"), today), exercises=exercises)
    lessons = [i for i in dict.fromkeys(got.get("lessons") or []) if i in {c["id"] for c in choices}]
    return draft_view(request, row, choices, {"read": True, "lessons": lessons})


# ---- 3. saving: homework, or a test with its material ----

def _mine(request: Request, user: dict, shared_id: str) -> dict:
    row = request.app.state.store.get_shared(shared_id)
    if row is None or row["user_id"] != user["id"] or row["removed_at"]:
        raise HTTPException(404, "לא נמצא")
    return row


def _personal_test(request: Request, user: dict, klass: dict, subject: str, day: Day | None, lessons: list[str], note: str) -> dict:
    today = clock.school_day()
    if day is None or not today <= day <= today + timedelta(days=FAR):
        raise HTTPException(422, "התאריך צריך להיות מהיום והלאה")
    known = {l["id"] for l in lessons_for(request, klass, subject)}
    picked = [i for i in dict.fromkeys(lessons) if i in known]
    if not picked:
        raise HTTPException(422, "בחרו לפחות נושא אחד של המבחן")
    store = request.app.state.store
    mine = [t for t in store.tests_of_classes([klass["id"]], False, user["id"]) if t.get("owner_id") == user["id"] and t["date"] >= today]
    if len(mine) >= PERSONAL_MAX:
        raise HTTPException(429, f"אפשר עד {PERSONAL_MAX} מבחנים שהוספתם בעצמכם. מחקו מבחן שכבר לא רלוונטי.")
    return store.create_test(klass["id"], day, picked, user["email"], note=note.strip(), subject_id=subject, owner_id=user["id"])


def _questions(request: Request, user: dict, row: dict, klass: dict) -> list[str]:
    """Each exercise as a photographed question, already read: ready for the board. Its page is kept for the photo above it."""
    store, now = request.app.state.store, clock.now()
    made = []
    for x in row["exercises"]:
        page = row["pictures"][x["page"] - 1] if x.get("page") and x["page"] <= len(row["pictures"]) else None
        review = {**({"layout": "proof"} if x.get("proof") else {}), **({"page": page} if page else {}), "shared": row["id"]}
        q = store.create_photo_question(user["id"], now, class_id=klass["id"], subject_id=row["subject_id"], state="ready", question=x["question"],
                                        answer=x["answer"], steps=x["steps"], suggested_skill=x.get("skill"), skill_id=x.get("skill"), review=review)
        made.append(q["id"])
    return made


@router.post("/shared/{shared_id}/save")
def save_shared(shared_id: str, body: SaveBody, request: Request, user: dict = Depends(learner)) -> dict:
    row = _mine(request, user, shared_id)
    if row["state"] == "saved":
        raise HTTPException(409, "כבר נשמר")
    klass = _class_for(request, user, row["subject_id"])
    title, note = body.title.strip(), body.note.strip()
    test_id = None
    if body.kind in ("test", "material"):
        test = _personal_test(request, user, klass, row["subject_id"], body.date, body.lessons, note)
        test_id = test["id"]
        kind = "material" if row["exercises"] or row["pictures"] else "test"
        due = test["date"]
    else:
        today = clock.school_day()
        if body.date is not None and body.date < today:
            raise HTTPException(422, "תאריך ההגשה עבר")
        kind, due = "homework", body.date
        title = title or "שיעורי בית"
    questions = _questions(request, user, row, klass)
    saved = request.app.state.store.save_shared(row["id"], state="saved", kind=kind, title=title, note=note, due_date=due, test_id=test_id,
                                                questions=questions)
    return {"id": saved["id"], "kind": kind, "test_id": test_id}


# ---- what was saved: הגשות, a share's page, a test's card ----

def _progress(request: Request, row: dict) -> dict:
    store = request.app.state.store
    rows = [store.get_photo_question(q) for q in row["questions"]]
    done = [r for r in rows if r and r["state"] == "checked"]
    return {"exercises": len(rows), "done": len(done), "average": round(sum(r["grade"] or 0 for r in done) / len(done)) if done else None,
            "rows": rows}


def brief(request: Request, row: dict) -> dict:
    p = _progress(request, row)
    today = clock.school_day()
    return {"id": row["id"], "kind": row["kind"], "title": row["title"] or ("שיעורי בית" if row["kind"] == "homework" else "חומר למבחן"),
            "due_date": row["due_date"].isoformat() if row["due_date"] else None,
            "days_left": (row["due_date"] - today).days if row["due_date"] else None, "test_id": row["test_id"],
            "exercises": p["exercises"], "done": p["done"], "average": p["average"], "pages": len(row["pictures"])}


def detail(request: Request, row: dict) -> dict:
    p = _progress(request, row)
    return {**brief(request, row), "note": row["note"], "text": row["text"], "pictures": row["pictures"],
            "items": [{"n": n, "id": r["id"], "question": tidy(r["question"])[:300], "state": r["state"], "grade": r["grade"],
                       "page": (r.get("review") or {}).get("page")} for n, r in enumerate(p["rows"], 1) if r]}


def of_test(request: Request, user_id: str, test_id: int) -> list[dict]:
    """The material the student saved for this test (its card): [] before the m2_shared migration too."""
    try:
        return [detail(request, r) for r in request.app.state.store.shared_of(user_id) if r["test_id"] == test_id]
    except Exception:
        return []


@router.get("/shared")
def my_shared(request: Request, user: dict = Depends(learner)) -> list[dict]:
    """The homework the student saved, the nearest due day first (none last): for "הגשות"."""
    try:
        rows = request.app.state.store.shared_of(user["id"])
    except Exception:                                       # before the m2_shared migration: nothing yet
        return []
    homework = [brief(request, r) for r in rows if r["kind"] == "homework"]
    return sorted(homework, key=lambda r: (r["due_date"] is None, r["due_date"] or ""))


@router.get("/shared/{shared_id}")
def read_one(shared_id: str, request: Request, user: dict = Depends(learner)) -> dict:
    return detail(request, _mine(request, user, shared_id))


@router.delete("/shared/{shared_id}", status_code=204)
def remove_shared(shared_id: str, request: Request, user: dict = Depends(learner)) -> None:
    row = _mine(request, user, shared_id)
    request.app.state.store.save_shared(row["id"], removed_at=clock.now())


# ---- a personal test by hand (the first version's form) ----

@router.post("/my-tests", status_code=201)
def add_personal_test(body: PersonalTest, request: Request, user: dict = Depends(learner)) -> dict:
    """A test the student adds for themselves (from the teacher's message): only they see it."""
    subject = _subject(request, user, body.subject)
    test = _personal_test(request, user, _class_for(request, user, subject), subject, body.date, body.lessons, body.note)
    return {"id": test["id"], "date": test["date"].isoformat(), "lessons": test["lessons"]}


@router.delete("/my-tests/{test_id}", status_code=204)
def remove_personal_test(test_id: int, request: Request, user: dict = Depends(learner)) -> None:
    store = request.app.state.store
    test = store.get_test(test_id)
    if test is None or test["removed_at"] or test.get("owner_id") != user["id"]:
        raise HTTPException(404, "המבחן לא נמצא")
    store.remove_test(test_id)
    try:                                                    # its material goes with it
        for row in store.shared_of(user["id"]):
            if row["test_id"] == test_id:
                store.save_shared(row["id"], removed_at=clock.now())
    except Exception:
        log.warning("could not remove a removed test's material", exc_info=True)
