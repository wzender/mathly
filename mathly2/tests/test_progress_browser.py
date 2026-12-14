"""The teacher's progress tab (add-class-progress-views 2.1), in a real browser."""
from datetime import timedelta

import pytest

playwright = pytest.importorskip("playwright.sync_api")

from mathly2 import clock
from mathly2.tests.serve import offline_formulas, running
from mathly2.tests.test_written_browser import DESKTOP, KID, KID2, PHONE, TEACHER, bank, browser, day, uid, world  # noqa: F401

STAMP = "2026-10-05T10:00:00+00:00"


def open_progress(browser, url, viewport=PHONE, via="tab", view="lessons"):
    page = offline_formulas(browser.new_page(viewport=viewport))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.fill("#email", TEACHER)
    page.click("#dev button")
    page.wait_for_selector("#teaching")
    if via == "tab":
        page.click("#teacher-tabs [data-tab=progress]")
    else:
        page.click(".class-card [data-progress]")
    page.wait_for_selector("#view-tabs")
    if view != "students":                                                    # the cards open first; these tests look at another view
        page.click(f"#view-tabs [data-view={view}]")
        page.wait_for_selector("#progress table, #progress .muted")
    page.errors = errors
    return page


def no_sideways(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390px", "1280px"])
def test_progress_is_per_lesson_each_cell_says_its_state_and_the_table_scrolls_inside_its_frame(browser, bank, viewport):
    app, store, klass, lessons = world(bank)
    skills = [s["id"] for s in bank.skills if s["unit"] == "t"]
    store.save_progress(uid(KID), skills[0], started_at=STAMP, mastered_at=STAMP)
    for s in skills:
        store.save_progress(uid(KID2), s, started_at=STAMP, mastered_at=STAMP)
    store.add_member(klass["id"], "new@school.test")
    with running(app) as url:
        page = open_progress(browser, url, viewport)
        assert page.locator("#progress tbody tr").count() == 3 and page.locator("th.skill-col, .hm td.c").count() == 0         # no skill column or cell
        cell = lambda who: page.locator(f"tr[data-student='{who}'] td[data-lesson=t]")
        assert cell(KID).get_attribute("data-state") == "learning" and cell(KID).get_attribute("aria-label") == "בלמידה"
        assert cell(KID2).get_attribute("data-state") == "completed" and cell(KID2).get_attribute("aria-label") == "הושלם" and cell(KID2).inner_text().split() == ["100%", "—"]
        assert cell("new@school.test").get_attribute("data-state") == "not_started" and cell("new@school.test").get_attribute("aria-label") == "לא התחילו"
        assert cell("new@school.test").inner_text().split() == ["0%", "—"]                                       # a bar with its percent and a dash: nothing else
        assert page.locator("td.cov .pbar").count() == page.locator("td.cov").count() and "בוחן" not in page.inner_text("tbody")
        assert page.locator("td.cov:not([data-state])").count() == 0 
        assert page.evaluate("(() => { const w = document.querySelector('.tablewrap'); return w.scrollWidth > w.clientWidth; })()") or viewport["width"] > 800
        no_sideways(page)
        assert not page.errors


def test_the_card_shortcut_the_picker_the_views_and_the_periods(browser, bank):
    app, store, klass, lessons = world(bank)
    other = store.create_class("setup", "B", lessons=lessons[:1], teacher_email=TEACHER)
    store.create_test(klass["id"], day(10), ["t"], TEACHER, created_at=clock.now())
    with running(app) as url:
        page = open_progress(browser, url, via="card")
        assert page.locator("#class-pick option").count() == 2 and "לפי שיעור" in page.inner_text("#view-tabs")
        page.click("#period-tabs [data-period='2']")
        page.wait_for_function("document.querySelector('#period-tabs [data-period=\"2\"]').getAttribute('aria-pressed') === 'true'")
        assert page.locator("th.lesson-col").count() > 0 and page.locator("td.cov .pbar").count() > 0
        page.click("#view-tabs [data-view=readiness]")
        assert page.locator("#period-tabs").count() == 0 and "מוכנות" in page.inner_text("#progress table")
        page.select_option("#class-pick", str(other["id"]))
        page.wait_for_selector("#no-test")                                                                  # class B has no coming test
        no_sideways(page)


def test_the_table_marks_a_completed_and_a_behind_lesson_in_words(browser, bank):
    app, store, klass, lessons = world(bank)
    skills = [s["id"] for s in bank.skills if s["unit"] == "t"]
    for s in skills:
        store.save_progress(uid(KID), s, started_at=STAMP, mastered_at=STAMP)
    store.set_lesson_dates({"t": day(-3)})
    with running(app) as url:
        page = open_progress(browser, url)
        assert page.get_attribute(f"tr[data-student='{KID}'] td[data-lesson=t]", "aria-label") == "הושלם" and page.locator(f"tr[data-student='{KID}'] [data-behind]").count() == 0
        assert page.get_attribute(f"tr[data-student='{KID2}'] td[data-lesson=t]", "aria-label") == "לא התחילו, בפיגור"
        assert page.locator(f"tr[data-student='{KID2}'] td[data-lesson=t] [data-behind]").inner_text() == "⚠"           # the visual mark
        assert page.inner_text("#teacher-tabs [data-tab=progress] .tab-count") == "2"                       # the tab's number: the students
        no_sideways(page)


@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390px", "1280px"])
def test_the_activity_view_shows_each_students_exercises_and_time_and_opens_day_by_day(browser, bank, viewport):
    app, store, klass, lessons = world(bank)
    skill = next(s["id"] for s in bank.skills if s["unit"] == "t")
    today = clock.school_day()
    for i in range(6):
        store.add_answer(uid(KID), skill, f"{skill}:{i}", i != 0, True, None, today)
    store.add_answer(uid(KID), skill, f"{skill}:7", True, True, None, today - timedelta(days=2))
    with running(app) as url:
        page = open_progress(browser, url, viewport)
        page.click("#view-tabs [data-view=activity]")
        page.wait_for_selector("#activity-table")
        rows = page.locator("#activity-table tbody tr[data-student]")
        first = rows.nth(0)
        assert KID.split("@")[0] in first.inner_text() and first.locator("td").nth(1).inner_text() == "7"        # the most active first
        assert "דק׳" in first.locator("td").nth(2).inner_text() and first.locator("td").nth(3).inner_text() == "2"
        first.locator("[data-open-student]").click()
        days = page.locator("[data-days='0']")
        assert days.is_visible() and days.locator("tbody tr").count() == 2 and "83%" in days.inner_text()     # 5 of 6 today
        page.click("#act-range [data-days='30']")
        page.wait_for_function("document.querySelector('#act-range [data-days=\"30\"]').getAttribute('aria-pressed') === 'true'")
        assert page.locator("#activity-table tbody tr[data-student]").nth(0).locator(".act-bars i").count() == 30
        no_sideways(page)
        assert page.errors == []



@pytest.mark.parametrize("viewport", [PHONE, DESKTOP], ids=["390px", "1280px"])
def test_the_students_open_as_cards_with_investment_and_readiness_and_a_card_opens_the_details(browser, bank, viewport):
    app, store, klass, lessons = world(bank)
    skill = next(s["id"] for s in bank.skills if s["unit"] == lessons[0])
    today = clock.school_day()
    for d in range(5):
        for i in range(14):
            store.add_answer(uid(KID), skill, f"{skill}:{d}:{i}", True, True, None, today - timedelta(days=d))
    store.create_test(klass["id"], today + timedelta(days=6), lessons[:1], TEACHER, created_at=clock.now() - timedelta(days=20))
    from mathly2 import attempts
    from mathly2.tests.test_skills_api import right_choice
    keys = bank.question_keys(skill)[:4]
    gaps = store.create_attempt(uid(KID), "gaps_round", "math", clock.now(), clock.now() + timedelta(days=365),
                                [{"key": k, "skill_id": skill} for k in keys])
    store.save_open_answers(gaps["id"], {k: right_choice(bank, skill, k) for k in keys})
    attempts.submit(store, bank, store.get_attempt(gaps["id"]), clock.now())
    with running(app) as url:
        page = open_progress(browser, url, viewport, view="students")
        page.wait_for_selector("#st-cards")
        assert page.get_attribute("#view-tabs [data-view=students]", "aria-pressed") == "true" and page.locator(".st-card").count() == 2
        assert "תרגלו השבוע" in page.inner_text("#st-summary") and "1/2" in page.inner_text("#st-summary")
        assert page.locator(".st-card").first.get_attribute("aria-label").startswith(f"{KID2}:")        # who needs attention first
        mine = page.locator(f".st-card[aria-label^='{KID}:']")
        assert "השקעה" in mine.inner_text() and "מוכנות" in mine.inner_text() and "70 תרגילים" in mine.inner_text()
        assert "📝 מבחן השלמת פערים" in mine.locator(".st-last-test").inner_text() and "100" in mine.locator(".st-last-test").inner_text()
        page.select_option("#st-sort", "investment")
        assert page.locator(".st-card").first.get_attribute("aria-label").startswith(f"{KID}:")
        mine.click()
        page.wait_for_selector(".st-layer .mx-sheet")
        sheet = page.inner_text(".st-layer")
        assert "ימים פעילים" in sheet and "40/40" in sheet and "ציון צפוי" in sheet and "7 הימים האחרונים" in sheet and "שיעורים" in sheet
        assert "מבחנים שהוגשו" in sheet and "מבחן השלמת פערים · 4 שאלות" in page.inner_text("#st-tests") and "100" in page.inner_text("#st-tests")
        page.click(".st-layer .mx-x")
        assert page.locator(".st-layer").count() == 0
        no_sideways(page)
        assert not page.errors


def test_the_card_of_a_mid_year_student_says_when_they_joined_and_their_catch_ups_apart_from_lateness(browser, bank):
    from datetime import datetime, timezone
    app, store, klass, lessons = world(bank)
    today = clock.school_day()
    at = lambda days: (datetime.combine(today - timedelta(days=days), datetime.min.time(), timezone.utc) + timedelta(hours=10)).isoformat()
    store._members[(klass["id"], KID2)]["added_at"] = at(90)
    store._members[(klass["id"], KID)]["added_at"] = at(20)
    store.set_lesson_dates({lessons[0]: today - timedelta(days=40), lessons[1]: today - timedelta(days=2)})
    with running(app) as url:
        page = open_progress(browser, url, view="students")
        page.wait_for_selector("#st-cards")
        mine = page.locator(f".st-card[aria-label^='{KID}:']")
        assert "הצטרף/ה ב־" in mine.inner_text() and "⏰ 1 בפיגור" in mine.inner_text()
        assert "⏰ 2 בפיגור" in page.locator(f".st-card[aria-label^='{KID2}:']").inner_text()
        mine.click()
        page.wait_for_selector("#st-catchup")
        assert "0 מתוך 1" in page.inner_text("#st-catchup") and "לא נספרות כפיגור" in page.inner_text("#st-catchup")
        no_sideways(page)
        assert not page.errors


def test_the_teacher_adds_a_parent_in_the_sheet_and_the_parent_sees_the_childs_card_only(browser, bank):
    app, store, klass, lessons = world(bank)
    mom = "mom@family.test"
    with running(app) as url:
        page = open_progress(browser, url, view="students")
        page.wait_for_selector("#st-cards")
        page.locator(f".st-card[aria-label^='{KID}:']").click()
        page.wait_for_selector("#st-parent-add")
        page.fill("#st-parent-email", mom)
        page.click("#st-parent-add button")
        page.wait_for_selector("#st-parent-list")
        assert mom in page.inner_text("#st-parent-list")
        no_sideways(page)
        assert not page.errors
        page.close()
        parent = offline_formulas(browser.new_page(viewport=PHONE))
        errors = []
        parent.on("pageerror", lambda e: errors.append(str(e)))
        parent.goto(url)
        parent.fill("#email", mom)
        parent.click("#dev button")
        parent.wait_for_selector("#parent .st-card")
        assert parent.locator(".st-card").count() == 1 and KID.split("@")[0] in parent.inner_text("#parent")
        assert KID2.split("@")[0] not in parent.inner_text("#parent")
        parent.click("#parent .st-card")
        parent.wait_for_selector(".st-layer .mx-sheet")
        assert "השקעה" in parent.inner_text(".st-layer") and parent.locator("#st-parents").count() == 0      # no parents box for a parent
        assert parent.evaluate("document.documentElement.scrollWidth <= window.innerWidth") and not errors
