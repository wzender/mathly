// Home's readiness (home.js readinessBlock), tapped: the test's plan of practice tests and simulations (the teacher's, or the one made
// when the test was set: realtests.suggested_plan) with how far the student got: ✓ done, 👉 today, — missed, ○ to come; today's activity
// as a button, and the readiness with what each kind of test can still add. Above them, the recommended daily practice (home.js dailyPractice)
// with each day of the last two weeks done or not.
import { esc, fmt } from "./math.js";
import { daysText, shortDate } from "./ui.js";
import { dailyPractice, roundHref } from "./home.js";

let layer = null;

export function close() {
  layer?.remove();
  layer = null;
  document.removeEventListener("keydown", onKey);
}

function onKey(event) { if (event.key === "Escape") close(); }

const today = () => new Date().toISOString().slice(0, 10);
const href = (test, kind) => kind === "simulation" ? `#/sim/${test.id}${test.simulation?.open ? `/${esc(test.simulation.open)}` : ""}` : `#/test/${test.id}/practice`;
const ICON = { practice: "📝", simulation: "⏱" };

/** Each day's state: done, today, missed (its day passed without it) or coming. */
export function planStates(plan, now = today()) {
  return plan.map(i => ({ ...i, state: i.done ? "done" : i.day === now ? "today" : i.day < now ? "missed" : "coming" }));
}

/** The recommended daily practice: today's rounds with a button, and each day of the last two weeks ✓ done or — not. */
function dailyBox(test) {
  const d = dailyPractice(test);
  if (!d) return "";
  const now = today(), okDays = d.log.filter(x => x.ok).length;
  return `<section class="plan-daily" id="plan-daily"><h4>🎯 תרגול יומי מומלץ</h4>
    <p class="muted">כל יום ${d.words} (${d.need} תשובות) בשיעור שהכי מעלה את הציון עכשיו: <b>${fmt(d.lesson.name)}</b></p>
    <p class="pd-today">${d.ok ? `✓ היום בוצע · ${d.done}/${d.need}` : `היום: ${d.done}/${d.need} תשובות`}
      ${d.ok ? "" : `<a class="test-btn" id="plan-daily-go" href="${roundHref(d.lesson.id)}">לתרגל</a>`}</p>
    ${d.log.length ? `<p class="muted pd-sum">${okDays} מתוך ${d.log.length} ימים</p><ol class="plain pd-days" id="pd-days">${d.log.map(x => `<li class="pd-${x.ok ? "ok" : x.day === now ? "now" : "miss"}" data-day="${x.day}" data-ok="${x.ok ? 1 : 0}"
      title="${shortDate(x.day)}: ${x.done}/${x.need}"><small>${shortDate(x.day)}</small><b aria-hidden="true">${x.ok ? "✓" : x.day === now ? "👉" : "—"}</b></li>`).join("")}</ol>` : ""}</section>`;
}

export function open(test) {
  close();
  const r = test.readiness, rows = planStates(test.plan || []);
  const done = rows.filter(i => i.state === "done").length, due = rows.filter(i => i.state !== "coming").length;
  const mark = { done: "✓", today: "👉", missed: "—", coming: "○" };
  const word = { done: "בוצע", today: "היום", missed: "לא בוצע", coming: "" };
  const add = r.can_add || {};
  layer = document.createElement("div");
  layer.className = "mx-layer fb-layer imp-layer plan-layer";
  layer.innerHTML = `<div class="mx-scrim" data-close></div>
    <div class="mx-sheet" role="dialog" aria-modal="true" aria-labelledby="plan-title">
      <div class="mx-shtop"><h3 id="plan-title">📅 התוכנית למבחן ${daysText(test.days_left)}</h3><div class="mx-shacts"><button type="button" class="mx-x" data-close aria-label="סגירה">✕</button></div></div>
      <p class="plan-now">מוכנות <b>${r.number}</b> · ${esc(r.label)}${rows.length ? ` · בוצעו <b id="plan-done">${done}</b> מתוך ${rows.length}` : ""}</p>
      <div class="bar plan-bar" role="progressbar" aria-label="התקדמות בתוכנית" aria-valuemin="0" aria-valuemax="${rows.length}" aria-valuenow="${done}"><i style="width:${rows.length ? Math.round(100 * done / rows.length) : 0}%"></i></div>
      ${dailyBox(test)}
      <h4>📝 מבחני תרגול וסימולציות</h4>
      ${rows.length ? `<ol class="plain plan-steps" id="plan-steps">${rows.map(i => `<li class="ps-${i.state}" data-day="${i.day}" data-kind="${i.kind}" data-state="${i.state}">
          <span class="ps-mark" aria-hidden="true">${mark[i.state]}</span><span class="grow"><b>${shortDate(i.day)} · ${ICON[i.kind]} ${esc(i.title)}</b>${word[i.state] ? `<small>${word[i.state]}</small>` : ""}</span>
          ${i.state === "today" ? `<a class="test-btn${i.kind === "simulation" ? " sim" : ""}" id="plan-go" href="${href(test, i.kind)}">להתחיל</a>` : ""}</li>`).join("")}</ol>
          ${due > done ? `<p class="muted plan-note">פספסת יום? אפשר להשלים עכשיו: כל מבחן מעלה את המוכנות.</p>` : ""}`
        : `<p class="muted" id="plan-none">המורה עוד לא קבעה תוכנית למבחן הזה.</p>`}
      <div class="test-btns"><a class="test-btn" id="plan-practice" href="${href(test, "practice")}">📝 מבחן תרגול${add.practice ? ` <small>+${add.practice}</small>` : ""}</a>
        <a class="test-btn sim" id="plan-sim" href="${href(test, "simulation")}">⏱ סימולציה${add.simulation ? ` <small>+${add.simulation}</small>` : ""}</a></div>
      <p><a class="link" id="plan-test" href="#/test/${test.id}">כל פרטי המבחן: ${test.lessons.map(l => fmt(l.name)).join(", ")} ›</a></p></div>`;
  document.body.append(layer);
  layer.addEventListener("click", event => { if (event.target.closest("[data-close]") || event.target.closest("a[href]")) close(); });
  document.addEventListener("keydown", onKey);
  (layer.querySelector("#plan-go") || layer.querySelector(".mx-x"))?.focus({ preventScroll: true });
}
