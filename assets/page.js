/* 대학경쟁력과 부트캠프 페이지의 머리글: 날짜와 휴대폰 메뉴 */
(() => {
  const d = new Date(new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" }) + "T00:00:00Z");
  document.getElementById("date").textContent = `${d.getUTCFullYear()}년 ${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${"일월화수목금토"[d.getUTCDay()]}요일`;
  const nav = document.getElementById("nav"), b = document.getElementById("menuBtn");
  b.addEventListener("click", () => b.setAttribute("aria-expanded", String(nav.classList.toggle("open"))));
  const root = document.currentScript.src.replace(/assets\/page\.js.*$/, "");
  if ("serviceWorker" in navigator) navigator.serviceWorker.register(root + "sw.js").catch(() => {});
})();
