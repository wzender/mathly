"""Parents (parents.py): the teacher links a parent's email to a student; the parent sees that student's card only, read only."""
from mathly2.tests.test_assignments_api import KID, KID2, OTHER_TEACHER, OUTSIDER, TEACHER, auth, bank, uid, world  # noqa: F401

MOM = "mom@family.test"


def url(world, klass=None):
    return f"/api/classes/{(klass or world.a)['id']}/parents"


def add(world, parent=MOM, student=KID, who=TEACHER):
    return world.post(url(world), json={"student": student, "email": parent}, headers=auth(who))


def listed(world, student=KID, who=TEACHER):
    return world.get(url(world), params={"student": student}, headers=auth(who))


def remove(world, parent=MOM, student=KID):
    return world.delete(url(world), params={"student": student, "parent": parent}, headers=auth(TEACHER))


def me(world, who=MOM):
    return world.get("/api/me", headers=auth(who)).json()


def test_the_teacher_links_a_parent_who_then_has_the_parent_role_and_sees_only_their_child(world):
    assert listed(world).json() == {"parents": []}
    got = add(world, " Mom@Family.test ")
    assert got.status_code == 201 and [p["email"] for p in got.json()["parents"]] == [MOM]
    assert "parent" in me(world)["roles"] and "student" not in me(world)["roles"]
    data = world.get("/api/parent/children", headers=auth(MOM)).json()
    [child] = data["children"]
    assert child["email"] == KID and [k["class"]["name"] for k in child["classes"]] == ["A"]
    card = child["classes"][0]["card"]
    assert card["email"] == KID and {"investment", "week", "lessons", "tests", "test"} <= set(card)
    assert KID2 not in str(data)                                                                # nobody else in the class


def test_a_parent_cannot_practise_or_teach_and_someone_else_has_no_children_screen(world):
    add(world)
    assert world.get("/api/home", headers=auth(MOM)).status_code == 403
    assert world.get(f"/api/classes/{world.a['id']}/students", headers=auth(MOM)).status_code == 403
    assert world.get("/api/parent/children", headers=auth(KID2)).status_code == 403


def test_only_the_students_teacher_links_and_only_a_student_of_their_class(world):
    assert add(world, who=OTHER_TEACHER).status_code == 404       # not their class
    assert add(world, student=OUTSIDER).status_code == 404   # not in the class
    assert add(world, who=KID2).status_code == 403
    assert add(world, "not-an-email").status_code == 422
    assert add(world, KID).status_code == 422             # the student themself


def test_removing_the_link_takes_the_role_and_the_child_away(world):
    add(world)
    add(world, "dad@family.test")
    add(world)                                      # twice: once
    assert sorted(p["email"] for p in listed(world).json()["parents"]) == ["dad@family.test", MOM]
    got = remove(world)
    assert [p["email"] for p in got.json()["parents"]] == ["dad@family.test"]
    assert "parent" not in me(world)["roles"] and world.get("/api/parent/children", headers=auth(MOM)).status_code == 403
    assert remove(world).status_code == 404
    assert KID in [m["email"] for m in world.store.members(world.a["id"])]                               # the student stays in the class


def test_a_child_with_two_classes_has_a_card_in_each_and_a_parent_of_two_sees_both(world):
    world.store.add_member(world.b["id"], KID)
    add(world)
    add(world, student=KID2)
    kids = world.get("/api/parent/children", headers=auth(MOM)).json()["children"]
    assert [c["email"] for c in kids] == sorted([KID, KID2])
    mine = next(c for c in kids if c["email"] == KID)
    assert sorted(k["class"]["name"] for k in mine["classes"]) == ["A", "B"]
