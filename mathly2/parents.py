"""Parents (הורים): a parent follows one student's progress and investment, read only.

The student's teacher links a parent's email to the student (in the student's card); from the parent's next sign-in (a Google account
with that email) they have the parent role and a screen with their child's card: the same card the teacher sees (investment, the last
7 days, readiness for the nearest test, the tests handed in, the lessons), for each class the child is in. A parent sees nothing of
any other student, and cannot practise or change anything.

    GET    /api/parent/children                                  the parent's children, each with a card per class
    GET    /api/classes/{id}/parents?student=                    the teacher: the student's parents
    POST   /api/classes/{id}/parents  {student, email}           the teacher: link a parent
    DELETE /api/classes/{id}/parents?student=&parent=            the teacher: unlink one
(Not under /students/{email}: classes.py removes a student from the class at DELETE /students/{email:path}.)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .access import need
from .auth import EMAIL
from .realtests import _my_class

router = APIRouter()
MAX_PARENTS = 4          # parents a student may have


class ParentBody(BaseModel):
    student: str = Field(max_length=254)
    email: str = Field(max_length=254)


@router.get("/api/parent/children")
def children(request: Request, user: dict = Depends(need("child.view"))) -> dict:
    """Each child linked to this parent, with their card in each of their classes (progress.student_cards for that student only)."""
    from .progress import student_cards
    store, out = request.app.state.store, []
    for email in store.children_of(user["email"]):
        classes = []
        for klass in store.classes_of_student(email):
            row = store.get_class(klass["id"])
            if row is None:
                continue
            data = student_cards(request, row, only=email)
            if data["students"]:
                classes.append({"class": data["class"], "test": data["test"], "lessons": data["lessons"], "card": data["students"][0]})
        out.append({"email": email, "classes": classes})
    return {"children": out}


def _student(request: Request, user: dict, class_id: int, email: str) -> str:
    """The student `email` in a class the caller teaches (404 otherwise)."""
    klass = _my_class(request, user, class_id)
    email = email.strip().lower()
    if not any(m["email"] == email for m in request.app.state.store.members(klass["id"])):
        raise HTTPException(404, "התלמיד/ה לא בכיתה")
    return email


def _shown(request: Request, student: str) -> dict:
    return {"parents": [{"email": r["parent_email"], "added_at": str(r["added_at"])} for r in request.app.state.store.parents_of(student)]}


@router.get("/api/classes/{class_id}/parents")
def parents(class_id: int, request: Request, student: str = Query(max_length=254), user: dict = Depends(need("class.teach"))) -> dict:
    return _shown(request, _student(request, user, class_id, student))


@router.post("/api/classes/{class_id}/parents", status_code=201)
def add_parent(class_id: int, body: ParentBody, request: Request, user: dict = Depends(need("class.teach"))) -> dict:
    student = _student(request, user, class_id, body.student)
    parent = body.email.strip().lower()
    if not EMAIL.match(parent):
        raise HTTPException(422, "כתובת המייל לא תקינה")
    if parent == student:
        raise HTTPException(422, "זו הכתובת של התלמיד/ה עצמו/ה")
    store = request.app.state.store
    have = [r["parent_email"] for r in store.parents_of(student)]
    if parent not in have and len(have) >= MAX_PARENTS:
        raise HTTPException(422, f"אפשר עד {MAX_PARENTS} הורים לתלמיד/ה")
    store.add_parent(student, parent, user["email"])
    request.app.state.roles.forget(parent)
    return _shown(request, student)


@router.delete("/api/classes/{class_id}/parents")
def remove_parent(class_id: int, request: Request, student: str = Query(max_length=254), parent: str = Query(max_length=254),
                  user: dict = Depends(need("class.teach"))) -> dict:
    student = _student(request, user, class_id, student)
    parent = parent.strip().lower()
    if not request.app.state.store.remove_parent(student, parent):
        raise HTTPException(404, "ההורה לא נמצא/ה")
    request.app.state.roles.forget(parent)
    return _shown(request, student)
