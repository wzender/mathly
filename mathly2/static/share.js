// #/share: what the teacher sent in WhatsApp (a test, its material, homework or a worksheet), shared to Mathly from Android's share sheet (the
// manifest's share_target; the service worker keeps the text and files in the "mathly-share" cache) or pasted here. The pages are uploaded,
// the AI reads them into a draft (shared.py), the student checks it and saves: homework goes to הגשות and its exercises are solved on the
// board (photoq.js); a test, with its material, becomes a personal test on home.
// #/shared/<id>: a saved share: its pages and exercises, each opening on the board, with what was solved.
import { api } from "./api.js";
import { esc, fmt } from "./math.js";
import { pictureUrl, prepare, sendPicture } from "./media.js";
import { currentSubject, daysText, shortDate, tabs } from "./ui.js";

const SHARED = "mathly-share";
const FRESH = 10 * 60 * 1000;                        // what was shared longer ago than this is not offered again

/** What the service worker kept, read once: {text, files: [Blob]}, or null. */
async function taken() {
  try {
    if (!("caches" in window)) return null;
    const cache = await caches.open(SHARED);
    const data = await cache.match("/share/data");
    if (!data) return null;
    const { text = "", files = [], at = 0 } = await data.json();
    const blobs = [];
    for (const f of files) { const answer = await cache.match(f.path); if (answer) blobs.push(await answer.blob()); }
    for (const key of await cache.keys()) await cache.delete(key);
    return Date.now() - at < FRESH ? { text, files: blobs } : null;
  } catch { return null; }
}

const today = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const isPdf = blob => blob.type === "application/pdf";

export async function show(view) {
  const got = await taken();
  view(`${tabs("submissions")}<p><a class="back" href="#/submissions">‹ הגשות</a></p>
    <section class="card" id="share"><h2>📩 מהמורה</h2><div id="share-body"></div></section>`);
  const body = document.getElementById("share-body");
  if (got && (got.text || got.files.length)) return arrived(body, got);
  paste(body);
}

/** Nothing shared (or it was lost): paste the message or pick its files, with how to share next time. */
function paste(body) {
  body.innerHTML = `<p>המורה שלחה בוואטסאפ דף עבודה, שיעורי בית או חומר למבחן? הדביקו כאן את ההודעה או בחרו את הקבצים.</p>
    <form id="share-paste"><textarea id="share-text" rows="4" dir="auto" maxlength="4000" placeholder="הדביקו כאן את ההודעה"></textarea>
      <p><label class="button" for="share-files">📎 תמונות או PDF</label><input type="file" id="share-files" accept="image/*,application/pdf" multiple hidden>
        <span class="muted" id="share-picked"></span></p>
      <p><button class="primary" type="submit">קריאה</button></p></form>
    <p class="muted" id="share-how">בפעם הבאה אפשר ישר מהוואטסאפ: לחיצה ארוכה על ההודעה או על הקובץ ← שיתוף ← לומדים בכיף. (באנדרואיד, אחרי "הוספה למסך הבית".)</p>`;
  const input = body.querySelector("#share-files");
  input.addEventListener("change", () => { body.querySelector("#share-picked").textContent = input.files.length ? `${input.files.length} קבצים` : ""; });
  body.querySelector("#share-paste").addEventListener("submit", event => {
    event.preventDefault();
    const text = body.querySelector("#share-text").value.trim(), files = [...input.files].slice(0, 10);
    if (text || files.length) arrived(body, { text, files });
  });
}

async function arrived(body, { text, files }) {
  const thumbs = files.map(f => isPdf(f) ? `<span class="share-file">📄 PDF</span>` : `<img class="share-thumb" src="${URL.createObjectURL(f)}" alt="">`).join("");
  body.innerHTML = `${text ? `<blockquote class="share-text" id="share-said" dir="auto">${esc(text).replace(/\n/g, "<br>")}</blockquote>` : ""}
    ${thumbs ? `<div class="share-thumbs" id="share-thumbs">${thumbs}</div>` : ""}
    <p class="muted" id="share-msg" role="status">${files.length ? "מעלים…" : "קוראים את ההודעה…"}</p><div id="share-form"></div>`;
  let pictures = [];
  try {
    for (const f of files) pictures.push(...(await sendPicture("/api/shared/files", isPdf(f) ? f : await prepare(f))).pictures);
    say(body, "קוראים את ההודעה… (בדף עבודה זה לוקח כחצי דקה)");
    const draft = await api("/api/shared/read", { method: "POST", body: { text, pictures, subject: currentSubject() } });
    say(body, draft.reason || (draft.read ? "✓ קראנו. בדקו שהפרטים נכונים:" : "מלאו את הפרטים:"));
    form(body, draft);
  } catch (error) { say(body, error.message, true); }
}

function say(body, text, error = false) {
  const msg = body.querySelector("#share-msg");
  msg.className = error ? "error" : "muted";
  msg.textContent = text;
}

const KINDS = { homework: "📝 שיעורי בית / דף עבודה", test: "📅 מבחן" };

/** The draft's form: what it is (homework, or a test with its material), then its details. */
function form(body, draft) {
  let kind = draft.kind === "homework" || (draft.kind === "other" && draft.exercises.length) ? "homework" : "test";
  const picked = new Set(draft.lessons.map(l => l.id));
  const box = body.querySelector("#share-form");
  const exercises = draft.exercises.length
    ? `<details class="share-ex" id="share-exercises"${kind === "homework" ? " open" : ""}><summary>${draft.exercises.length} תרגילים לפתרון בלוח</summary>
        <ol>${draft.exercises.map(x => `<li dir="auto">${fmt(x.question.length > 160 ? x.question.slice(0, 160) + "…" : x.question)}</li>`).join("")}</ol></details>`
    : "";
  const draw = () => {
    box.innerHTML = `<form id="share-test" class="share-test">
      <div class="share-kind" role="radiogroup" aria-label="מה זה?">${Object.entries(KINDS).map(([k, label]) =>
        `<button type="button" role="radio" aria-checked="${k === kind}" class="${k === kind ? "on" : ""}" data-kind="${k}">${label}</button>`).join("")}</div>
      ${kind === "homework" ? `
        <label>כותרת <input type="text" id="share-title" maxlength="80" value="${esc(draft.title || "")}" placeholder="למשל: דף עבודה 3"></label>
        <label>📅 להגשה עד <input type="date" id="share-date" min="${today()}" value="${esc(draft.date || "")}"></label>
        ${exercises || `<p class="muted">לא מצאנו תרגילים בהודעה. היא תישמר כתזכורת בהגשות.</p>`}
        <p><button class="primary" type="submit" id="share-add">הוספה להגשות</button></p>` : `
        <label>📅 תאריך המבחן <input type="date" id="share-date" required min="${today()}" value="${esc(draft.date || "")}"></label>
        <fieldset id="share-lessons"><legend>על מה המבחן?</legend>
          ${draft.choices.map(c => `<label class="share-lesson"><input type="checkbox" name="lesson" value="${esc(c.id)}"${picked.has(c.id) ? " checked" : ""}> ${fmt(c.name)}</label>`).join("")}
        </fieldset>
        <label>הערה <input type="text" id="share-note" maxlength="200" value="${esc(draft.note || "")}" placeholder="למשל: עמודים 40–52"></label>
        ${draft.pictures.length || draft.exercises.length ? `<p class="muted" id="share-material">📎 ${draft.pictures.length ? "הדפים" : ""}${draft.pictures.length && draft.exercises.length ? " ו־" : ""}${draft.exercises.length ? `${draft.exercises.length} התרגילים לדוגמה` : ""} יישמרו בכרטיס המבחן</p>${exercises}` : ""}
        <p><button class="primary" type="submit" id="share-add">הוספת המבחן לבית</button><span class="muted share-add-note">רק אתם תראו את המבחן הזה</span></p>`}
      <p class="error" id="share-error" role="alert" hidden></p></form>`;
    const f = box.querySelector("#share-test");
    f.querySelectorAll("[data-kind]").forEach(b => b.addEventListener("click", () => { kind = b.dataset.kind; draw(); }));
    f.addEventListener("submit", event => { event.preventDefault(); save(f, draft, kind); });
  };
  draw();
}

async function save(f, draft, kind) {
  const error = f.querySelector("#share-error"), value = id => f.querySelector(id)?.value.trim() || "";
  const lessons = [...f.querySelectorAll("input[name=lesson]:checked")].map(i => i.value);
  if (kind === "test" && !lessons.length) { error.textContent = "בחרו לפחות נושא אחד"; error.hidden = false; return; }
  f.querySelector("#share-add").disabled = true;
  try {
    const saved = await api(`/api/shared/${encodeURIComponent(draft.id)}/save`, { method: "POST", body:
      { kind: kind === "test" ? "material" : "homework", title: value("#share-title"), date: value("#share-date") || null, lessons, note: value("#share-note") } });
    location.hash = saved.test_id ? `#/test/${saved.test_id}` : `#/shared/${encodeURIComponent(saved.id)}`;
  } catch (e) { f.querySelector("#share-add").disabled = false; error.textContent = e.message; error.hidden = false; }
}

// ---- a saved share ----

/** The pages and the exercises of a saved share (also on a test's card: `material`). */
export function sharedBody(s) {
  const left = s.days_left === null ? "" : s.days_left < 0 ? " · ⚠ ההגשה עברה" : ` · להגשה ${daysText(s.days_left)} (${shortDate(s.due_date)})`;
  const items = s.items.map(x => `<li><a class="share-item${x.state === "checked" ? " done" : ""}" href="#/photoq/${encodeURIComponent(x.id)}" data-question="${esc(x.id)}">
      <span class="share-n">${x.n}</span><span class="grow" dir="auto">${fmt(x.question)}</span>
      <span class="share-grade">${x.state === "checked" ? `✓ ${x.grade}` : "לפתרון ›"}</span></a></li>`).join("");
  return `<p class="muted">${s.exercises ? `${s.done}/${s.exercises} נפתרו${s.average !== null ? ` · ממוצע ${s.average}` : ""}` : "תזכורת"}${left}</p>
    ${s.exercises ? `<div class="share-bar" aria-hidden="true"><span style="width:${Math.round(100 * s.done / s.exercises)}%"></span></div>` : ""}
    ${s.note ? `<p class="muted">${esc(s.note)}</p>` : ""}
    ${s.pictures.length ? `<div class="share-thumbs">${s.pictures.map(p => `<button type="button" class="share-page" data-page="${esc(p)}"><img alt="דף מהמורה" data-src="${esc(p)}"></button>`).join("")}</div>` : ""}
    ${items ? `<ol class="plain share-items">${items}</ol>` : ""}`;
}

/** Load the pages' pictures and let a tap open one big. */
export function wirePages(root) {
  root.querySelectorAll("img[data-src]").forEach(async img => { try { img.src = await pictureUrl(img.dataset.src); } catch { img.alt = "התמונה לא נטענה"; } });
  root.querySelectorAll("[data-page]").forEach(b => b.addEventListener("click", () => b.classList.toggle("big")));
}

export async function showOne(view, id) {
  const s = await api(`/api/shared/${encodeURIComponent(id)}`);
  view(`${tabs("submissions")}<p><a class="back" href="#/submissions">‹ הגשות</a></p>
    <section class="card" id="shared-page" data-shared="${esc(s.id)}"><h2>📝 ${fmt(s.title)}</h2>${sharedBody(s)}
      <p><button type="button" class="link" id="shared-remove">מחיקה</button></p></section>`);
  const page = document.getElementById("shared-page");
  wirePages(page);
  page.querySelector("#shared-remove").addEventListener("click", async () => {
    if (!confirm("למחוק את שיעורי הבית האלה?")) return;
    await api(`/api/shared/${encodeURIComponent(s.id)}`, { method: "DELETE" });
    location.hash = "#/submissions";
  });
}

