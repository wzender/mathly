"""The evening reminder (תזכורת ערב): at 18:00 Israel time, each student whose phone has notifications on gets at most one notification, and only
when there is a reason:

1. a coming test and today's mission is not done: how many answers are left (or the practice test or simulation the teacher planned for
   today) and the stars lost without them (forecast.stars: with them they stay);
2. homework saved from the teacher's WhatsApp (shared.py) due tomorrow with exercises left;
3. no coming test and no answer at all today: one short round keeps the pace.

A student who did today's mission (or practised, without a test) and has nothing due tomorrow gets nothing. The server checks every few
minutes from 18:00 to 20:30, so a server that was asleep at 18:00 still reminds when it wakes; each student and day is claimed in
m2_reminders before sending, so a restart never reminds twice. Without push notifications (no VAPID key) or before the migration nothing
is sent, and everything else works."""
from __future__ import annotations

import logging
import threading
from datetime import date, time, timedelta

from starlette.requests import Request

from . import clock

log = logging.getLogger("mathly2.reminders")

START, END = time(18, 0), time(20, 30)
EVERY = 300.0                     # seconds between checks
TTL = 3 * 3600                    # a reminder not delivered in three hours is no longer useful


def _request(app) -> Request:
    """The route functions' view of the app, for one student (a fresh request: its reads are not shared between students)."""
    return Request({"type": "http", "app": app, "headers": [], "method": "GET", "path": "/", "query_string": b"", "state": {}})


def _nearest(request: Request, user: dict, today: date) -> dict | None:
    """The student's nearest coming test (a class's or their own) with its stars, or None."""
    from . import realtests
    from .access import my_classes
    class_ids = [c["id"] for c in my_classes(request, user)]
    tests = [t for t in request.app.state.store.tests_of_classes(class_ids, False, user["id"]) if t["date"] >= today]
    if not tests:
        return None
    test = min(tests, key=lambda t: (t["date"], t["id"]))
    facts = realtests.facts_for(request, user["id"], test, today)
    f = realtests._with_stars(request, user["id"], test, realtests.forecast_for(request, user["id"], facts, today), today)
    return {"test": test, "days": (test["date"] - today).days, "stars": (f or {}).get("stars")}


def star_text(value: float) -> str:
    """Stars in halves as words on a phone: "3½", "½", "0"."""
    whole = int(value)
    frac = "½" if round((value - whole) * 2) else ""
    return f"\u2066{whole if whole or not frac else ''}{frac}\u2069"            # isolated left to right: "8½" stays "8½" in Hebrew


def _homework_tomorrow(request: Request, user: dict, today: date) -> dict | None:
    from . import shared
    try:
        rows = request.app.state.store.shared_of(user["id"])
    except Exception:                                   # before the m2_shared migration
        return None
    for row in rows:
        if row["kind"] == "homework" and row["due_date"] == today + timedelta(days=1):
            b = shared.brief(request, row)
            if b["exercises"] > b["done"]:
                return b
    return None


def message(app, user: dict, today: date) -> dict | None:
    """The evening's notification for this student ({"title", "body", "url", "kind"}), or None when there is no reason to send one."""
    request = _request(app)
    near = _nearest(request, user, today)
    homework = _homework_tomorrow(request, user, today)
    due = f"📝 מחר מגישים: {homework['title']} · נשארו {homework['exercises'] - homework['done']} תרגילים" if homework else ""
    stars = near and near["stars"]
    if stars and not stars["safe"]:
        left = stars["need"] - stars["done"]
        days = "מחר המבחן" if near["days"] == 1 else "המבחן היום" if near["days"] == 0 else f"עוד {near['days']} ימים למבחן"
        drop = f" בלעדיהן יירדו {star_text(stars['at_risk'])} ★ (יש לך עכשיו {star_text(stars['stars'])} ★)." if stars["at_risk"] > 0 else ""
        plan = stars.get("plan_today")
        todo = f"היום בתוכנית: {plan['title']} (או {left} תשובות)." if plan and not plan["done"] else f"נשארו {left} תשובות למשימת היום."
        body = f"{todo}{drop}" + (f"\n{due}" if due else "")
        url = (f"/#/sim/{near['test']['id']}" if plan["kind"] == "simulation" else f"/#/test/{near['test']['id']}/practice") if plan and not plan["done"] else "/"
        return {"title": f"⏳ {days}", "body": body, "url": url, "kind": "mission"}
    if homework:
        return {"title": "📝 שיעורי בית למחר", "body": due.removeprefix("📝 "), "url": f"/#/shared/{homework['id']}", "kind": "homework"}
    if near is None and not request.app.state.store.answers_per_day(user["id"], today).get(today, 0):
        return {"title": "💪 עוד לא תרגלת היום", "body": "סבב קצר של 10 שאלות שומר על הקצב.", "url": "/", "kind": "practice"}
    return None


def _students(store) -> list[dict]:
    """The students whose phones have notifications on, as the route functions see a signed-in student."""
    subscribed = store.push_subscribers()
    if not subscribed:
        return []
    found: dict[str, dict] = {}
    for klass in store.classes():
        for m in store.members(klass["id"]):
            uid = str(m.get("user_id") or "")
            if uid in subscribed and uid not in found:
                found[uid] = {"id": uid, "email": m["email"], "roles": ["student"]}
    return list(found.values())


def send_all(app, now=None) -> dict:
    """Remind every student who needs it this evening. Returns counts: sent, quiet (no reason), skipped (already claimed), failed."""
    now = now or clock.now()
    today = clock.school_day(now)
    store, pusher = app.state.store, app.state.pusher
    counts = {"sent": 0, "quiet": 0, "skipped": 0, "failed": 0}
    if not pusher.on:
        return counts
    for user in _students(store):
        try:
            note = message(app, user, today)
            if not store.claim_reminder(user["id"], today, note["kind"] if note else "quiet"):
                counts["skipped"] += 1
                continue
            if note is None:
                counts["quiet"] += 1
                continue
            pusher.notify(user["id"], {"title": note["title"], "body": note["body"], "url": note["url"], "tag": "mathly-evening"}, TTL)
            counts["sent"] += 1
        except Exception:
            counts["failed"] += 1
            log.warning("the evening reminder failed for one student", exc_info=True)
    return counts


def in_window(now) -> bool:
    local = now.astimezone(clock.ISRAEL).time()
    return START <= local < END


def start(app, every: float = EVERY) -> threading.Event:
    """Check every `every` seconds in a background thread; between 18:00 and 20:30 remind. Returns an event that stops it when set."""
    stop = threading.Event()

    def loop() -> None:
        while not stop.wait(every):
            try:
                if in_window(clock.now()):
                    counts = send_all(app)
                    if counts["sent"] or counts["failed"]:
                        log.info("evening reminders: %s", counts)
            except Exception:
                log.warning("the evening reminders could not run", exc_info=True)

    threading.Thread(target=loop, name="mathly-reminders", daemon=True).start()
    return stop
