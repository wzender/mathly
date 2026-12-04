// The welcome on a new visit (home.js): a sheet with two tasks, then, for the rest of the visit, the ones not chosen stay at the top of home.
//  1. Completing the lessons left (the closing-the-gaps test), in kind words; with nothing left, a compliment instead.
//  2. What raises the readiness for the nearest test most (the best round, forecast.boost); without a test, the current lesson.
// A visit is this tab's session (sessionStorage). A browser driven by tests (navigator.webdriver) sees no sheet unless it asks (__welcome).
import { esc, fmt } from "./math.js";
import { daysText } from "./ui.js";

const KEY = "mathly2.welcome";
const state = () => { try { return JSON.parse(sessionStorage.getItem(KEY) || "null") || { shown: false, chosen: [] }; } catch { return { shown: false, chosen: [] }; } };
const save = s => { try { sessionStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private window */ } };
export const choose = id => { const s = state(); if (!s.chosen.includes(id)) s.chosen.push(id); save(s); };

/** The two suggestions from the home's data (`gapQuestions`: home.js, how many questions the closing-the-gaps test has). */
export function suggestions(data, gapQuestions) {
  const out = [], behind = data.behind || [], [test] = data.tests || [];
  if (behind.length) {
    out.push({ id: "catchup", icon: "🧩", href: "#/gaps", title: behind.length === 1 ? "שיעור אחד להשלמה" : `${behind.length} שיעורים להשלמה`,
      why: `מבחן השלמה קצר (${gapQuestions(data)} שאלות). 90 ומעלה בשיעור והוא מסומן כשלם.` });
  } else {
    out.push({ id: "praise", icon: "🎉", href: null, title: "כל השיעורים בקצב!", why: "סיימתם את כל מה שהיה אמור להיות עד היום. כל הכבוד!" });
  }
  const names = Object.fromEntries([...(test?.lessons || []), ...(data.map?.lessons || [])].map(l => [l.id, l.name]));
  const best = test?.forecast?.boost?.rounds?.[0];
  if (test && best) {
    out.push({ id: "ready", icon: "📈", href: `#/round/${encodeURIComponent(best.lesson)}`, title: `סבב ב${fmt(names[best.lesson] || "שיעור")}`,
      why: `הכי מעלה את הציון הצפוי למבחן ${daysText(test.days_left)}: <bdi dir="ltr">+${best.gain}</bdi>` });
  } else if (test) {
    out.push({ id: "ready", icon: "📝", href: `#/test/${test.id}/practice`, title: "מבחן תרגול", why: `הכי קרוב למבחן ${daysText(test.days_left)}` });
  } else {
    const lesson = data.map?.lessons.find(l => l.id === (data.map.current || data.map.next));
    if (lesson) out.push({ id: "ready", icon: "▶", href: `#/round/${encodeURIComponent(lesson.id)}`, title: `סבב ב${fmt(lesson.name)}`, why: "השיעור הנוכחי: כל סבב טוב מקרב לכוכבים" });
  }
  return out;
}

const card = (s, cls) => s.href
  ? `<a class="${cls}" href="${esc(s.href)}" data-suggest="${s.id}"><span class="sg-icon" aria-hidden="true">${s.icon}</span><span class="grow"><b>${s.title}</b><small>${s.why}</small></span></a>`
  : `<div class="${cls} praise" data-suggest="${s.id}"><span class="sg-icon" aria-hidden="true">${s.icon}</span><span class="grow"><b>${s.title}</b><small>${s.why}</small></span></div>`;

/** The top of home for the rest of the visit: the suggestions not chosen yet (once the welcome was seen). "" when there are none. */
export function stripHtml(list) {
  const s = state();
  if (!s.shown) return "";
  const left = list.filter(x => x.href && !s.chosen.includes(x.id));
  return left.length ? `<section class="sg-strip${left.length === 1 ? " one" : ""}" id="home-suggest" aria-label="המשימות שלך">${left.map(x => card(x, "sg-card")).join("")}</section>` : "";
}

/** The ids the top of home shows now (home.js hides its own closing-the-gaps button when it is among them). */
export const shownIds = list => { const s = state(); return s.shown ? list.filter(x => x.href && !s.chosen.includes(x.id)).map(x => x.id) : []; };

/** On a new visit, the sheet (once). `redraw`: home draws its top again when the sheet closes. */
export function maybeShow(list, redraw) {
  const s = state();
  if (s.shown || !list.length || (navigator.webdriver && !window.__welcome)) return;
  save({ ...s, shown: true });
  const layer = document.createElement("div");
  layer.className = "mx-layer fb-layer sg-layer";
  layer.innerHTML = `<div class="mx-scrim" data-close></div>
    <div class="mx-sheet" role="dialog" aria-modal="true" aria-labelledby="sg-title" id="welcome">
      <div class="mx-shtop"><h3 id="sg-title">שלום! 👋 מה עושים היום?</h3><div class="mx-shacts"><button type="button" class="mx-x" data-close aria-label="סגירה">✕</button></div></div>
      <div class="sg-list">${list.map(x => card(x, "sg-big")).join("")}</div>
      <p class="sg-later"><button type="button" data-close>אחר כך</button></p></div>`;
  document.body.append(layer);
  const close = () => { layer.remove(); document.removeEventListener("keydown", onKey); redraw(); };
  const onKey = e => { if (e.key === "Escape") close(); };
  layer.addEventListener("click", e => {
    const picked = e.target.closest("a[data-suggest]");
    if (picked) { choose(picked.dataset.suggest); layer.remove(); document.removeEventListener("keydown", onKey); return; }   // the link goes on
    if (e.target.closest("[data-close]")) close();
  });
  document.addEventListener("keydown", onKey);
  layer.querySelector(".sg-big[href]")?.focus({ preventScroll: true });
}
