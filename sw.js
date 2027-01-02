// nova/task 서비스워커 (Info-Hub v3, 2026-12-24b)
const C = "novahub-v7-20270103", PAGES = ["./", "./index.html", "./data/hub_data.js", "./data/front.js", "./data/board.js", "./data/univ.js", "./data/bootcamp.js", "./data/letters.js", "./assets/site.css", "./assets/hub.js", "./assets/page.js", "./assets/uniq.js", "./assets/bootcamp.js", "./assets/fonts/Pretendard-Regular.subset.woff2", "./assets/fonts/Pretendard-SemiBold.subset.woff2", "./assets/fonts/Pretendard-Bold.subset.woff2", "./uniq.html", "./bootcamp/index.html", "./bootcamp/knu-robot.jpg", "./bootcamp/knu-bootcamp-logo.png"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(PAGES).catch(() => {}))); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin) return;
  e.respondWith(fetch(r).then(res => {
    if (res.ok) { const cp = res.clone(); caches.open(C).then(c => c.put(r, cp)); }
    return res;
  }).catch(() => caches.match(r, { ignoreSearch: true }).then(m => m || caches.match("./"))));
});
