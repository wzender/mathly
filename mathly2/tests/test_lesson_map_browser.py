"""The home's lessons map and a lesson round in a real browser (game-home-lesson-rounds 2.1-2.3)."""
import os
from datetime import timedelta

import pytest

playwright = pytest.importorskip("playwright.sync_api")

from mathly2 import clock
from mathly2.bank import load_bank
from mathly2.config import Settings
from mathly2.main import create_app
from mathly2.store import InMemoryStore
from mathly2.tests.serve import offline_formulas, only, running
from mathly2.tests.test_home_browser import KID, KID_ID, PHONE, TEACHER, no_sideways_scroll, sign_in, to_home

SHOTS = os.environ.get("MATHLY_SHOTS")          # a folder: save screenshots there to look at the screens
STAMP = "2026-10-05T10:00:00+00:00"


@pytest.fixture(scope="module")
def bank():
    return load_bank()


@pytest.fixture
def browser():
    with playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def world(bank, n=4):
    lessons = [l["id"] for l in bank.lessons if any(s["unit"] == l["id"] and bank.question_keys(s["id"]) for s in bank.skills)][:n]
    store = InMemoryStore()
    klass = store.create_class("setup", "A", lessons=lessons, teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    small = only(bank, lessons)
    return create_app(Settings(), bank=small, store=store), store, small, lessons


def shot(page, name):
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, f"{name}.png"), full_page=True)


def right_index(bank, key):
    skill = next(s for s in bank.skills if key in bank.question_keys(s["id"]))
    from mathly2.bank import question_key
    question = next(q for q in skill["questions"] if question_key(skill["id"], q) == key)
    return next(i for i, c in enumerate(question["choices"]) if c.get("correct"))


def test_home_is_a_map_of_the_lessons_with_stars_and_a_play_button(browser, bank):
    app, store, small, lessons = world(bank)
    first = [s["id"] for s in small.skills if s["unit"] == lessons[0]]
    for s in first:
        store.save_progress(KID_ID, s, started_at=STAMP, mastered_at=STAMP)                    # lesson 1 perfect
    store.set_lesson_dates({lessons[2]: clock.school_day() - timedelta(days=3)})               # lesson 3 behind
    with running(app) as url:
        page = sign_in(browser, url)
        to_home(page)
        page.wait_for_selector("#lesson-map")
        nodes = page.locator(".lnode")
        assert nodes.count() == len(lessons)
        first, late = page.locator(f".lnode[data-lesson='{lessons[0]}']"), page.locator(f".lnode[data-lesson='{lessons[2]}']")
        assert first.get_attribute("data-stars") == "3" and "👑" in first.text_content()
        assert "⏰" in late.text_content()
        assert page.locator("#stars-count").inner_text() == f"⭐ 3/{3 * len(lessons)}"
        assert page.locator("#play").get_attribute("href") == f"#/round/{lessons[2]}"            # the behind lesson comes first
        assert page.locator(".lnode.next").get_attribute("data-lesson") == lessons[2]
        assert page.locator(".tabs a").nth(1).inner_text() == "העמקה" and page.locator("#behind-card").count() == 0
        no_sideways_scroll(page)
        shot(page, "home")
        assert page.errors == []


def test_a_round_from_the_map_gives_feedback_and_ends_with_stars(browser, bank):
    app, store, small, lessons = world(bank, 2)
    with running(app) as url:
        page = sign_in(browser, url)
        to_home(page)
        page.click("#play")
        page.wait_for_selector(".round-layer #ex-q")
        total = int(page.locator("#rd-count").inner_text().split()[-1])
        shot(page, "round-question")
        for i in range(total):
            key = page.locator("#ex-q").get_attribute("data-key")
            pick = right_index(small, key) if i < total - 1 else None
            if pick is None:                                                   # the last one wrong
                page.locator(f".ex-choice:not([data-i='{right_index(small, key)}'])").first.click()
                page.wait_for_selector(".ex-bad")
                shot(page, "round-wrong")
            else:
                page.click(f".ex-choice[data-i='{pick}']")
                page.wait_for_selector(".ex-ok")
            page.click("#rd-next")
            if i < total - 1:
                page.wait_for_function(f"document.querySelector('#rd-count').textContent.includes('{i + 2} מתוך')")
        page.wait_for_selector("#rd-result")
        assert page.locator("#rd-score").inner_text().replace("\n", " ").startswith(f"{total - 1}")
        assert page.locator(".rd-bigstars span.on").count() == 2                     # 9 of 10: two stars
        shot(page, "round-result")
        page.click("#rd-result [data-close]")
        page.wait_for_selector(f".lnode[data-lesson='{lessons[0]}'][data-stars='2']")                # the map refreshes with the new stars
        assert page.evaluate("location.hash") == "#/subject/math"
        assert page.errors == []


def test_a_link_to_a_round_opens_the_home_under_it(browser, bank):
    app, _, _, lessons = world(bank, 2)
    with running(app) as url:
        page = sign_in(browser, url, f"#/round/{lessons[1]}")
        page.wait_for_selector(".round-layer #ex-q")
        assert page.locator("#lesson-map").count() == 1
        page.click(".mx-x")
        page.wait_for_function("!document.querySelector('.round-layer')")
        assert page.errors == []


def test_home_is_one_screen_with_every_lesson_a_test_and_an_assignment(browser, bank):
    lessons = [l["id"] for l in bank.lessons]
    store = InMemoryStore()
    klass = store.create_class("setup", "A", lessons=lessons, teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    store.create_test(klass["id"], clock.school_day() + timedelta(days=9), lessons[:2], TEACHER, created_at=clock.now() - timedelta(days=20))
    store.create_assignment(klass["id"], "דף", clock.school_day() + timedelta(days=3), TEACHER, "pages", pages=["1"])
    with running(create_app(Settings(), bank=bank, store=store)) as url:
        page = sign_in(browser, url)
        to_home(page)
        page.wait_for_selector("#lesson-map")
        page.wait_for_selector("#assignments")
        assert page.locator(".lnode").count() == len(lessons) and page.locator("#nearest-test #home-sim").count() == 1
        assert page.evaluate("document.documentElement.scrollHeight <= window.innerHeight")                    # nothing to scroll
        no_sideways_scroll(page)
        shot(page, "home-one-screen")
        assert page.errors == []


def test_home_shows_the_current_lesson_and_folds_the_past_and_the_coming_ones(browser, bank):
    app, store, small, lessons = world(bank, 5)
    for s in (s["id"] for s in small.skills if s["unit"] == lessons[0]):
        store.save_progress(KID_ID, s, started_at=STAMP, mastered_at=STAMP)                    # lesson 1 done
    today = clock.school_day()
    store.set_lesson_dates({lessons[0]: today - timedelta(days=14), lessons[1]: today - timedelta(days=7),     # 2 is behind
                            lessons[2]: today + timedelta(days=2), lessons[3]: today + timedelta(days=9)})   # 5 has no date
    with running(app) as url:
        page = sign_in(browser, url)
        to_home(page)
        page.wait_for_selector("#lesson-map")
        assert page.locator("#play").get_attribute("href") == f"#/round/{lessons[2]}"            # the current lesson is the big button
        assert "השיעור הנוכחי" in page.inner_text("#play") and page.locator("#lesson-now").count() == 0   # and not again below it
        assert "שיעור אחד להשלמה" in page.inner_text("#home-gaps") and page.get_attribute("#home-gaps", "href") == "#/gaps"
        past = page.locator("#lessons-past")
        assert [n.get_attribute("data-lesson") for n in past.locator(".lnode").all()] == lessons[:2]
        assert "שיעורים שעברו (2)" in past.locator("summary").inner_text() and "⏰ 1 להשלמה" in past.locator("summary").inner_text()
        assert not past.locator(".lnode").first.is_visible()                                    # folded until opened
        past.locator("summary").click()
        assert past.locator(".lnode").first.is_visible()
        later = page.locator("#lessons-later")
        assert [n.get_attribute("data-lesson") for n in later.locator(".lnode").all()] == lessons[3:5]
        no_sideways_scroll(page)
        shot(page, "home-by-date")
        assert page.errors == []


def test_practice_on_the_go_from_home_has_no_board_and_ends_with_another_round(browser, bank):
    app, store, small, lessons = world(bank)
    with running(app) as url:
        page = sign_in(browser, url)
        to_home(page)
        page.click("#home-onthego")
        page.wait_for_selector(".round-layer #ex-q")
        assert "תרגול מהיר" in page.inner_text("#rd-title") and "בלי לוח" in page.inner_text(".round-layer .ex-chip")
        assert page.locator(".round-layer [data-board-toggle]").count() == 0                       # no board on the go
        keys = app.state.onthego
        for n in range(10):
            assert page.get_attribute(".round-layer #ex-q", "data-key") in keys if page.locator(".round-layer #ex-q[data-key]").count() else True
            page.locator(".round-layer .ex-choice").first.click()
            page.wait_for_selector(".round-layer .ex-ok, .round-layer .ex-bad")
            page.click("#rd-next")
            if n < 9:
                page.wait_for_function(f"document.querySelector('#rd-count').textContent.includes('{n + 2} מתוך')")
        page.wait_for_selector("#rd-result[data-kind='onthego']")
        assert "עוד תרגול מהיר" in page.inner_text("#rd-again") and page.locator(".rd-bigstars").count() == 0
        shot(page, "onthego-result")
        page.click("#rd-again")
        page.wait_for_selector(".round-layer #ex-q")
        assert len(store.attempts_of(KID_ID, "onthego_round", "math")) == 2 and page.errors == []


def test_closing_the_gaps_from_home_is_a_practice_test_and_a_lesson_at_90_is_no_longer_behind(browser, bank):
    app, store, small, lessons = world(bank)
    store.set_lesson_dates({lessons[1]: clock.school_day() - timedelta(days=3)})               # lesson 2 behind
    n = 2 * len([s for s in small.skills if s["unit"] == lessons[1] and small.question_keys(s["id"])])
    with running(app) as url:
        page = sign_in(browser, url)
        to_home(page)
        assert "שיעור אחד להשלמה" in page.inner_text("#home-gaps") and f"{n} שאלות" in page.inner_text("#home-gaps")
        page.click("#home-gaps")
        page.wait_for_selector("#qz-q")
        assert "מבחן השלמה" in page.inner_text(".mx-sheet") and f"מתוך {n}" in page.inner_text("#qz-count")
        assert page.evaluate("location.hash").startswith("#/gaps/")
        for i in range(n):
            key = page.get_attribute("#qz-q", "data-key")
            page.click(f"#qz-choices .qz-choice[data-i='{right_index(small, key)}']")
            assert page.locator(".ex-ok, .ex-bad").count() == 0                                   # a test: nothing said until it is handed in
            if i < n - 1:
                page.click(".qz-nav button >> nth=1")
                page.wait_for_function("(k) => document.querySelector('#qz-q').dataset.key !== k", arg=key)
        page.click("#qz-submit")
        page.wait_for_selector("#qz-gaps")
        assert page.inner_text("#qz-grade b") == "100" and "כל השיעורים נסגרו" in page.inner_text("#qz-gaps") and "✓ תקין" in page.inner_text("#qz-gaps")
        assert page.locator("#qz-retry").count() == 0 and page.locator("#qz-gaps-again").count() == 0
        shot(page, "gaps-result")
        page.click(".qz-actions [data-close]")
        page.wait_for_function("!document.querySelector('#home-gaps')")                             # nothing behind any more
        assert all(store.get_progress(KID_ID, s["id"])["mastered_at"] for s in small.skills if s["unit"] == lessons[1])
        assert page.errors == []


def welcome_page(browser, url):
    page = offline_formulas(browser.new_page(viewport=PHONE))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.add_init_script("window.__welcome = true;")                                           # tests see no welcome unless they ask
    page.goto(url)
    page.fill("#email", KID)
    page.click("#dev button")
    page.errors = errors
    return page


def test_a_new_visit_welcomes_with_completing_and_readiness_and_the_ones_not_chosen_stay_on_top(browser, bank):
    app, store, small, lessons = world(bank)
    store.set_lesson_dates({lessons[1]: clock.school_day() - timedelta(days=3)})               # one lesson to complete
    klass = store.classes()[0]
    store.create_test(klass["id"], clock.school_day() + timedelta(days=6), lessons[:2], TEACHER, created_at=clock.now() - timedelta(days=20))
    with running(app) as url:
        page = welcome_page(browser, url)
        to_home(page)
        page.wait_for_selector("#welcome")
        sheet = page.inner_text("#welcome")
        assert "שיעור אחד להשלמה" in sheet and "מבחן השלמה" in sheet and "פיגור" not in sheet
        assert page.locator("#welcome a[data-suggest=catchup]").get_attribute("href") == "#/gaps"
        assert page.locator("#welcome a[data-suggest=ready]").get_attribute("href").startswith("#/round/")
        page.click("#welcome .sg-later button")                                                 # later: both stay at the top of home
        page.wait_for_selector("#home-suggest")
        assert page.locator("#home-suggest [data-suggest]").count() == 2 and page.locator("#home-gaps").count() == 0   # not twice
        page.click("#home-suggest [data-suggest=ready]")                                       # one chosen: it goes
        page.wait_for_selector(".round-layer #ex-q")
        page.click(".mx-x")
        page.wait_for_function("!document.querySelector('.round-layer')")
        page.wait_for_selector("#home-suggest")
        assert [a.get_attribute("data-suggest") for a in page.locator("#home-suggest [data-suggest]").all()] == ["catchup"]
        page.reload()                                                                           # the same visit: no sheet again
        page.wait_for_selector("#lesson-map")
        page.wait_for_timeout(300)
        assert page.locator("#welcome").count() == 0 and page.locator("#home-suggest [data-suggest=catchup]").count() == 1
        assert page.errors == []


def test_with_nothing_to_complete_the_welcome_compliments(browser, bank):
    app, store, small, lessons = world(bank)
    with running(app) as url:
        page = welcome_page(browser, url)
        to_home(page)
        page.wait_for_selector("#welcome")
        assert "כל השיעורים בקצב" in page.inner_text("#welcome") and page.locator("#welcome a[data-suggest=catchup]").count() == 0
        page.click("#welcome .mx-x")
        page.wait_for_selector("#home-suggest")
        assert [a.get_attribute("data-suggest") for a in page.locator("#home-suggest [data-suggest]").all()] == ["ready"]   # the compliment is not a task
        assert page.errors == []
