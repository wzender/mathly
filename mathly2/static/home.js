// The student's home for a subject, as small as it gets (16.12.2026): (1) one button to practise a skill of the path, in the lesson the
// curriculum has for today; (2) with a test 14 days away or closer, its readiness, which opens the test's plan with how far the student got
// (plansheet.js). The rest moved: the stars and "איך מעלים את הציון" to the test's page (testcard.js), the week's investment to the grades
// tab, the lessons' rounds and catch-ups to the העמקה tab (path.js). The helpers below are shared with those screens.
import { api, swr } from "./api.js";
import * as aiSheet from "./ai_sheet.js";
import { esc, fmt } from "./math.js";
import { backToSubjects, daysText, forSubject, shortDate, tabs } from "./ui.js";

/* ---------- the nearest test: the readiness number, and the two ways to raise it ---------- */

const SEEN = "mathly2.readiness.";
/** The number the student saw last time for this test (to count up from it), and remember the new one. */
function lastSeen(test) {
  let before = null;
  try { before = Number(localStorage.getItem(SEEN + test.id)); localStorage.setItem(SEEN + test.id, String(test.readiness.number)); } catch { /* private window */ }
  return Number.isFinite(before) && before !== null && before < test.readiness.number ? before : null;
}

/** The readiness number as a level meter: the number (counting up when it grew since the last visit), its level, the bar, and the
 *  points to the next level. */
export function readinessMeter(test) {
  const r = test.readiness, from = lastSeen(test);
  return `<div class="readiness" data-readiness data-from="${from ?? ""}" data-to="${r.number}">
    <p class="rd-top"><b class="rd-num" aria-hidden="true">${from ?? r.number}</b><span><span class="rd-label">מוכנות למבחן · <b>${esc(r.label)}</b></span>
      ${from !== null ? `<span class="rd-up" aria-hidden="true">+${r.number - from}</span>` : ""}
      <br><span class="muted rd-next">${r.next ? `עוד ${r.next.left} לרמה "${esc(r.next.name)}"` : "הגעתם לרמה הגבוהה ביותר! 🏆"}</span></span></p>
    <div class="bar rd-bar" role="progressbar" aria-label="מוכנות למבחן: ${r.number} מתוך 100, ${esc(r.label)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${r.number}">
      <i style="width:${from ?? r.number}%"></i>${r.next ? `<s style="inset-inline-start:${r.next.at}%" aria-hidden="true"></s>` : ""}</div></div>`;
}

/* ---------- the forecast grade as a game (forecast.py): "placement" until enough answers, then a league with the next one to reach ---------- */

const FORECAST_SEEN = "mathly2.forecast.";
/** What this device showed last for the test: {grade, league (-1 while placing), done}, or null. An old plain number still reads. */
function seenOf(testId) {
  try {
    const kept = localStorage.getItem(FORECAST_SEEN + testId);
    if (kept === null) return null;
    const value = JSON.parse(kept);
    return typeof value === "number" ? { grade: value, league: null, done: null } : value;
  } catch { return null; }
}
function remember(testId, state) { try { localStorage.setItem(FORECAST_SEEN + testId, JSON.stringify(state)); } catch { /* private window */ } }

/** What to show now, and remember it: the league held through a small dip (forecast.py KEEP), whether it went up or was just revealed,
 *  and where the count-up starts (only up: a drop is shown as it is). */
function forecastState(f, testId) {
  const before = seenOf(testId);
  if (f.placement) {
    remember(testId, { grade: f.grade, league: -1, done: f.placement.done });
    const from = before?.league === -1 && before.done < f.placement.done ? before.done : null;
    return { placing: true, from };
  }
  let league = f.league;
  if (before?.league > league && f.grade >= f.leagues[before.league].at - f.keep) league = before.league;
  remember(testId, { grade: f.grade, league, done: f.answers });
  const shown = before && before.league !== null && before.league >= 0;
  return { placing: false, league, revealed: before?.league === -1, up: shown && league > before.league,
           from: shown && before.grade < f.grade ? before.grade : null };
}

/** The forecast as the student sees it. `link`/`days`: the home strip's top row is a link to the test's page with the days left; `detail`:
 *  the test's page also shows the forecast grade's range. */
export function forecastMeter(f, testId, { id = "", compact = false, link = "", days = "", detail = false } = {}) {
  const st = forecastState(f, testId);
  const top = (inner) => link ? `<a class="strip-main" href="${link}">${inner}<span class="strip-more" aria-hidden="true">‹</span></a>` : `<div class="fc-top">${inner}</div>`;
  const when = days ? `📅 <span class="days">מבחן ${days}</span>` : "";
  if (st.placing) {
    const p = f.placement, left = p.need - p.done;
    return `<div class="readiness forecast placing${compact ? " compact" : ""}"${id ? ` id="${id}"` : ""} data-from="${st.from ?? ""}" data-to="${p.done}" data-min="0" data-max="${p.need}">
      ${top(`<span class="fc-icon" aria-hidden="true">🔍</span><span class="grow"><span class="rd-label">מגלים את הליגה שלך</span>
        <small class="muted">${when}${when ? " · " : ""}עוד ${left} ${left === 1 ? "תשובה" : "תשובות"}</small></span>
        <span class="fc-count"><b class="rd-num">${st.from ?? p.done}</b>/${p.need}</span>`)}
      <div class="bar rd-bar fc-bar" role="progressbar" aria-label="מגלים את הליגה: ${p.done} מתוך ${p.need} תשובות" aria-valuemin="0" aria-valuemax="${p.need}" aria-valuenow="${p.done}"><i style="width:${100 * (st.from ?? p.done) / p.need}%"></i></div></div>`;
  }
  const L = f.leagues, now = L[st.league], next = L[st.league + 1];
  const min = now.at, max = next ? next.at : 100, pct = v => Math.max(0, Math.min(100, 100 * (v - min) / (max - min)));
  const cheer = st.revealed ? `🎉 נחשפה הליגה שלך: ${now.icon} ${now.name}!` : st.up ? `🎉 עליתם לליגת ${now.icon} ${now.name}!` : "";
  const toNext = next ? (f.grade >= next.at ? `כמעט בליגת ${next.icon} ${next.name}` : `עוד ${next.at - f.grade} לליגת ${next.icon} ${next.name}`) : "🏆 הליגה הגבוהה ביותר";
  return `<div class="readiness forecast league-${st.league}${compact ? " compact" : ""}"${id ? ` id="${id}"` : ""} data-league="${st.league}"
      data-from="${st.from ?? ""}" data-to="${f.grade}" data-min="${min}" data-max="${max}">
    ${cheer ? `<p class="fc-cheer" role="status">${cheer}</p>` : ""}
    ${top(`<span class="fc-icon" aria-hidden="true">${now.icon}</span><span class="grow"><span class="rd-label">ליגת ${now.name}${st.from !== null ? ` <span class="rd-up" aria-hidden="true">+${f.grade - st.from}</span>` : ""}</span>
      <small class="muted">${when}${when ? " · " : ""}${toNext}</small></span>`)}
    <div class="bar rd-bar fc-bar" role="progressbar" aria-label="ליגת ${now.name}${next ? `, ${toNext}` : ""}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(pct(f.grade))}"><i style="width:${pct(st.from ?? f.grade)}%"></i></div>
    ${detail ? `<p class="muted fc-detail">הליגה מתעדכנת אחרי כל סבב, תרגול ומבחן בחומר של המבחן: כל תשובה נכונה מקרבת לליגה הבאה.</p>` : ""}</div>`;
}

/** Count the number up from the last visit's and grow the bar with it. */
function countUp(root = document) {
  root.querySelectorAll(".readiness[data-from]:not([data-from=''])").forEach(meter => {
    const from = Number(meter.dataset.from), to = Number(meter.dataset.to), num = meter.querySelector(".rd-num"), bar = meter.querySelector(".rd-bar i");
    const min = Number(meter.dataset.min || 0), max = Number(meter.dataset.max || 100);                // a league's bar spans its own points
    const width = v => `${Math.max(0, Math.min(100, 100 * (v - min) / (max - min)))}%`;
    meter.dataset.from = "";
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { if (num) num.textContent = to; bar.style.width = width(to); return; }
    const start = performance.now(), time = 900;
    const frame = now => {
      const k = Math.min(1, (now - start) / time), v = Math.round(from + (to - from) * (1 - (1 - k) ** 3));
      if (num) num.textContent = v;
      bar.style.width = width(v);
      if (k < 1) requestAnimationFrame(frame); else meter.classList.add("grew");
    };
    requestAnimationFrame(frame);
  });
}
export { countUp };

/** The nearest test in one compact block (the home is one screen): the readiness number with its level and the days left (a link to the
 *  test's page, with all its tests and grades), the bar, and the two buttons that raise it, each with the most it can add now. */
export function testStrip(test, gaps = "") {
  if (test.forecast) return forecastStrip(test, gaps);
  const r = test.readiness, add = r.can_add, sim = test.simulation.open, from = lastSeen(test);
  return `<section class="strip test-strip" id="nearest-test" data-test="${test.id}">
    <div class="readiness" data-readiness data-from="${from ?? ""}" data-to="${r.number}">
      <a class="strip-main" href="#/test/${test.id}"><b class="rd-num" aria-hidden="true">${from ?? r.number}</b>
        <span class="grow"><span class="rd-label">מוכנות למבחן · <b>${esc(r.label)}</b>${from !== null ? ` <span class="rd-up" aria-hidden="true">+${r.number - from}</span>` : ""}</span>
          <small class="muted">📅 <span class="days">מבחן ${daysText(test.days_left)}</span>${r.next ? ` · עוד ${r.next.left} לרמה "${esc(r.next.name)}"` : " · 🏆"}</small></span>
        <span class="strip-more" aria-hidden="true">‹</span></a>
      <div class="bar rd-bar" role="progressbar" aria-label="מוכנות למבחן: ${r.number} מתוך 100, ${esc(r.label)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${r.number}"><i style="width:${from ?? r.number}%"></i></div></div>
    ${gaps}<div class="test-btns"><a class="test-btn" id="home-practice" href="#/test/${test.id}/practice">📝 מבחן תרגול${add.practice ? ` <small>+${add.practice}</small>` : ""}</a>
      <a class="test-btn sim" id="home-sim" href="#/sim/${test.id}${sim ? `/${esc(sim)}` : ""}">⏱ ${sim ? "להמשיך סימולציה" : "מבחן סימולציה"}${add.simulation && !sim ? ` <small>+${add.simulation}</small>` : ""}</a></div></section>`;
}

/* ---------- the nearest test: the forecast grade and the days left, as big as the screen allows ---------- */

/** How close the test is, for the pressure: the words, the icon and how many rounds today's mission asks for. */
export function phaseOf(days) {
  if (days <= 0) return { id: "today", icon: "💪", text: "המבחן היום! בהצלחה", rounds: 0 };
  if (days <= 3) return { id: "sprint", icon: "🚀", text: "ספרינט אחרון!", rounds: 3 };
  if (days <= 7) return { id: "hot", icon: "🔥", text: "שבוע אחרון", rounds: 2 };
  if (days <= 14) return { id: "warm", icon: "⏳", text: "שבועיים אחרונים", rounds: 1 };
  return { id: "calm", icon: "📅", text: "יש זמן להתכונן", rounds: 1 };
}

/** Stars in halves as text: "3½", "½", "5". */
export function starText(value) {
  const whole = Math.floor(value + 1e-9), frac = Math.round((value - whole) * 2) ? "½" : "";
  return `\u2066${whole || !frac ? whole : ""}${frac}\u2069`;           // isolated left to right: "8½" stays "8½" in Hebrew text
}

/** A change in stars with its sign, kept left to right: "−1", "+½". */
export const starChange = n => `\u2066${n < 0 ? "−" : "+"}${starText(Math.abs(n)).replace(/[\u2066\u2069]/g, "")}\u2069`;

/** Five stars, each filled by how much of it is left (a half star is half filled). */
export function starRow(value, id = "") {
  const one = i => `<span class="gstar"><i style="width:${Math.round(100 * Math.max(0, Math.min(1, value - i)))}%">★</i>★</span>`;
  return `<span class="stars-row"${id ? ` id="${id}"` : ""} aria-hidden="true">${Array.from({ length: 5 }, (_, i) => one(i)).join("")}</span>`;
}

/** The nearest test as the home's hero: the days left and five stars (forecast.stars: five when the test is set, the daily mission keeps
 *  them, a day without it loses half a star, a star in the last week, and every two rounds beyond the mission give half a star back). Beside
 *  them, what today decides: "✓ נשמרו" once today's mission is done, else what tomorrow costs without it. No grade here: the forecast
 *  grade is on the test's page. The closer the test, the stronger the colours and the bigger the mission. */
function forecastStrip(test, gaps = "") {
  const f = test.forecast, sim = test.simulation.open, phase = phaseOf(test.days_left);
  const st = f.stars || { stars: 10, need: 0, done: 0, safe: true, at_risk: 0, bonus: 0 };
  const rounds = phase.rounds === 1 ? "סבב אחד" : `${phase.rounds} סבבים`;
  const plan = phase.id === "today" ? null : st.plan_today;              // the teacher set a practice test or a simulation for today
  const mission = phase.id === "today" ? "נשמו עמוק, אתם מוכנים יותר ממה שנדמה."
    : plan && plan.done ? `${plan.title} של היום הושלם ✓`
    : plan && !st.safe ? `היום: <b>${plan.title}</b> (או ${rounds})`
    : st.safe ? `משימת היום הושלמה ✓${st.bonus ? ` · ${starChange(st.bonus)} ★ על הסבבים הנוספים` : " · כל 2 סבבים נוספים מחזירים ½ ★"}` : `משימת היום: ${rounds}`;
  const side = phase.id === "today" ? ""
    : plan && !st.safe ? `<span class="fc-way fc-risk" id="home-way"><small>היום</small><b>${plan.kind === "simulation" ? "⏱" : "📝"}</b><small>${plan.title}</small></span>`
    : st.safe ? `<span class="fc-way fc-safe" id="home-way"><small>היום</small><b>✓</b><small>הכוכבים נשמרו</small></span>`
    : st.at_risk > 0 ? `<span class="fc-way fc-risk" id="home-way"><small>בלי המשימה</small><b>${starChange(-st.at_risk)} ★</b><small>${Math.min(st.done, st.need)}/${st.need} תשובות</small></span>`
    : `<span class="fc-way fc-risk" id="home-way"><small>משימת היום</small><b>${Math.min(st.done, st.need)}/${st.need}</b><small>תשובות</small></span>`;
  const days = test.days_left <= 0 ? "היום" : test.days_left === 1 ? "מחר" : test.days_left;
  const label = `המבחן ${daysText(test.days_left)}. ${starText(st.stars)} כוכבים מתוך 5. ${st.safe ? "הכוכבים נשמרו היום." : st.at_risk > 0 ? `בלי המשימה של היום יירדו ${starText(st.at_risk)} כוכבים.` : ""}`;
  return `<section class="strip test-strip fc-hero-strip phase-${phase.id}${!st.safe && st.at_risk > 0 ? " at-risk" : ""}" id="nearest-test" data-test="${test.id}" data-phase="${phase.id}">
    <a class="strip-main fc-hero" href="#/test/${test.id}" aria-label="${esc(label)}">
      <span class="fc-days" id="home-days"><b>${days}</b><small>${typeof days === "number" ? "ימים למבחן" : "המבחן"}</small></span>
      <span class="fc-stars" id="home-stars" data-stars="${st.stars}">${starRow(st.stars)}<small><b>${starText(st.stars)}</b> מתוך 5 כוכבים</small></span>
      ${side}</a>
    <p class="fc-mission" id="home-mission"${plan ? ` data-plan="${plan.kind}"` : ""}><span aria-hidden="true">${phase.icon}</span> <b>${phase.text}</b> · ${mission}</p>
    ${phase.id === "today" ? "" : `<button type="button" class="fc-improve" id="home-improve">📈 איך מעלים את הציון?${(f.boost?.gains || []).length ? ` <span class="imp-chip">עד <bdi dir="ltr">+${f.boost.gains.reduce((a, b) => a + b, 0)}</bdi></span>` : ""}</button>`}
    ${gaps ? `<hr class="fc-sep">${gaps}` : ""}
    <div class="test-btns"><a class="test-btn${plan?.kind === "practice" && !plan.done ? " planned" : ""}" id="home-practice" href="#/test/${test.id}/practice">📝 מבחן תרגול</a>
      <a class="test-btn sim${plan?.kind === "simulation" && !plan.done ? " planned" : ""}" id="home-sim" href="#/sim/${test.id}${sim ? `/${esc(sim)}` : ""}">⏱ ${sim ? "להמשיך סימולציה" : "מבחן סימולציה"}</a></div></section>`;
}

/** An assignment's state in a symbol and a word (never colour alone). */
export function assignmentState(a) {
  if (a.kind === "exercise_test") return a.state === "done" ? { symbol: "✓", word: `ציון ${a.grade}` } : a.overdue ? { symbol: "⚠", word: "באיחור" } : { symbol: "○", word: "עוד לא נעשה" };
  switch (a.state) {
    case "handed_in": return { symbol: "◐", word: a.late ? "הוגש באיחור" : "הוגש" };
    case "graded": return { symbol: "✓", word: `ציון ${a.grade}` };
    case "returned": return { symbol: "↩", word: "הוחזר לתיקון" };
    default: return a.overdue ? { symbol: "⚠", word: "באיחור" } : { symbol: "○", word: "לא הוגש" };
  }
}
export const assignmentHref = a => a.kind === "exercise_test" ? `#/exam/${a.test.id}/${a.test.number}` : `#/assignment/${a.id}`;

/** Home shows only the new assignments: those not handed in yet (or an exercise test not taken). The rest are in the "הגשות" tab. */
const isNew = a => a.state === "not_handed" || a.state === "not_done";

/** The new assignments as one button to the "הגשות" tab, with how many there are. */
function assignmentsChip(all) {
  const list = all.filter(isNew);
  if (!list.length) return "";
  const late = list.some(a => a.overdue);
  return `<a class="hchip${late ? " late" : ""}" id="assignments" data-count="${list.length}" href="#/submissions">📝 ${list.length === 1 ? "משימה חדשה" : `${list.length} משימות חדשות`}${late ? " ⚠" : ""}</a>`;
}

/** Photo help (STU-6), only for a class with the AI on: one button, and the latest request with its state when there is one. */
export function aiChips(ai) {
  if (!ai?.on) return "";
  const last = ai.requests[0];
  return `<span class="hchips-ai" id="ai-card"><button type="button" class="hchip" id="ai-new">📷 עזרה מתמונה</button>${last ? `<button type="button" class="hchip" data-ai-open="${esc(last.id)}"
    data-request="${esc(last.id)}">${esc(aiSheet.stateWord(last.state))}</button>` : ""}</span>`;
}

/* ---------- the lessons board: every lesson on one screen ---------- */

const starsText = n => "★".repeat(n) + "☆".repeat(3 - n);
const starsLabel = n => n === 3 ? "שלושה כוכבים, מושלם" : n === 0 ? "אין עדיין כוכבים" : n === 1 ? "כוכב אחד" : "שני כוכבים";
const plainText = text => String(text ?? "").replace(/\$/g, "");
export const roundHref = id => `#/round/${encodeURIComponent(id)}`;

function tile(l, next, kicker = "") {
  const isNext = l.id === next, perfect = l.stars === 3;
  const label = `שיעור ${l.number}: ${plainText(l.name)}. ${starsLabel(l.stars)}${l.behind ? `. להשלמה, היה אמור להסתיים ב־${shortDate(l.due_date)}` : ""}${l.round_open ? ". באמצע סבב" : ""}${isNext ? ". ממשיכים כאן" : ""}`;
  return `<a class="lnode s${l.stars}${perfect ? " perfect" : ""}${isNext ? " next" : ""}${l.behind ? " behind" : ""}" href="${roundHref(l.id)}" data-lesson="${esc(l.id)}" data-stars="${l.stars}"
      aria-label="${esc(label)}" title="${esc(plainText(l.name))}">
    <span class="disc" aria-hidden="true">${perfect ? "👑" : l.number}${l.behind ? `<i class="badge late">⏰</i>` : l.round_open ? `<i class="badge open">◐</i>` : ""}</span>
    <span class="lstars" aria-hidden="true">${starsText(l.stars)}</span><span class="lname" aria-hidden="true">${kicker ? `<small class="lkick">${kicker}</small><span class="ltext">${fmt(l.name)}</span>` : fmt(l.name)}</span></a>`;
}

/** The top: the stars collected, the lessons perfected, the streak and the daily goal, then the big play button for the next lesson. */
/** The questions of the closing-the-gaps test (rounds.py draw_gaps): 2 on each skill of each lesson behind, the earliest first, at most 30. */
export function gapQuestions(data) {
  const skills = Object.fromEntries((data.map?.lessons || []).map(l => [l.id, l.total || 0]));
  let n = 0;
  for (const l of data.behind || []) {
    const mine = 2 * (skills[l.id] || 0);
    if (n && n + mine > 30) break;
    n += mine;
  }
  return n;
}

/** Completing the lessons left (the closing-the-gaps test): how many and how many questions, and "עזרו לי להשלים"; with none, a line of
 *  praise. Inside the test's card (a way to raise the grade), or on its own without a test. */
export function gapsRow(data) {
  const behind = data.behind || [];
  if (!behind.length) return `<p class="fc-gaps-ok" id="home-gaps-ok">✓ אין מה להשלים · כל השיעורים בקצב</p>`;
  return `<a class="fc-gaps" id="home-gaps" href="#/gaps"><span class="grow"><b>${behind.length === 1 ? "שיעור אחד להשלמה" : `${behind.length} שיעורים להשלמה`}</b>
      <small>${gapQuestions(data)} שאלות · 90+ סוגר שיעור</small></span><span class="gaps-go">עזרו לי להשלים</span></a>`;
}

/** A student who joined mid-year (skills.catch_ups): once today's goal is reached, one lesson from before they joined, offered gently —
 *  one at a time, no count of what is left, never red. Nothing before the goal: the current material comes first. */
export function catchUpRow(data) {
  const next = data.catch_up?.next;
  if (!next || !data.map?.today?.reached) return "";
  return `<a class="fc-catch" id="home-catchup" href="${roundHref(next.id)}"><span class="catch-icon" aria-hidden="true">📚</span>
      <span class="grow"><small>המשימה של היום הושלמה! רוצה להשלים שיעור אחד מלפני שהצטרפת?</small><b>${fmt(next.name)}</b></span></a>`;
}

/** The week's investment (progress.investment: active days, minutes, answers; 0-100), folded: the score and a bar, and opened, what it
 *  is made of with each part's target. It shows effort, not ability: it climbs with every day of practice. */
export function investmentRow(data) {
  const inv = data.investment;
  if (!inv) return "";
  const w = inv.week, t = inv.targets, p = inv.parts;
  const part = (icon, label, have, key) => `<li><span aria-hidden="true">${icon}</span> ${label}: <b>${have}</b>/${t[key].target}
      <span class="muted">· ${p[key]}/${t[key].points} נק׳</span></li>`;
  const word = inv.score >= 80 ? "מצוין!" : inv.score >= 50 ? "בדרך הנכונה" : inv.score > 0 ? "כל יום נחשב" : "מתחילים היום";
  return `<details class="lfold invest" id="home-invest" data-score="${inv.score}"><summary><span class="grow">💪 השקעה השבוע: <b>${inv.score}</b>/100
      <small class="muted">${word}</small></span><span class="inv-bar" aria-hidden="true"><span style="width:${inv.score}%"></span></span></summary>
    <ul class="inv-parts">${part("📅", "ימים עם תרגול", w.days, "days")}${part("⏱", "דקות", w.minutes, "minutes")}${part("✏️", "תשובות", w.answers, "answers")}</ul>
    <p class="muted inv-note">7 הימים האחרונים. ההשקעה עולה עם כל יום של תרגול.</p></details>`;
}

/** The one gold button: the current lesson (or the round left open; without dates, the next lesson). */
export function playButton(map) {
  const open = map.lessons.find(l => l.round_open);
  const lesson = open || map.lessons.find(l => l.id === map.current) || map.lessons.find(l => l.id === map.next);
  return lesson ? `<a class="play act-lesson" id="play" href="${roundHref(lesson.id)}"><span class="play-icon" aria-hidden="true">▶</span>
      <span class="grow"><small>${open ? "להמשיך את הסבב" : lesson.id === map.current ? `השיעור הנוכחי${lesson.due_date ? ` · עד ${esc(shortDate(lesson.due_date))}` : ""}` : lesson.stars ? "לעוד כוכב" : "השיעור הבא"}</small><b>${fmt(lesson.name)}</b></span>
      <span class="lstars" aria-label="${starsLabel(lesson.stars)}">${starsText(lesson.stars)}</span></a>`
    : `<p class="all-perfect" id="play">👑 כל השיעורים מושלמים! אפשר להעמיק בלשונית העמקה.</p>`;
}

/** The lessons. With dates in the curriculum: the current lesson (the first whose date is today or later) on its own, and the lessons
 *  whose date has passed and the coming ones folded under it, each with how many there are (and how many are behind). Without dates:
 *  every lesson as a tile. */
export function board(map) {
  const played = map.lessons.find(l => l.round_open)?.id || map.current || map.next;      // the big button above already shows this one
  if (!map.lessons.length) return "";
  const tiles = list => `<div class="lesson-board">${list.map(l => tile(l, map.next)).join("")}</div>`;
  if (!map.lessons.some(l => l.when)) {                     // no dates: the row of six around the next lesson, the rest folded (one screen)
    const at = Math.max(0, map.lessons.findIndex(l => l.id === map.next)), from = Math.floor(at / 6) * 6;
    const row = map.lessons.slice(from, from + 6), rest = map.lessons.filter(l => !row.includes(l));
    return `<section class="lesson-groups" id="lessons-board" aria-label="השיעורים">${tiles(row)}
      ${rest.length ? `<details class="lfold" id="lessons-rest"><summary><span class="grow">שאר השיעורים (${rest.length})</span></summary>${tiles(rest)}</details>` : ""}</section>`;
  }
  const past = map.lessons.filter(l => l.when === "past"), later = map.lessons.filter(l => l.when === "later");
  const now = map.lessons.find(l => l.when === "current");
  const behind = past.filter(l => l.behind).length;
  const fold = (id, title, list, extra = "") => list.length ? `<details class="lfold" id="${id}"><summary><span class="grow">${title} (${list.length})</span>${extra}</summary>${tiles(list)}</details>` : "";
  return `<section class="lesson-groups" id="lessons-board" aria-label="השיעורים">
    ${now && now.id === played ? "" : now ? `<div class="lnow" id="lesson-now"><h2 class="lnow-title mx-sr">השיעור הנוכחי</h2>${tile(now, map.next, `השיעור הנוכחי · עד ${esc(shortDate(now.due_date))}`)}</div>`
          : `<p class="muted" id="lesson-now">כל התאריכים בתוכנית כבר עברו.</p>`}
    ${fold("lessons-past", "שיעורים שעברו", past, behind ? `<span class="lfold-late">⏰ ${behind} להשלמה</span>` : "")}
    ${fold("lessons-later", "השיעורים הבאים", later)}</section>`;
}

export const READY_DAYS = 14;                         // readiness shows on home from two weeks before the test

/** (1) The skill to practise now: of the lesson due today (skills.today_skill), else the path's next skill. */
function skillButton(data) {
  const t = data.today_skill, s = t || data.next_skill;
  if (!s) return `<p class="all-perfect" id="home-skill">👑 כל המיומנויות נשלטו! אפשר לחזור על שיעורים בלשונית העמקה.</p>`;
  const where = t ? `${t.lesson.current ? "הנושא עכשיו" : "ממשיכים"}: ${fmt(t.lesson.name)} · ${t.mastered}/${t.total} מיומנויות` : "המיומנות הבאה במסלול";
  return `<a class="play act-skill" id="home-skill" href="#/skill/${encodeURIComponent(s.id)}" data-skill="${esc(s.id)}">
      <span class="play-icon" aria-hidden="true">▶</span><span class="grow"><small>${where}</small><b>${fmt(s.name)}</b></span></a>`;
}

/** (2) The nearest test, when it is READY_DAYS days away or closer: the readiness, the days left and the plan's progress; tapped, the plan. */
function readinessBlock(test) {
  if (!test || test.days_left > READY_DAYS) return "";
  const r = test.readiness, days = planDays(test), sofar = days.filter(x => x.state !== "coming"), done = sofar.filter(x => x.done).length;
  return `<button type="button" class="ready-strip" id="home-ready" data-test="${test.id}" aria-haspopup="dialog"
      aria-label="מוכנות למבחן ${r.number} מתוך 100, ${esc(r.label)}. המבחן ${daysText(test.days_left)}. פתיחת התוכנית">
    <span class="rs-top"><b class="rs-num">${r.number}</b><span><b>מוכנות למבחן</b> · ${esc(r.label)}<br><small class="muted">📅 המבחן ${daysText(test.days_left)}</small></span>
      <span class="rs-more">התוכנית${sofar.length ? ` ${done}/${sofar.length}` : ""} ›</span></span>
    <span class="bar rd-bar" aria-hidden="true"><i style="width:${r.number}%"></i></span></button>
    ${todayRow(test, days.find(x => x.state === "today" || (x.day === todayIso() && x.done)))}`;
}

/** The days to the test as one plan (STU-1): on a day the teacher's plan (or the one made when the test was set) has a practice test or a
 *  simulation, that; on every other day the daily practice for the test (forecast.mission_rounds: a round of 10 answers a day, two in the
 *  last week, three in the last three days) in the test's lesson that adds the most to the forecast grade (forecast.boost). From the first
 *  day counted (forecast.daily_log, up to two weeks back) to the day before the test, each {day, kind, title, done, state, ...}. */
export const todayIso = () => new Date().toISOString().slice(0, 10);
const addDays = (iso, n) => new Date(Date.parse(`${iso}T00:00:00Z`) + n * 864e5).toISOString().slice(0, 10);
const daysBetween = (a, b) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 864e5);
const roundsText = n => n === 1 ? "סבב אחד" : `${n} סבבים`;
export const PLAN_ICON = { practice: "📝", simulation: "⏱", daily: "🎯" };

export function dailyPractice(test) {
  const best = test.forecast?.boost?.rounds?.[0]?.lesson;
  return test.lessons.find(l => l.id === best) || test.lessons[0] || null;
}

export function planDays(test, now = todayIso()) {
  const st = test.forecast?.stars, log = Object.fromEntries((st?.daily || []).map(x => [x.day, x]));
  const tests = Object.fromEntries((test.plan || []).map(i => [i.day, i]));
  const lesson = st ? dailyPractice(test) : null;
  const pf = test.proofs, made = pf ? Object.keys(pf.days).length : 0;
  let left = pf ? pf.pool - made : 0;                                       // proofs not given yet: a day without one needs one while any is left
  const start = [now, ...Object.keys(log), ...Object.keys(tests)].sort()[0], end = addDays(test.date, -1), rows = [];
  for (let day = start; day <= end; day = addDays(day, 1)) {
    const rounds = phaseOf(daysBetween(day, test.date)).rounds, t = tests[day];
    if (t) rows.push({ day, kind: t.kind, title: t.title, done: !!t.done });
    else if (lesson) {
      const x = log[day], proof = pf?.days[day] || null;
      const proofNeeded = !!pf && day >= pf.from && (!!proof || left-- > 0);
      const proofOk = !proofNeeded || proof?.state === "checked";
      rows.push({ day, kind: "daily", title: `תרגול למבחן: ${roundsText(rounds)}${proofNeeded ? " + שאלה כתובה" : ""}`, done: !!x?.ok && proofOk,
        roundsOk: !!x?.ok, need: rounds * 10, answers: x?.done ?? 0, lesson, proof, proofNeeded, proofOk });
    }
  }
  return rows.map(x => ({ ...x, state: x.done ? "done" : x.day === now ? "today" : x.day < now ? "missed" : "coming" }));
}

/** Where today's step of the plan starts: the practice test, the simulation or a round of the daily practice's lesson. */
export const stepHref = (test, step) => step.kind === "simulation" ? `#/sim/${test.id}${test.simulation?.open ? `/${esc(test.simulation.open)}` : ""}`
  : step.kind === "practice" ? `#/test/${test.id}/practice` : roundHref(step.lesson.id);

/** The day's written question, a proof or an exercise (realtests.daily_proof): made (or the one already made) on the server, then solved in its claim/reason table (photoq.js). */
export async function openProof(test, day, button) {
  if (button) button.disabled = true;
  try {
    const { id } = await api(`/api/tests/${test.id}/daily-proof`, { method: "POST", body: { day } });
    location.hash = `#/photoq/${id}`;
  } catch (e) {
    if (button) { button.disabled = false; button.title = e.message; }
    alert(e.message);
  }
}

/** A daily row's written question, in words: its grade when checked, else that it waits. */
export const proofText = x => !x.proofNeeded ? "" : x.proof?.state === "checked" ? `✍️ שאלה כתובה ✓ ${x.proof.grade ?? ""}`.trim() : "✍️ שאלה כתובה: עוד לא";

/** Under the readiness: today's step of the plan, straight to it, or that it is done. */
function todayRow(test, step) {
  if (!step) return "";
  const what = step.kind === "daily" ? `${step.title}` : step.title;
  if (step.done) return `<p class="daily-row ok" id="home-today" data-kind="${step.kind}" data-ok="1">✓ היום בתוכנית בוצע: ${what}</p>`;
  if (step.kind === "daily" && step.proofNeeded) {                // two parts today: the round(s) and the proof, each with its own button
    return `<div class="daily-row" id="home-today" data-kind="daily"><span aria-hidden="true">${PLAN_ICON.daily}</span>
      <span class="grow"><b>👉 היום בתוכנית: ${what}</b><small>${fmt(step.lesson.name)} · ${Math.min(step.answers, step.need)}/${step.need} תשובות · ${proofText(step)}</small></span>
      <span class="today-acts">${step.roundsOk ? `<span class="gaps-go ok" aria-label="הסבב בוצע">✓ סבב</span>` : `<a class="gaps-go" id="home-today-round" href="${stepHref(test, step)}">🎯 סבב</a>`}
        ${step.proofOk ? `<span class="gaps-go ok" aria-label="השאלה הכתובה נבדקה">✓ שאלה כתובה</span>` : `<button type="button" class="gaps-go" id="home-today-proof" data-proof-day="${step.day}">✍️ שאלה כתובה</button>`}</span></div>`;
  }
  return `<a class="daily-row" id="home-today" href="${stepHref(test, step)}" data-kind="${step.kind}"><span aria-hidden="true">${PLAN_ICON[step.kind]}</span>
      <span class="grow"><b>👉 היום בתוכנית: ${what}</b>${step.kind === "daily" ? `<small>${fmt(step.lesson.name)} · ${Math.min(step.answers, step.need)}/${step.need} תשובות</small>` : ""}</span>
      <span class="gaps-go">להתחיל</span></a>`;
}

export const show = view => swr([forSubject("/api/home"), "/api/assignments"], ([data, assignments]) => draw(view, data, assignments));

function draw(view, data, assignments) {
  const [first] = data.tests;
  const fresh = (assignments || []).filter(isNew);
  view(`${tabs("home", { submissions: fresh.length, late: fresh.some(a => a.overdue) })}${backToSubjects()}
    <section class="home-min" id="lesson-map">
      ${skillButton(data)}
      ${readinessBlock(first)}
    </section>`);
  document.getElementById("home-ready")?.addEventListener("click", () => import("./plansheet.js").then(m => m.open(first)));
  const proof = document.getElementById("home-today-proof");
  proof?.addEventListener("click", () => openProof(first, proof.dataset.proofDay, proof));
}
