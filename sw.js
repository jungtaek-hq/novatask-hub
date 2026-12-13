// 노바태스크 서비스워커 (자동 생성, build 202612140625)
const C = "novahub-202612140625", PAGES = ["./", "./index.html", "./uniq.html"];
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(PAGES).catch(() => {}))); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin) return;   // 원문 기사 등 바깥 링크는 그대로
  e.respondWith(fetch(r).then(res => {                               // 인터넷 먼저: 매일 갱신 바로 반영
    if (res.ok) { const cp = res.clone(); caches.open(C).then(c => c.put(r, cp)); }
    return res;
  }).catch(() => caches.match(r, {ignoreSearch: true}).then(m => m || caches.match("./"))));   // 끊기면 마지막 화면
});
