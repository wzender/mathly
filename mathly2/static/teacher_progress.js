// A class's progress for its teacher, per lesson (never per skill), and the readiness for the coming test, with the two period tabs. One class at a time; the class is chosen here when the teacher has several.
import { api, swr } from "./api.js";
import { esc, fmt } from "./math.js";
import { shortDate } from "./ui.js";

const STATE = { completed: ["✓", "הושלם", "m"], learning: ["◐", "בלמידה", "l"], not_started: ["○", "לא התחילו", "n"] };
const VIEWS = [["students", "תלמידים"], ["lessons", "לפי שיעור"], ["readiness", "מוכנות למבחן"], ["activity", "פעילות"]];
let chosen = { classId: null, period: null, view: "students", days: 14, sort: "attention" };      // what the teacher last looked at

const dash = value => value === null || value === undefined ? "—" : value;
const first = email => esc(email.split("@")[0]);
const who = s => `<th scope="row" class="sticky"><span dir="ltr" title="${esc(s.email)}">${first(s.email)}</span>${s.signed_in ? "" : ` <span class="muted">(לא נכנס/ה)</span>`}</th>`;

function lessonsView(data) {
  if (!data.lessons.length) return `<p class="muted">אין שיעורים בתקופה הזו.</p>`;
  const head = data.lessons.map(l => `<th class="lesson-col">${fmt(l.name)}${l.due_date ? `<br><span class="muted">עד ${shortDate(l.due_date)}</span>` : ""}</th>`).join("");
  const rows = data.students.map(s => `<tr data-student="${esc(s.email)}">${who(s)}${data.lessons.map(l => {
    const c = s.lessons[l.id], word = (STATE[c.state] || STATE.not_started)[1];
    return `<td class="cov${c.completed ? " done" : ""}${c.behind ? " behind" : ""}" data-lesson="${esc(l.id)}" data-state="${esc(c.state)}" aria-label="${word}${c.behind ? ", בפיגור" : ""}">
      <div class="pbar"><i style="width:${c.percent}%"></i><span>${c.percent}%</span></div>
      <div class="qgrade">${dash(c.best)}${c.behind ? ` <span class="warn" data-behind aria-hidden="true">⚠</span>` : ""}</div></td>`;
  }).join("")}</tr>`).join("");
  return `<div class="tablewrap" tabindex="0" role="region" aria-label="התקדמות לפי שיעור"><table class="hm"><thead><tr><th class="sticky">תלמיד</th>${head}</tr></thead><tbody>${rows}</tbody></table></div>
    <p class="muted legend">הסרגל: אחוז המיומנויות שנשלטו (זהב: השיעור הושלם) · המספר: הציון בבוחן · ⚠ בפיגור</p>`;
}

function readiness(data) {
  const t = data.test;
  if (!t) return `<p class="muted" id="no-test">עוד לא נקבע מבחן קרוב לכיתה הזו.</p>`;
  const rows = t.students.map(s => `<tr data-student="${esc(s.email)}">${who(s)}<td><b>${s.readiness.number}</b> · ${esc(s.readiness.label)}</td><td>${dash(s.mastery)}${s.mastery === null ? "" : "%"}</td><td>${dash(s.practice)}${s.practices ? ` <span class="muted">(${s.practices})</span>` : ""}</td><td>${dash(s.simulation)}${s.simulations ? ` <span class="muted">(${s.simulations})</span>` : ""}</td></tr>`).join("");
  return `<p>מבחן ב־${shortDate(t.date)} (${t.days_left === 0 ? "היום" : `בעוד ${t.days_left} ימים`}): ${t.lessons.map(esc).join(", ")}</p>
    <div class="tablewrap" tabindex="0" role="region" aria-label="מוכנות"><table class="hm"><thead><tr><th class="sticky">תלמיד</th><th>מוכנות</th><th>שליטה</th><th>תרגול: הטוב (כמה)</th><th>סימולציה: הטוב (כמה)</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p class="muted">המוכנות עולה רק ממבחני תרגול וסימולציות. השליטה במסלול מוצגת לידה ולא נכללת בה.</p>`;
}

/* ---------- each student's activity: how much and how long, in all and day by day (progress.py class_activity) ---------- */

const minutes = m => m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")} שע׳` : `${m} דק׳`;
const percent = (right, all) => all ? `${Math.round(100 * right / all)}%` : "—";

/** The days of the range as small bars (the class's busiest day is full height), with each day's numbers on hover. */
function bars(daily, top) {
  return `<span class="act-bars" aria-hidden="true">${daily.map(d => `<i style="height:${top ? Math.max(d.answers || d.tests ? 8 : 0, Math.round(100 * d.answers / top)) : 0}%"
    title="${shortDate(d.day)}: ${d.answers} תרגילים, ${minutes(d.minutes)}${d.tests ? `, ${d.tests} בחנים/מבחנים` : ""}"></i>`).join("")}</span>`;
}

function activityTable(data) {
  if (!data.students.length) return `<p class="muted">אין עדיין תלמידים בכיתה.</p>`;
  const top = Math.max(1, ...data.students.flatMap(s => s.daily.map(d => d.answers)));
  const row = (s, i) => `<tr data-student="${i}">${who(s)}
      <td><button type="button" class="act-open" data-open-student="${i}" aria-expanded="false" aria-label="פירוט יומי של ${esc(s.email)}">${bars(s.daily, top)}</button></td>
      <td>${s.recent.answers}</td><td>${minutes(s.recent.minutes)}</td><td>${s.recent.days}</td><td>${percent(s.recent.correct, s.recent.answers)}</td>
      <td>${s.total.answers}</td><td>${minutes(s.total.minutes)}</td><td>${s.last_day ? shortDate(s.last_day) : "—"}</td></tr>
    <tr class="act-days" data-days="${i}" hidden><td colspan="9"><div class="act-days-box">${dayTable(s)}</div></td></tr>`;
  return `<div class="tablewrap"><table class="data act-table" id="activity-table"><thead>
      <tr><th rowspan="2" class="sticky">תלמיד</th><th rowspan="2">יום אחר יום</th><th colspan="4">ב־${data.days} הימים האחרונים</th><th colspan="2">מתחילת השנה</th><th rowspan="2">פעילות אחרונה</th></tr>
      <tr><th>תרגילים</th><th>זמן</th><th>ימים</th><th>נכונות</th><th>תרגילים</th><th>זמן</th></tr></thead>
    <tbody>${data.students.map(row).join("")}</tbody></table></div>`;
}

function dayTable(s) {
  const days = s.daily.filter(d => d.answers || d.tests).reverse();
  if (!days.length) return `<p class="muted">לא היה תרגול בימים האלה.</p>`;
  return `<table class="data act-day-table"><thead><tr><th>יום</th><th>תרגילים</th><th>נכונות</th><th>זמן</th><th title="בחנים ומבחנים שהוגשו">מבחנים</th></tr></thead><tbody>${days.map(d =>
    `<tr><td>${shortDate(d.day)}</td><td>${d.answers}</td><td>${percent(d.correct, d.answers)}</td><td>${minutes(d.minutes)}</td><td>${d.tests || "—"}</td></tr>`).join("")}</tbody></table>`;
}

/* ---------- the students as cards (progress.py class_students): the week, the investment and the readiness; a tap opens the rest ---------- */

const level = n => n >= 80 ? "hi" : n >= 50 ? "mid" : n > 0 ? "lo" : "none";
const investWord = n => n >= 80 ? "השקעה גבוהה" : n >= 50 ? "השקעה בינונית" : n > 0 ? "השקעה נמוכה" : "לא תרגל/ה השבוע";
const readyOf = c => c.test?.forecast ? c.test.forecast.grade : null;
const SORTS = [["attention", "צריכים תשומת לב"], ["investment", "השקעה"], ["readiness", "מוכנות"], ["name", "שם"]];
function sorted(list) {
  const by = { investment: c => -c.investment.score, readiness: c => -(readyOf(c) ?? -1), name: c => c.email,
    attention: c => Math.min(c.investment.score, readyOf(c) ?? 100) };
  const key = by[chosen.sort] || by.attention;
  return [...list].sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : a.email.localeCompare(b.email)));
}

export function card(c, i) {
  const w = c.week, inv = c.investment.score, ready = readyOf(c);
  const top = Math.max(1, ...w.daily.map(d => d.answers));
  return `<li><button type="button" class="st-card" data-card="${i}" aria-label="${esc(`${c.email}: ${investWord(inv)} ${inv}${ready !== null ? `, ציון צפוי ${ready}` : ""}`)}">
    <span class="st-head"><b dir="ltr">${first(c.email)}</b>${!c.signed_in ? `<span class="tag">לא נכנס/ה</span>` : ""}${c.behind ? `<span class="tag late">⏰ ${c.behind} בפיגור</span>` : ""}${c.joined ? `<span class="tag st-joined">הצטרף/ה ב־${shortDate(c.joined)}</span>` : ""}</span>
    <span class="st-scores">
      <span class="st-score lv-${level(inv)}"><b>${inv}</b><small>השקעה</small></span>
      <span class="st-score lv-${ready === null ? "none" : level(ready)}"><b>${ready ?? "—"}</b><small>${ready === null ? "אין מבחן קרוב" : "מוכנות (ציון צפוי)"}</small></span>
    </span>
    <span class="st-week"><span>${w.answers} תרגילים · ${percent(w.correct, w.answers)} נכון · ${minutes(w.minutes)} · ${w.days}/7 ימ׳</span>
      <span class="act-bars" aria-hidden="true">${w.daily.map(d => `<i style="height:${d.answers ? Math.max(8, Math.round(100 * d.answers / top)) : 0}%"></i>`).join("")}</span></span>
    ${c.tests?.[0] ? `<span class="st-last-test">📝 ${esc(c.tests[0].title)} · ${shortDate(c.tests[0].date)}: <b>${dash(c.tests[0].grade)}</b></span>` : ""}
  </button></li>`;
}

function cardsPage(data) {
  if (!data.students.length) return `<p class="muted">אין עדיין תלמידים בכיתה.</p>`;
  const list = data.students, active = list.filter(c => c.week.answers || c.week.tests).length;
  const avg = xs => xs.length ? Math.round(xs.reduce((a, b) => a + b, 0) / xs.length) : null;
  const readies = list.map(readyOf).filter(x => x !== null);
  const shown = sorted(list);
  return `<div class="st-summary" id="st-summary">
      <span><b>${active}/${list.length}</b><small>תרגלו השבוע</small></span>
      <span><b>${avg(list.map(c => c.investment.score)) ?? "—"}</b><small>השקעה ממוצעת</small></span>
      <span><b>${avg(readies) ?? "—"}</b><small>${data.test ? `מוכנות ממוצעת · מבחן ${data.test.days_left === 0 ? "היום" : `בעוד ${data.test.days_left} ימים`}` : "אין מבחן קרוב"}</small></span></div>
    <p class="st-sort"><label for="st-sort">מיון</label> <select id="st-sort">${SORTS.map(([id, label]) => `<option value="${id}"${id === chosen.sort ? " selected" : ""}>${label}</option>`).join("")}</select></p>
    <ul class="plain st-cards" id="st-cards">${shown.map(c => card(c, list.indexOf(c))).join("")}</ul>
    <p class="muted legend">השקעה (0–100) ב־7 הימים האחרונים: ימים פעילים (5 = 40), זמן (90 דק׳ = 35), תרגילים (70 = 25). מוכנות: הציון הצפוי במבחן הקרוב.</p>`;
}

/** The student's sheet. With `classId` (the teacher's view) it ends with the student's parents: who follows them, add one, remove one. */
export function detailSheet(c, data, { classId = null } = {}) {
  const inv = c.investment, t = c.test, w = c.week, tg = inv.targets;
  const part = (key, label, value, unit) => `<li><span class="grow">${label}: <b>${value}</b>${unit} מתוך ${tg[key].target}${unit}</span><b>${inv.parts[key]}/${tg[key].points}</b></li>`;
  const STATES = { completed: "✓ הושלם", learning: "◐ בלמידה", not_started: "○ לא התחיל/ה" };
  const layer = document.createElement("div");
  layer.className = "mx-layer fb-layer st-layer";
  layer.innerHTML = `<div class="mx-scrim" data-close></div>
    <div class="mx-sheet" role="dialog" aria-modal="true" aria-labelledby="st-title">
      <div class="mx-shtop"><h3 id="st-title" dir="ltr">${esc(c.email)}</h3><div class="mx-shacts"><button type="button" class="mx-x" data-close aria-label="סגירה">✕</button></div></div>
      ${!c.signed_in ? `<p class="muted">עוד לא נכנס/ה לאפליקציה.</p>` : ""}
      <h4>השקעה: ${inv.score} · ${investWord(inv.score)}</h4>
      <ul class="plain st-parts">${part("days", "ימים פעילים", w.days, "")}${part("minutes", "זמן תרגול", w.minutes, " דק׳")}${part("answers", "תרגילים", w.answers, "")}</ul>
      <h4>מוכנות למבחן</h4>
      ${t ? `<p>${t.forecast ? `ציון צפוי <b>${t.forecast.grade}</b> <span class="muted">(טווח ${t.forecast.low}–${t.forecast.high}, לפי ${t.forecast.answers} תשובות)</span>` : "אין עדיין מספיק נתונים לציון צפוי."}</p>
        <ul class="plain st-parts"><li><span class="grow">שליטה בחומר המבחן</span><b>${dash(t.mastery)}${t.mastery === null ? "" : "%"}</b></li>
          <li><span class="grow">מבחני תרגול: הטוב ביותר${t.practices ? ` (${t.practices})` : ""}</span><b>${dash(t.practice)}</b></li>
          <li><span class="grow">סימולציות: הטובה ביותר${t.simulations ? ` (${t.simulations})` : ""}</span><b>${dash(t.simulation)}</b></li>
          <li><span class="grow">מדד המוכנות</span><b>${t.readiness.number} · ${esc(t.readiness.label)}</b></li></ul>` : `<p class="muted">עוד לא נקבע מבחן קרוב לכיתה.</p>`}
      <h4>מבחנים שהוגשו ב־30 הימים האחרונים</h4>
      ${(c.tests || []).length ? `<ul class="plain st-parts st-tests" id="st-tests">${c.tests.map(t => `<li><span class="grow">${esc(t.title)} · ${t.questions} שאלות · ${shortDate(t.date)}${
        (t.lessons || []).length ? `<br><span class="muted">${t.lessons.map(l => `${fmt(l.name)} ${l.right}/${l.total}${l.closed ? " ✓" : ""}`).join(" · ")}</span>` : ""}</span><b>${dash(t.grade)}</b></li>`).join("")}</ul>`
        : `<p class="muted">לא הוגשו מבחנים.</p>`}
      <h4>7 הימים האחרונים</h4>${dayTable(c.week.daily.length ? { daily: c.week.daily } : { daily: [] })}
      <p class="muted">מתחילת השנה: ${c.total.answers} תרגילים, ${minutes(c.total.minutes)}${c.last_day ? ` · פעילות אחרונה ${shortDate(c.last_day)}` : ""}</p>
      <h4>שיעורים: ${c.completed} מתוך ${c.lessons.length} הושלמו${c.behind ? ` · ${c.behind} בפיגור` : ""}</h4>
      <ul class="plain st-lessons">${[...c.lessons.filter(l => l.behind), ...c.lessons.filter(l => !l.behind && l.state !== "not_started")].map(l =>
        `<li class="${l.behind ? "behind" : ""}"><span class="grow">${fmt(l.name)}${l.behind ? ` <span class="warn">⏰ בפיגור</span>` : ""}</span>
        <span class="muted">${STATES[l.state]}${l.state === "learning" ? ` · ${l.percent}%` : ""}</span></li>`).join("")}</ul>
      ${(() => { const rest = c.lessons.filter(l => !l.behind && !l.catch_up && l.state === "not_started"); return rest.length ? `<p class="muted">עוד ${rest.length} שיעורים שלא התחילו (ושעוד לא הגיע מועדם).</p>` : ""; })()}
      ${c.catch_up ? `<p class="st-catchup" id="st-catchup">📚 השלמות מלפני שהצטרף/ה (${shortDate(c.joined)}): ${c.catch_up.done} מתוך ${c.catch_up.total} הושלמו · לא נספרות כפיגור</p>` : ""}
      ${classId ? `<h4>👪 הורים</h4><div id="st-parents"><p class="muted">טוענים…</p></div>` : ""}
    </div>`;
  document.body.append(layer);
  const close = () => { layer.remove(); document.removeEventListener("keydown", onKey); };
  const onKey = e => { if (e.key === "Escape") close(); };
  layer.addEventListener("click", e => { if (e.target.closest("[data-close]")) close(); });
  document.addEventListener("keydown", onKey);
  layer.querySelector(".mx-x").focus();
  if (classId) parentsBox(layer.querySelector("#st-parents"), classId, c.email);
}

/** The student's parents in the teacher's sheet (parents.py): each with ✕, and an email to add. A parent signs in with that email and
 *  sees this student's card only. */
async function parentsBox(box, classId, student, message = "", error = "") {
  const url = `/api/classes/${classId}/parents`, again = (m, e) => parentsBox(box, classId, student, m, e);
  let data;
  try { data = await api(`${url}?student=${encodeURIComponent(student)}`); } catch (e) { box.innerHTML = `<p class="error" role="alert">${esc(e.message)}</p>`; return; }
  box.innerHTML = `${data.parents.length ? `<ul class="plain st-parts" id="st-parent-list">${data.parents.map(p =>
      `<li><span class="grow" dir="ltr">${esc(p.email)}</span><button type="button" class="st-unparent" data-unparent="${esc(p.email)}" aria-label="הסרת ${esc(p.email)}">✕</button></li>`).join("")}</ul>`
      : `<p class="muted">עוד לא נוסף הורה.</p>`}
    <form id="st-parent-add" class="st-parent-add"><label for="st-parent-email" class="mx-sr">מייל של הורה</label>
      <input id="st-parent-email" type="email" dir="ltr" required autocomplete="off" placeholder="parent@gmail.com">
      <button type="submit">הוספת הורה</button></form>
    ${error ? `<p class="error" role="alert">${esc(error)}</p>` : ""}${message ? `<p role="status">${esc(message)}</p>` : ""}
    <p class="muted">ההורה נכנס/ת עם המייל הזה (חשבון Google) ורואה רק את הכרטיס של התלמיד/ה: השקעה, התקדמות ומבחנים. בלי אפשרות לשנות דבר.</p>`;
  box.querySelector("#st-parent-add").addEventListener("submit", async e => {
    e.preventDefault();
    const email = box.querySelector("#st-parent-email").value.trim();
    try { await api(url, { method: "POST", body: { student, email } }); await again(`${email} נוסף/ה.`); }
    catch (err) { await again("", err.message); }
  });
  box.querySelectorAll("[data-unparent]").forEach(b => b.addEventListener("click", async () => {
    try { await api(`${url}?student=${encodeURIComponent(student)}&parent=${encodeURIComponent(b.dataset.unparent)}`, { method: "DELETE" }); await again(`${b.dataset.unparent} הוסר/ה.`); }
    catch (err) { await again("", err.message); }
  }));
}

async function showStudents(classId) {
  await swr(`/api/classes/${classId}/students`, data => {
    const here = document.getElementById("students-view");
    if (!here || chosen.view !== "students") return;
    const draw = () => {
      here.innerHTML = cardsPage(data);
      here.querySelector("#st-sort")?.addEventListener("change", e => { chosen.sort = e.target.value; draw(); });
      here.querySelectorAll("[data-card]").forEach(b => b.addEventListener("click", () => detailSheet(data.students[Number(b.dataset.card)], data, { classId })));
    };
    draw();
  });
}

async function showActivity(classId) {
  const slot = document.getElementById("activity-view");
  if (!slot) return;
  await swr(`/api/classes/${classId}/activity?days=${chosen.days}`, data => {
    const here = document.getElementById("activity-view");
    if (!here || chosen.view !== "activity") return;
    here.innerHTML = `<div class="subtabs" id="act-range" role="group" aria-label="טווח">${[7, 14, 30].map(n =>
        `<button type="button" data-days="${n}" aria-pressed="${n === data.days}">${n} ימים</button>`).join("")}</div>
      <p class="muted act-note">תרגילים: כל תשובה בתרגול, בסבבים ובחזרה. הזמן הוא הערכה לפי הפערים בין התשובות (עד 3 דקות לתשובה, הפסקה של יותר מ־5 דקות לא נספרת), ובבחנים ובמבחנים מההתחלה ועד ההגשה.</p>
      ${activityTable(data)}`;
    here.querySelector("#act-range").addEventListener("click", e => {
      const n = Number(e.target.closest("[data-days]")?.dataset.days);
      if (n && n !== chosen.days) { chosen.days = n; showActivity(classId); }
    });
    here.querySelectorAll("[data-open-student]").forEach(b => b.addEventListener("click", () => {
      const rowEl = here.querySelector(`[data-days="${b.dataset.openStudent}"]`), open = rowEl.hidden;
      rowEl.hidden = !open;
      b.setAttribute("aria-expanded", String(open));
    }));
  });
}

function page(ctx, classes, data) {
  const periodTabs = chosen.view !== "lessons" ? "" : `<div class="subtabs" id="period-tabs" role="group" aria-label="תקופה">${data.periods.map(p =>
    `<button type="button" data-period="${p.id}" aria-pressed="${p.id === data.period}">${p.label}${p.current ? " (עכשיו)" : ""}</button>`).join("")}</div>`;
  const body = chosen.view === "students" ? `<div id="students-view"><p class="muted">טוענים…</p></div>`
    : chosen.view === "readiness" ? readiness(data) : chosen.view === "activity" ? `<div id="activity-view"><p class="muted">טוענים…</p></div>` : lessonsView(data);
  ctx.draw(`${ctx.tabs("progress")}<section id="progress"><h2>התקדמות</h2>
    ${classes.length > 1 ? `<label for="class-pick">כיתה</label><select id="class-pick">${classes.map(c => `<option value="${c.id}"${c.id === data.class.id ? " selected" : ""}>${esc(c.name)}</option>`).join("")}</select>` : `<p class="muted">${esc(data.class.name)}</p>`}
    <div class="subtabs" id="view-tabs" role="group" aria-label="תצוגה">${VIEWS.map(([id, label]) => `<button type="button" data-view="${id}" aria-pressed="${id === chosen.view}">${label}</button>`).join("")}</div>
    ${periodTabs}${body}</section>`);
  ctx.wire();
  document.getElementById("class-pick")?.addEventListener("change", e => show(ctx, Number(e.target.value), null));
  document.getElementById("view-tabs").addEventListener("click", e => {
    const view = e.target.closest("[data-view]")?.dataset.view;
    if (view) { chosen.view = view; page(ctx, classes, data); }                       // the same data, another view
  });
  if (chosen.view === "activity") showActivity(data.class.id);
  if (chosen.view === "students") showStudents(data.class.id);
  document.getElementById("period-tabs")?.addEventListener("click", e => {
    const period = Number(e.target.closest("[data-period]")?.dataset.period);
    if (period) show(ctx, data.class.id, period);
  });
}

/** Open the progress tab for `classId` (the one last looked at, or the first, when not given). */
export async function show(ctx, classId = null, period = null) {
  const classes = await api("/api/teaching");
  if (!classes.length) {
    ctx.draw(`${ctx.tabs("progress")}<section id="progress"><h2>התקדמות</h2><section class="card"><p class="muted">עוד לא שייכו אותך ככיתה. מנהל הכיתות קובע מי מלמד/ת כל כיתה.</p></section></section>`);
    return ctx.wire();
  }
  const id = classes.some(c => c.id === (classId ?? chosen.classId)) ? (classId ?? chosen.classId) : classes[0].id;
  if (id !== chosen.classId || (classId !== null && period === null)) chosen.period = null;
  chosen = { ...chosen, classId: id, period: period ?? chosen.period };
  await swr(`/api/classes/${id}/progress${chosen.period ? `?period=${chosen.period}` : ""}`, data => page(ctx, classes, data));
}
