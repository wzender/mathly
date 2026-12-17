// Home's readiness (home.js readinessBlock), tapped: the plan for the test day by day (home.js planDays): on the days the teacher's plan
// (or the one made when the test was set: realtests.suggested_plan) has a practice test or a simulation, that; on every other day the daily
// practice for the test in the lesson that adds the most to the grade. Each day ✓ done, 👉 today (with a button to it), — missed or
// ○ to come, each with a button to do its step now (today's first); the days gone by folded with how many were done. Then the readiness with what each kind of test can still add.
import { esc, fmt } from "./math.js";
import { daysText, shortDate } from "./ui.js";
import { PLAN_ICON, openProof, planDays, proofText, stepHref, todayIso } from "./home.js";

let layer = null;

export function close() {
  layer?.remove();
  layer = null;
  document.removeEventListener("keydown", onKey);
}

function onKey(event) { if (event.key === "Escape") close(); }

const MARK = { done: "✓", today: "👉", missed: "—", coming: "○" };
const WORD = { done: "בוצע", today: "היום", missed: "לא בוצע", coming: "" };
const GO = { done: "שוב", today: "להתחיל", missed: "להשלים", coming: "להקדים" };     // every day's step can be done now, not only today's

function row(test, x) {
  const daily = x.kind === "daily";
  const sub = daily && x.state === "today" ? `תרגול למבחן · ${fmt(x.lesson.name)} · ${Math.min(x.answers, x.need)}/${x.need}`
    : daily ? ["תרגול למבחן", WORD[x.state], x.state !== "coming" ? `${x.answers}/${x.need}` : ""].filter(Boolean).join(" · ") : WORD[x.state];
  const name = daily ? x.title.replace("תרגול למבחן: ", "") : x.title;                 // the row says the rounds; "תרגול למבחן" under it
  const proof = daily && x.proofNeeded && x.state !== "coming" ? ` · ${proofText(x)}` : "";
  const proofGo = daily && x.proofNeeded && !x.proofOk ? `<button type="button" class="test-btn ps-proof" data-proof-day="${x.day}" aria-label="שאלה כתובה של ${shortDate(x.day)}">✍️</button>` : "";
  return `<li class="ps-${x.state}" data-day="${x.day}" data-kind="${x.kind}" data-state="${x.state}">
    <span class="ps-mark" aria-hidden="true">${MARK[x.state]}</span><span class="grow"><b>${shortDate(x.day)} · ${PLAN_ICON[x.kind]} ${esc(name)}</b>${sub || proof ? `<small>${sub}${proof}</small>` : ""}</span>${proofGo}
    <a class="test-btn${x.kind === "simulation" ? " sim" : ""}${x.state === "today" ? "" : " ps-go"}"${x.state === "today" ? ' id="plan-go"' : ""} href="${stepHref(test, x)}"
      aria-label="${GO[x.state]}: ${esc(x.title)} של ${shortDate(x.day)}">${GO[x.state]}</a></li>`;
}

export function open(test) {
  close();
  const r = test.readiness, days = planDays(test);
  const now = todayIso(), past = days.filter(x => x.day < now), ahead = days.filter(x => x.day >= now);
  const sofar = days.filter(x => x.state !== "coming"), done = sofar.filter(x => x.done).length;
  const add = test.readiness.can_add || {};
  layer = document.createElement("div");
  layer.className = "mx-layer fb-layer imp-layer plan-layer";
  layer.innerHTML = `<div class="mx-scrim" data-close></div>
    <div class="mx-sheet" role="dialog" aria-modal="true" aria-labelledby="plan-title">
      <div class="mx-shtop"><h3 id="plan-title">📅 התוכנית למבחן ${daysText(test.days_left)}</h3><div class="mx-shacts"><button type="button" class="mx-x" data-close aria-label="סגירה">✕</button></div></div>
      <p class="plan-now">מוכנות <b>${r.number}</b> · ${esc(r.label)}${sofar.length ? ` · בוצעו <b id="plan-done">${done}</b> מתוך ${sofar.length} ימים` : ""}</p>
      <div class="bar plan-bar" role="progressbar" aria-label="התקדמות בתוכנית" aria-valuemin="0" aria-valuemax="${days.length}" aria-valuenow="${done}"><i style="width:${days.length ? Math.round(100 * done / days.length) : 0}%"></i></div>
      ${days.length ? `<p class="muted plan-how">כל יום צעד אחד למבחן: מבחן תרגול או סימולציה בימים שנקבעו, ובשאר הימים תרגול בחומר המבחן (סבב = 10 תשובות) בשיעור שהכי מעלה את הציון${test.proofs ? " ועוד שאלה כתובה אחת מדפי העבודה (הוכחה או תרגיל), שהבינה המלאכותית בודקת" : ""}.</p>
        ${past.length ? `<details class="plan-past" id="plan-past"><summary>ימים שעברו: ✓ ${past.filter(x => x.done).length} מתוך ${past.length}</summary>
          <ol class="plain plan-steps">${past.map(x => row(test, x)).join("")}</ol></details>` : ""}
        <ol class="plain plan-steps" id="plan-steps">${ahead.map(x => row(test, x)).join("")}</ol>
        ${past.some(x => !x.done) ? `<p class="muted plan-note">פספסת יום? אפשר להשלים עכשיו: כל מבחן וכל סבב מעלים את המוכנות.</p>` : ""}`
        : `<p class="muted" id="plan-none">עוד אין תוכנית למבחן הזה.</p>`}
      <div class="test-btns"><a class="test-btn" id="plan-practice" href="${stepHref(test, { kind: "practice" })}">📝 מבחן תרגול${add.practice ? ` <small>+${add.practice}</small>` : ""}</a>
        <a class="test-btn sim" id="plan-sim" href="${stepHref(test, { kind: "simulation" })}">⏱ סימולציה${add.simulation ? ` <small>+${add.simulation}</small>` : ""}</a></div>
      <p><a class="link" id="plan-test" href="#/test/${test.id}">כל פרטי המבחן: ${test.lessons.map(l => fmt(l.name)).join(", ")} ›</a></p></div>`;
  document.body.append(layer);
  layer.addEventListener("click", event => {
    const proof = event.target.closest("[data-proof-day]");
    if (proof) { openProof(test, proof.dataset.proofDay, proof).then(close); return; }
    if (event.target.closest("[data-close]") || event.target.closest("a[href]")) close();
  });
  document.addEventListener("keydown", onKey);
  (layer.querySelector("#plan-go") || layer.querySelector(".mx-x"))?.focus({ preventScroll: true });
}
