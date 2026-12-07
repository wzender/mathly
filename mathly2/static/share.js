// #/share: a message or a photo shared to Mathly (from WhatsApp, with Android's share sheet: the manifest's share_target; the service
// worker keeps it in the "mathly-share" cache), or pasted here. The AI reads whether it announces a test, its day and lessons (shared.py);
// the student checks that and adds the test for themselves. A photo can instead be solved as a photographed question (photoq.js).
import { api } from "./api.js";
import { esc, fmt } from "./math.js";
import { prepare, sendPicture } from "./media.js";
import { currentSubject, homeHref, tabs } from "./ui.js";

const SHARED = "mathly-share";
const FRESH = 10 * 60 * 1000;                        // what was shared longer ago than this is not offered again

/** What the service worker kept, read once: {text, photo (a Blob) | null}, or null. */
async function taken() {
  try {
    if (!("caches" in window)) return null;
    const cache = await caches.open(SHARED);
    const data = await cache.match("/share/data");
    if (!data) return null;
    const { text = "", at = 0 } = await data.json();
    const photoAnswer = await cache.match("/share/photo");
    const photo = photoAnswer ? await photoAnswer.blob() : null;
    await Promise.all([cache.delete("/share/data"), cache.delete("/share/photo")]);
    return Date.now() - at < FRESH ? { text, photo } : null;
  } catch { return null; }
}

const today = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);

export async function show(view) {
  const got = await taken();
  view(`${tabs("home")}<p><a class="back" href="${homeHref()}">‹ הבית</a></p>
    <section class="card" id="share"><h2>📩 הודעה מהמורה</h2><div id="share-body"></div></section>`);
  const body = document.getElementById("share-body");
  if (got && (got.text || got.photo)) return arrived(body, got);
  paste(body);
}

/** Nothing shared (or it was lost): paste the message, with how to share next time. */
function paste(body) {
  body.innerHTML = `<p>המורה שלחה בוואטסאפ על מבחן? הדביקו כאן את ההודעה ונוסיף את המבחן לבית שלכם.</p>
    <form id="share-paste"><textarea id="share-text" rows="5" dir="auto" maxlength="4000" placeholder="הדביקו כאן את ההודעה"></textarea>
      <p><button class="primary" type="submit">קריאת ההודעה</button></p></form>
    <p class="muted" id="share-how">בפעם הבאה אפשר ישר מהוואטסאפ: לחיצה ארוכה על ההודעה ← שיתוף ← לומדים בכיף. (באנדרואיד, אחרי "הוספה למסך הבית".)</p>`;
  body.querySelector("#share-paste").addEventListener("submit", event => {
    event.preventDefault();
    const text = body.querySelector("#share-text").value.trim();
    if (text) arrived(body, { text, photo: null });
  });
}

async function arrived(body, { text, photo }) {
  const photoUrl = photo ? URL.createObjectURL(photo) : "";
  body.innerHTML = `${text ? `<blockquote class="share-text" id="share-said" dir="auto">${esc(text).replace(/\n/g, "<br>")}</blockquote>` : ""}
    ${photo ? `<img class="share-photo" id="share-photo" src="${photoUrl}" alt="התמונה ששיתפתם">` : ""}
    <p class="muted" id="share-msg" role="status">קוראים את ההודעה…</p><div id="share-form"></div>
    ${photo ? `<p><button type="button" id="share-solve">📸 זו שאלה לפתור · פותרים בלוח ומקבלים ציון</button></p>` : ""}`;
  let pictureId = null;
  const upload = async () => pictureId ||= (await sendPicture("/api/pictures", await prepare(photo))).id;
  body.querySelector("#share-solve")?.addEventListener("click", async event => {
    event.target.disabled = true;
    try {
      const made = await api("/api/photo-questions", { method: "POST", body: { picture_id: await upload(), subject: currentSubject() } });
      location.hash = `#/photoq/${made.id}`;
    } catch (error) { event.target.disabled = false; say(body, error.message, true); }
  });
  let read;
  try {
    read = await api("/api/shared/read", { method: "POST", body: { text, picture_id: photo ? await upload() : null, subject: currentSubject() } });
  } catch (error) { say(body, error.message, true); return; }
  say(body, read.reason || (read.read ? (read.is_test ? "✓ מצאנו מבחן. בדקו שהפרטים נכונים:" : "לא מצאנו בהודעה מבחן. אם יש מבחן, מלאו את הפרטים:")
                                     : "מלאו את פרטי המבחן:"));
  form(body, read);
}

function say(body, text, error = false) {
  const msg = body.querySelector("#share-msg");
  msg.className = error ? "error" : "muted";
  msg.textContent = text;
}

function form(body, read) {
  const picked = new Set(read.lessons.map(l => l.id));
  body.querySelector("#share-form").innerHTML = `<form id="share-test" class="share-test">
      <label>📅 תאריך המבחן <input type="date" id="share-date" required min="${today()}" value="${esc(read.date || "")}"></label>
      <fieldset id="share-lessons"><legend>על מה המבחן?</legend>
        ${read.choices.map(c => `<label class="share-lesson"><input type="checkbox" name="lesson" value="${esc(c.id)}"${picked.has(c.id) ? " checked" : ""}> ${fmt(c.name)}</label>`).join("")}
      </fieldset>
      <label>הערה <input type="text" id="share-note" maxlength="200" value="${esc(read.note || "")}" placeholder="למשל: עמודים 40–52"></label>
      <p><button class="primary" type="submit" id="share-add">הוספת המבחן לבית</button> <span class="muted share-add-note">רק אתם תראו את המבחן הזה</span></p>
      <p class="error" id="share-error" role="alert" hidden></p></form>`;
  const f = body.querySelector("#share-test");
  f.addEventListener("submit", async event => {
    event.preventDefault();
    const lessons = [...f.querySelectorAll("input[name=lesson]:checked")].map(i => i.value);
    const error = f.querySelector("#share-error");
    if (!lessons.length) { error.textContent = "בחרו לפחות נושא אחד"; error.hidden = false; return; }
    f.querySelector("#share-add").disabled = true;
    try {
      await api("/api/my-tests", { method: "POST", body: { date: f.querySelector("#share-date").value, lessons, note: f.querySelector("#share-note").value.trim(), subject: currentSubject() } });
      location.hash = homeHref();
    } catch (e) { f.querySelector("#share-add").disabled = false; error.textContent = e.message; error.hidden = false; }
  });
}
