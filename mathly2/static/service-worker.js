/* Mathly's service worker: push notifications (app/push.py) and what is shared to Mathly from Android's share sheet (the manifest's
   share_target). It handles no other request and caches nothing else. An older version served /static/ from its own cache forever;
   activating this one deletes those caches (not SHARED: something shared a moment ago waits there for #/share). */
const SHARED = "mathly-share";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil((async () => {
  await Promise.all((await caches.keys()).filter(key => key !== SHARED).map(key => caches.delete(key)));
  await self.clients.claim();
})()));

// a message or a photo shared to Mathly (from WhatsApp, say): kept for share.js, which reads and then deletes it, then #/share opens
self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (event.request.method !== "POST" || url.origin !== self.location.origin || url.pathname !== "/share") return;
  event.respondWith((async () => {
    try {
      const form = await event.request.formData();
      const cache = await caches.open(SHARED);
      for (const old of await cache.keys()) await cache.delete(old);
      const text = ["title", "text", "url"].map(k => String(form.get(k) || "").trim()).filter(Boolean)
        .filter((v, i, all) => all.indexOf(v) === i).join("\n");
      const files = form.getAll("files").filter(f => f && f.size).slice(0, 10);    // photos and PDFs
      for (const [i, f] of files.entries()) {
        const type = f.type || (/\.pdf$/i.test(f.name || "") ? "application/pdf" : "image/jpeg");
        await cache.put(`/share/file/${i}`, new Response(f, { headers: { "Content-Type": type } }));
      }
      const listed = files.map((f, i) => ({ path: `/share/file/${i}`, name: f.name || "" }));
      await cache.put("/share/data", new Response(JSON.stringify({ text, files: listed, at: Date.now() }), { headers: { "Content-Type": "application/json" } }));
    } catch { /* nothing kept: the page says so */ }
    return Response.redirect("/#/share", 303);
  })());
});

// a photo request from the computer (or any later message): shown even when the app is closed
self.addEventListener("push", event => {
  let msg = {};
  try { msg = event.data ? event.data.json() : {}; } catch { msg = { body: event.data && event.data.text() }; }
  event.waitUntil(self.registration.showNotification(msg.title || "לומדים בכיף", {
    body: msg.body || "", tag: msg.tag || "mathly", renotify: true, requireInteraction: false,
    lang: "he", dir: "rtl",
    icon: "/static/icons/icon-192.png", badge: "/static/icons/icon-192.png",
    data: { url: msg.url || "/" }
  }));
});

// a tap: the app already open is brought forward and told to look for requests now; otherwise it is opened
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const url = new URL((event.notification.data && event.notification.data.url) || "/", self.location.origin).href;
  event.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(wins => {
    const app = wins.find(w => new URL(w.url).origin === self.location.origin && !new URL(w.url).pathname.startsWith("/static/"));
    if (app) { app.postMessage({ type: "notified", url }); return app.focus(); }
    return self.clients.openWindow(url);
  }));
});
