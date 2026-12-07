"""What the teacher sent in WhatsApp, in a real browser: the service worker keeps it, #/share reads it (fake AIs), and the student saves a test
(home counts down to it) or homework (הגשות lists it, its exercises open on the board) (share.js, shared.py)."""
from datetime import timedelta

import pytest

playwright = pytest.importorskip("playwright.sync_api")

from mathly2 import clock, shared                                            # noqa: E402
from mathly2.ai import FakeAI                                                # noqa: E402
from mathly2.bank import load_bank                                           # noqa: E402
from mathly2.main import create_app                                          # noqa: E402
from mathly2.store import InMemoryStore                                      # noqa: E402
from mathly2.tests.serve import board_written, offline_formulas, running     # noqa: E402
from mathly2.tests.test_photoq_api import FakeAI as FakeReviewer             # noqa: E402

KID, TEACHER = "kid@school.test", "t@school.test"
PHONE = {"width": 390, "height": 844}


@pytest.fixture
def browser():
    with playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def make(reviewer=None):
    from collections import Counter
    shared._reads.clear()
    bank, store = load_bank(), InMemoryStore()
    sizes = Counter(s["unit"] for s in bank.skills if bank.question_keys(s["id"]))
    lessons = [l for l, c in sizes.items() if c == 4][:3]
    klass = store.create_class("setup", "ט", lessons=lessons, teacher_email=TEACHER)
    store.add_member(klass["id"], KID)
    made = create_app(bank=bank, store=store, ai_client=FakeAI(), reviewer=reviewer)
    made.state.run_photoq = lambda target, app_, *args: target(app_, *args)
    made.state.names = {l["id"]: l["name"] for l in bank.lessons if l["id"] in lessons}
    made.state.first = lessons[0]
    return made


@pytest.fixture
def app():
    return make()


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


KEEP = """async ([text, png]) => {           // what the service worker keeps when WhatsApp shares
    const cache = await caches.open("mathly-share");
    const files = [];
    if (png) {
        const bytes = Uint8Array.from(atob(png), c => c.charCodeAt(0));
        await cache.put("/share/file/0", new Response(new Blob([bytes], { type: "image/png" }), { headers: { "Content-Type": "image/png" } }));
        files.push({ path: "/share/file/0", name: "page.png" });
    }
    await cache.put("/share/data", new Response(JSON.stringify({ text, files, at: Date.now() }), { headers: { "Content-Type": "application/json" } }));
}"""


def test_a_shared_test_announcement_becomes_a_test_on_home(browser, app):
    day = (clock.school_day() + timedelta(days=9)).isoformat()
    name = app.state.names[app.state.first]
    with running(app) as url:
        page = sign_in(browser, url)
        page.evaluate(KEEP, [f"שלום לכולם, ב־{day} מבחן על {name}", None])
        page.evaluate("location.hash = '#/share'")
        page.wait_for_selector("#share-test")
        assert name in page.inner_text("#share-said") and "קראנו" in page.inner_text("#share-msg")
        assert page.get_attribute(".share-kind [data-kind=test]", "aria-checked") == "true"
        assert page.input_value("#share-date") == day
        assert page.is_checked(f"#share-lessons input[value='{app.state.first}']")
        page.click("#share-add")
        page.wait_for_selector("#personal-test")                                    # the test's card
        page.click(".back")
        page.wait_for_selector("#lesson-map")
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
        page.click("#share-paste button[type=submit]")
        page.wait_for_selector("#share-test")
        page.fill("#share-date", (clock.school_day() + timedelta(days=3)).isoformat())
        page.click("#share-add")
        page.wait_for_selector("#share-error:not([hidden])")
        assert "בחרו לפחות נושא אחד" in page.inner_text("#share-error")
        assert page.errors == []


def test_a_shared_worksheet_becomes_homework_solved_on_the_board(browser):
    import base64

    from mathly2.tests.test_boardwork_api import png
    app = make(FakeReviewer())
    with running(app) as url:
        page = sign_in(browser, url)
        board_written(page, pictures=True)
        page.evaluate(KEEP, ["שיעורי בית ליום חמישי", base64.b64encode(png()).decode()])
        page.evaluate("location.hash = '#/share'")
        page.wait_for_selector("#share-test")
        assert page.locator("#share-thumbs img").count() == 1
        assert page.get_attribute(".share-kind [data-kind=homework]", "aria-checked") == "true"
        assert page.locator("#share-exercises li").count() == 2
        page.fill("#share-title", "דף 3")
        page.click("#share-add")
        page.wait_for_selector("#shared-page")
        assert "דף 3" in page.inner_text("#shared-page h2") and "0/2 נפתרו" in page.inner_text("#shared-page")
        page.wait_for_function("document.querySelector('#shared-page img[data-src]')?.src.startsWith('blob:')")
        page.click(".share-item >> nth=0")
        page.wait_for_selector("#pq-q")                                             # the exercise, on the board, with its page above it
        assert "2x + 3 = 11" in page.inner_text("#pq-q")
        page.click(".pq-layer .mx-x")
        page.wait_for_selector("#shared-page")                                      # back to the homework, not home
        page.click(".tabs a[href='#/submissions']")
        page.wait_for_selector("#shared-list")
        assert "דף 3" in page.inner_text("#shared-list") and "0/2 תרגילים" in page.inner_text("#shared-list")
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
            form.append("files", new File([new Uint8Array([37, 80, 68, 70, 45])], "page.pdf", { type: "application/pdf" }));
            const answer = await fetch("/share", { method: "POST", body: form });
            const cache = await caches.open("mathly-share");
            const kept = await (await cache.match("/share/data")).json();
            const file = await cache.match(kept.files[0].path);
            return { url: answer.url, text: kept.text, type: file.headers.get("Content-Type") };
        }""")
        assert landed["url"].endswith("/") and landed["text"] == "קבוצת הכיתה\nמבחן ביום ראשון" and landed["type"] == "application/pdf"
