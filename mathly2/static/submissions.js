// "הגשות": every assignment from the student's teachers, grouped by state, and (on a phone) the switch for notifications.
import { api, swr } from "./api.js";
import { aiChips, assignmentHref, assignmentState } from "./home.js";
import * as aiSheet from "./ai_sheet.js";
import { esc, fmt } from "./math.js";
import * as notifications from "./notifications.js";
import { shortDate, tabs } from "./ui.js";

/** The groups, in the order a student needs them: what to do first, then what waits, then what is done. */
const GROUPS = [
  { id: "new", title: "חדשות: עוד לא הוגשו", states: ["not_handed", "not_done"] },
  { id: "returned", title: "הוחזרו לתיקון", states: ["returned"] },
  { id: "waiting", title: "הוגשו וממתינות לבדיקה", states: ["handed_in"] },
  { id: "checked", title: "נבדקו", states: ["graded", "done"] },
];

function item(a) {
  const s = assignmentState(a);
  const note = a.teacher_note ? `<span class="muted gr-note">הערת המורה: ${fmt(a.teacher_note)}</span>` : "";
  return `<li data-assignment="${a.id}" data-state="${esc(a.state)}"><a href="${assignmentHref(a)}"><b>${fmt(a.title)}</b></a>
    <span class="muted">${esc(a.class.name)} · עד ${shortDate(a.due_date)}</span><span class="tag st-${esc(a.state)}"><span aria-hidden="true">${s.symbol}</span> ${s.word}</span>${note}</li>`;
}

export const show = view => swr("/api/assignments", list => draw(view, list));

/** What the student saved from the teacher's WhatsApp (share.js): each homework with its exercises solved, and the way to add one. */
async function fromWhatsApp() {
  const box = document.getElementById("from-whatsapp");
  if (!box) return;
  let rows = [];
  try { rows = await api("/api/shared"); } catch { /* the list waits for the migration: only the way to add one */ }
  box.innerHTML = `<h3>📩 מהמורה בוואטסאפ</h3>
    ${rows.length ? `<ul class="plain assignments" id="shared-list">${rows.map(r => `<li data-shared="${esc(r.id)}"><a href="#/shared/${encodeURIComponent(r.id)}"><b>${fmt(r.title)}</b></a>
      <span class="muted">${r.exercises ? `${r.done}/${r.exercises} תרגילים${r.average !== null ? ` · ממוצע ${r.average}` : ""}` : "תזכורת"}${r.due_date ? ` · עד ${shortDate(r.due_date)}` : ""}</span>
      ${r.exercises && r.done === r.exercises ? `<span class="tag st-mastered"><span aria-hidden="true">✓</span> הושלם</span>` : r.days_left !== null && r.days_left < 0 ? `<span class="tag st-learning">⚠ עבר</span>` : ""}</li>`).join("")}</ul>` : ""}
    <p><a class="button" href="#/share" id="share-add-link">➕ הוספה מהודעה של המורה</a></p>
    ${rows.length ? "" : `<p class="muted">דף עבודה, שיעורי בית או חומר למבחן שהמורה שלחה בוואטסאפ: משתפים אותם ל"לומדים בכיף" ופותרים כאן בלוח.</p>`}`;
}

function draw(view, list) {
  const groups = GROUPS.map(g => ({ ...g, items: list.filter(a => g.states.includes(a.state)) })).filter(g => g.items.length);
  const whatsapp = `<section class="card" id="from-whatsapp"></section>`;         // first when Mathly's teachers gave nothing
  view(`${tabs("submissions")}<p class="act-row one" id="photoq-slot" hidden></p>${groups.length ? "" : whatsapp}<section class="card" id="submissions"><h2>הגשות</h2>
    ${groups.length ? groups.map(g => `<section class="group" id="group-${g.id}" data-group="${g.id}"><h3>${g.title} <span class="tab-count">${g.items.length}</span></h3>
      <ul class="plain assignments">${g.items.map(item).join("")}</ul></section>`).join("")
      : `<p class="muted" id="no-assignments">המורים עוד לא נתנו משימות.</p>`}</section>
    ${groups.length ? whatsapp : ""}
    <section class="card" id="notifications" hidden></section>`);
  fromWhatsApp();
  notifications.setup(document.getElementById("notifications"));
  // the photographed question (photoq.js) lives here since home became simple: a question photographed, solved on the board, graded
  // without the AI key: the older photo help (a photo the teacher sends to the AI), as home had it
  import("./photoq.js").then(m => m.available()).then(async on => {
    const slot = document.getElementById("photoq-slot");
    if (!slot) return;
    if (on) slot.innerHTML = `<a class="act" id="home-photoq" href="#/photoq"><span aria-hidden="true">📸</span><b>צילום שאלה</b><small>מצלמים שאלה, פותרים בלוח ומקבלים ציון ומשוב</small></a>`;
    else {
      const chips = aiChips(await aiSheet.status());
      if (!chips) return;
      slot.innerHTML = chips;
      slot.querySelector("#ai-new")?.addEventListener("click", () => aiSheet.open());
      slot.querySelectorAll("[data-ai-open]").forEach(b => b.addEventListener("click", () => aiSheet.open({ id: b.dataset.aiOpen })));
    }
    slot.hidden = false;
  }).catch(() => {});
}
