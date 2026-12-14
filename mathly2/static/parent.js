// The parent's screen (parents.py): each child the teacher linked to this parent, with the same card the teacher sees in each of the
// child's classes (investment, the last 7 days, readiness for the nearest test, the tests handed in, the lessons). Read only.
import { swr } from "./api.js";
import { esc } from "./math.js";
import { card, detailSheet } from "./teacher_progress.js";
import { shortDate } from "./ui.js";

function childBlock(child, cards) {
  const name = esc(child.email.split("@")[0]);
  if (!child.classes.length) return `<section class="card parent-child"><h3 dir="ltr">${name}</h3><p class="muted">עוד לא בכיתה באפליקציה.</p></section>`;
  return `<section class="card parent-child"><h3 dir="ltr">${name}</h3>${child.classes.map(k => {
    cards.push({ card: k.card, data: k });
    return `<p class="muted">${esc(k.class.name)}${k.test ? ` · מבחן ${k.test.days_left === 0 ? "היום" : `ב־${shortDate(k.test.date)} (עוד ${k.test.days_left} ימים)`}` : ""}</p>
      <ul class="plain st-cards">${card(k.card, cards.length - 1)}</ul>`;
  }).join("")}</section>`;
}

export async function show(me, draw) {
  await swr("/api/parent/children", data => {
    const cards = [];
    const body = data.children.length ? data.children.map(c => childBlock(c, cards)).join("")
      : `<section class="card"><p class="muted">עוד לא קושרת לתלמיד/ה. המורה מוסיף/ה את המייל שלך בכרטיס של התלמיד/ה.</p></section>`;
    draw(`<section id="parent"><h2>ההתקדמות של הילד/ה</h2>${body}
      <p class="muted legend">השקעה (0–100) ב־7 הימים האחרונים: ימים פעילים (5 = 40), זמן (90 דק׳ = 35), תרגילים (70 = 25). מוכנות: הציון הצפוי במבחן הקרוב. לחיצה על הכרטיס פותחת את הפירוט.</p></section>`);
    document.querySelectorAll("#parent [data-card]").forEach(b => b.addEventListener("click", () => {
      const { card: c, data: k } = cards[Number(b.dataset.card)];
      detailSheet(c, k);
    }));
  });
}
