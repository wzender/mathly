"""A message shared from WhatsApp in a real browser: the service worker keeps it, #/share reads it (a fake AI), the student adds the test
and home counts down to it (share.js, shared.py)."""
from datetime import timedelta

import pytest

playwright = pytest.importorskip("playwright.sync_api")

from mathly2 import clock                                                    # noqa: E402
from mathly2.ai import FakeAI                                                # noqa: E402
from mathly2.bank import load_bank                                           # noqa: E402
from mathly2.main import create_app                                          # noqa: E402
from mathly2.store import InMemoryStore                                      # noqa: E402
from mathly2.tests.serve import offline_formulas, running                    # noqa: E402

KID, TEACHER = "kid@school.test", "t@school.test"
PHONE = {"width": 390, "height": 844}


@pytest.fixture
def browser():
    with playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def app():
    bank, store = load_bank(), InMemoryStore()
    from collections import Counter
    sizes = Counter(s["unit"] for s in bank.skills if bank.question_keys(s["id"]))
    lessons = [l for l, c in sizes.items() if c == 4][:3]
    klass = store.create_class("setup", "ט", lessons=lessons, teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    made = create_app(bank=bank, store=store, ai_client=FakeAI())
    made.state.names = {l["id"]: l["name"] for l in bank.lessons if l["id"] in lessons}
    made.state.first = lessons[0]
    return made


def sign_in(browser, url):
    page = offline_formulas(browser.new_page(viewport=PHONE))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.fill("#email", KID)
    page.click("#dev button")
    page.wait_for_selector(".subject-card, #lesson-map")
    page.errors = errors
    return page


def test_a_shared_message_becomes_a_test_on_home(browser, app):
    day = (clock.school_day() + timedelta(days=9)).isoformat()
    name = app.state.names[app.state.first]
    with running(app) as url:
        page = sign_in(browser, url)
        # what the service worker keeps when WhatsApp shares a message
        page.evaluate("""async text => {
            const cache = await caches.open("mathly-share");
            await cache.put("/share/data", new Response(JSON.stringify({ text, at: Date.now() }), { headers: { "Content-Type": "application/json" } }));
        }""", f"שלום לכולם, ב־{day} מבחן על {name}")
        page.evaluate("location.hash = '#/share'")
        page.wait_for_selector("#share-test")
        assert name in page.inner_text("#share-said")
        assert "מצאנו מבחן" in page.inner_text("#share-msg")
        assert page.input_value("#share-date") == day
        assert page.is_checked(f"#share-lessons input[value='{app.state.first}']")
        page.click("#share-add")
        page.wait_for_selector("#home-forecast, .fc-hero, #lesson-map")
        page.wait_for_function("document.body.innerText.includes('9')")
        assert page.locator("#home-notest").count() == 0
        # read once: opening #/share again offers pasting
        page.evaluate("location.hash = '#/share'")
        page.wait_for_selector("#share-paste")
        assert page.errors == []


def test_without_a_test_home_offers_adding_one_from_the_message(browser, app):
    with running(app) as url:
        page = sign_in(browser, url)
        if page.locator(".subject-card").count():
            page.click(".subject-card")
        page.wait_for_selector("#home-add-test")
        page.click("#home-add-test")
        page.wait_for_selector("#share-paste")
        page.fill("#share-text", "מחר אין שיעור")
        page.click("#share-paste button")
        page.wait_for_selector("#share-test")
        assert "לא מצאנו בהודעה מבחן" in page.inner_text("#share-msg")
        page.fill("#share-date", (clock.school_day() + timedelta(days=3)).isoformat())
        page.click("#share-add")
        page.wait_for_selector("#share-error:not([hidden])")
        assert "בחרו לפחות נושא אחד" in page.inner_text("#share-error")
        assert page.errors == []


def test_the_service_worker_keeps_a_share_and_opens_the_page(browser, app):
    with running(app) as url:
        page = sign_in(browser, url)
        page.evaluate("""async () => {
            await navigator.serviceWorker.register("/service-worker.js", { scope: "/" });
            await navigator.serviceWorker.ready;
        }""")
        page.reload()
        page.wait_for_function("navigator.serviceWorker.controller !== null")
        landed = page.evaluate("""async () => {
            const form = new FormData();
            form.append("title", "קבוצת הכיתה");
            form.append("text", "מבחן ביום ראשון");
            const answer = await fetch("/share", { method: "POST", body: form });
            const cache = await caches.open("mathly-share");
            const kept = await (await cache.match("/share/data")).json();
            return { url: answer.url, text: kept.text };
        }""")
        assert landed["url"].endswith("/") and landed["text"] == "קבוצת הכיתה\nמבחן ביום ראשון"
