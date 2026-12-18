// App shell: the sign-in page, then the home of the role the person chose. A person with several roles gets a chip for each.
import { api, ApiError } from "./api.js";
import { esc } from "./math.js";
import { ROLE_NAMES, visibleRoles } from "./roles.js";
import { clearRoute, leaveScreen, route } from "./router.js";
import * as session from "./session.js";
import { owl } from "./sky.js";

const CFG = JSON.parse(document.getElementById("config").textContent);
const app = document.getElementById("app");
const nav = document.getElementById("nav");
const ROLE_KEY = "mathly2.role";
const SCREENS = { student: "./student.js", parent: "./parent.js", teacher: "./teacher.js", manager: "./manager.js", admin: "./admin.js", developer: "./developer.js" };

export const view = html => { app.innerHTML = html; };

// the service worker on every visit, not only with notifications: it receives what is shared to Mathly (share.js), and it caches nothing
if ("serviceWorker" in navigator && !navigator.webdriver) navigator.serviceWorker.register("/service-worker.js", { scope: "/" }).catch(() => {});

const remembered = () => { try { return localStorage.getItem(ROLE_KEY) || ""; } catch { return ""; } };
const remember = role => { try { localStorage.setItem(ROLE_KEY, role); } catch { /* private window */ } };

/** On the sign-in page after an outage: try again by itself, counting down, while the page is still the one it was drawn on. */
const AUTO_RETRY = () => window.__autoRetrySeconds ?? 20;
function autoRetry() {
  const page = document.getElementById("signin"), button = document.getElementById("retry");
  if (!page || !button) return;
  let left = AUTO_RETRY();
  const note = Object.assign(document.createElement("p"), { id: "retry-in", className: "muted" });
  note.setAttribute("aria-live", "polite");
  button.after(note);
  const tick = () => {
    if (!page.isConnected) return clearInterval(timer);
    if (left <= 0) { clearInterval(timer); boot(); return; }
    note.textContent = `ננסה שוב לבד בעוד ${left} שניות`;
    left--;
  };
  const timer = setInterval(tick, 1000);
  tick();
}

function showSignIn(message = "", canRetry = false) {
  opened++;                                    // a role screen still loading must not draw over the sign-in page
  leaveScreen();
  nav.innerHTML = "";
  view(`<section class="signin" id="signin"><img class="logo" src="/static/logo.svg" alt="לומדים בכיף" width="489" height="225">${owl(72)}
    <p class="status ${message ? "error" : ""}" ${message ? 'role="alert"' : ""}>${esc(message || "יש להיכנס כדי לפתוח את מסלול המתמטיקה.")}</p>
    ${canRetry ? `<p><button type="button" class="primary" id="retry">נסו שוב</button></p>` : ""}
    ${CFG.devSignIn
      ? `<p class="hint">כניסת פיתוח (dev only): ללא Supabase, כל כתובת מייל מתקבלת.</p>
         <form id="dev"><label for="email">מייל</label><input id="email" type="email" required autocomplete="email" dir="ltr">
         <p><button class="pill" type="submit">כניסה</button></p></form>`
      : canRetry ? "" : `<p><button class="pill" id="google" type="button">כניסה עם Google</button></p>`}</section>`);
  document.getElementById("retry")?.addEventListener("click", () => boot());
  if (canRetry) autoRetry();
  document.getElementById("google")?.addEventListener("click", () => session.signInWithGoogle());
  document.getElementById("dev")?.addEventListener("submit", event => {
    event.preventDefault();
    session.signInDev(document.getElementById("email").value);
    boot();
  });
}

async function signOutAndShow(message) {
  await session.signOut();
  showSignIn(message);
}

function header(me, current) {
  const roles = visibleRoles(me.roles);
  nav.innerHTML = `<span class="muted nav-email" dir="ltr">${esc(me.email)}</span>
    ${roles.length > 1 ? `<span class="roles" role="group" aria-label="תפקיד">${roles.map(role =>
      `<button type="button" data-role="${role}" aria-pressed="${role === current}">${ROLE_NAMES[role]}</button>`).join("")}</span>` : ""}
    <button type="button" id="access">ההרשאות שלי</button> <button type="button" id="out">יציאה</button> <button type="button" id="feedback" title="הצעה או משוב" aria-label="הצעה או משוב">💡</button>`;
  document.getElementById("out").addEventListener("click", () => signOutAndShow());
  document.getElementById("feedback").addEventListener("click", async () => (await import("./feedback.js")).open());
  document.getElementById("access").addEventListener("click", () => showAccess(me, current));
  nav.querySelectorAll("[data-role]").forEach(button => button.addEventListener("click", () => open(me, button.dataset.role)));
}

/** "My access" over the role screen, at its own address (#/access): its back button, or the browser's, returns to the screen it came from,
 *  and a link on it (or any other address) opens the role there. A person with one role has no chips, so this is their only way back. */
async function showAccess(me, role) {
  clearRoute({ keepAddress: true });
  const pushed = location.hash !== "#/access";
  if (pushed) history.pushState(null, "", "#/access");                             // the screen it came from stays one step back
  nav.querySelectorAll("[data-role]").forEach(b => b.setAttribute("aria-pressed", "false"));
  ++opened;                                    // a role screen still loading must not draw over this one
  route(() => { if (location.hash !== "#/access") open(me, role, { keepAddress: true }); });
  await (await import("./access.js")).show(me, view);
  document.getElementById("access-back")?.addEventListener("click", () => {
    if (pushed) history.back();                // the address changes back, and the route above opens the screen there
    else open(me, role);
  });
}

let opened = 0;   // which role screen is open: a screen opened earlier never draws over a later one (its answers may come late)

async function open(me, role, { keepAddress = false } = {}) {
  const mine = ++opened;
  const draw = html => { if (mine === opened) view(html); };
  remember(role);
  clearRoute({ keepAddress });
  header(me, role);
  draw(`<section class="card"><p class="muted">טוען…</p></section>`);
  try {
    await (await import(SCREENS[role])).show(me, draw);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return signOutAndShow("ההתחברות פגה, יש להיכנס שוב");
    draw(`<section class="card"><p class="error" role="alert">${esc(error.message || "משהו השתבש")}</p></section>`);
  }
}

async function boot() {
  view(`<section class="card"><p class="muted">טוען…</p></section>`);
  try {
    await session.init(CFG);
  } catch {
    return showSignIn("לא הצלחנו להתחבר לשירות ההתחברות. בדקו את החיבור לרשת ונסו שוב.", true);
  }
  if (!await session.token()) return showSignIn();
  try {
    const me = await api("/api/me");
    const roles = visibleRoles(me.roles);
    await open(me, roles.includes(remembered()) ? remembered() : roles[0], { keepAddress: true });   // the first screen honours a link
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return signOutAndShow("ההתחברות פגה, יש להיכנס שוב");
    if (error instanceof ApiError && error.status === 503) return showSignIn(error.message || "שירות ההתחברות לא זמין כרגע.", true);   // the real reason: updating, or the server's
    view(`<section class="card"><p class="error" role="alert">${esc(error.message || "משהו השתבש")}</p></section>`);
  }
}

boot();
