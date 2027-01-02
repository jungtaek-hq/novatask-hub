/* 부트캠프: 이번 호, 일정, 채용, 지난 호와 읽기 창 (내용은 data/bootcamp.js) */
(() => {
  const { issues: ISSUES, events: EVENTS } = window.__BOOTCAMP__, $ = id => document.getElementById(id);
  const esc = s => String(s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const DAY = 864e5;
  const toDay = s => { const [y, m, d] = s.slice(0, 10).split("-").map(Number); return Date.UTC(y, m - 1, d); };
  const TODAY = toDay(new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" }));
  const md = s => { const d = new Date(toDay(s)); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일(${"일월화수목금토"[d.getUTCDay()]})`; };
  const left = n => n === 0 ? "오늘" : n === 1 ? "내일" : `${n}일 남음`;
  const no = x => x.vol.replace(/^\d+년 /, ""), when = x => `${no(x)} · ${md(x.date)}`;
  const list = a => `<ul>${a.map(t => `<li>${esc(t)}</li>`).join("")}</ul>`;

  function drawLead() {
    const x = ISSUES[0];
    $("lead").innerHTML = `<div><span class="tag">이번 호 · ${when(x)}</span><h2 class="serif">${esc(x.title)}</h2><p>${esc(x.excerpt)}</p><a class="btn dark" href="#${x.id}">이번 호 읽기</a></div><div><h3>이 호에서 꼭 볼 것</h3>${list(x.checklist)}</div>`;
  }

  function drawEvents() {
    const up = EVENTS.filter(x => toDay(x.e) >= TODAY).sort((a, b) => toDay(a.e) - toDay(b.e));
    $("events").innerHTML = up.map(x => {
      const a = Math.round((toDay(x.s) - TODAY) / DAY), z = Math.round((toDay(x.e) - TODAY) / DAY);
      return `<li><span class="when">${md(x.s)}${x.s !== x.e ? `<br>~ ${md(x.e)}` : ""}</span><div><b>${esc(x.t)}</b><span class="meta">${esc(x.d)}</span></div><em${x.due && z <= 7 ? ' class="soon"' : ""}>${x.due ? `마감 ${left(z)}` : a > 0 ? left(a) : "진행 중"}</em></li>`;
    }).join("") || '<li class="meta">등록된 일정이 없습니다. 사업단 공지를 확인하세요.</li>';
  }

  function renderJobs() {
    const D = window.__HUB_DATA__ || {}, J = D.jobs || {}, pool = [], seen = new Set();
    const TECH = /로봇|로보|AI|인공지능|SW|소프트웨어|임베디드|하드웨어|센서|제어|자동화|전자|전기|기계|반도체|AMR|PLC|Vision|비전/i;
    const SENIOR = /경력\s*\d|\d+\s*[~-]\s*\d+\s*년|팀장|책임급|예비창업/;
    const add = (title, org, url, dl, sub, dg) => {
      const m = String(dl || "").match(/\d{4}-\d{2}-\d{2}/);
      if (!title || !/^https?:/.test(url || "") || !m) return;
      const n = Math.round((toDay(m[0]) - TODAY) / DAY), txt = [title, org, sub].join(" ");
      const key = title.replace(/\s/g, "");
      if (n < 0 || seen.has(key) || seen.has(url) || !TECH.test(title + " " + org) || SENIOR.test(txt)) return;
      seen.add(key); seen.add(url); pool.push({ title, url, sub, n, dg, dl: m[0] });
    };
    (D.lnotices || []).filter(x => x.gk === "jobs").forEach(x => { if (!/경력\)/.test(x.title)) add(x.title, x.org, x.url, x.deadline, x.summary, /대구|경북|구미/.test(x.org + x.summary)); });
    [["stu_adv_dg", 1], ["su_hire_dg", 1], ["stu_adv_nat", 0], ["su_hire_nat", 0], ["stu_gen_nat", 0]].forEach(([k, dg]) => (J[k] || []).forEach(x => {
      const c = [x.career, x.emp, x.title].join(" ");
      if (/신입|인턴|연수|실습|학생연구원|무관/.test(c)) add(x.title, x.org, x.url, x.deadline, [x.org, x.career || x.emp, x.region].filter(Boolean).join(" · "), !!dg);
    }));
    pool.sort((a, b) => (b.dg - a.dg) || (a.n - b.n));
    const top = pool.slice(0, 8).sort((a, b) => a.n - b.n);
    // 마감일이 있는 공고가 적은 날에는 로봇·모빌리티 기업의 수시 채용을 뒤에 더한다
    const open = (J.co_kr || []).filter(x => !x.foreign && /robot|mobility/.test((x.r || []).join()) && !/senior|staff|sr\.|director|manager|lead|담당/i.test(x.title)).slice(0, 8 - top.length);
    $("jobs").innerHTML = top.map(x => `<li><span class="when">${md(x.dl)}까지</span><div><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a><span class="meta">${esc(x.sub)}</span></div><em${x.n <= 3 ? ' class="soon"' : ""}>${left(x.n)}</em></li>`).join("")
      + open.map(x => `<li><span class="when">수시 채용</span><div><a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.title)}</a><span class="meta">${esc([x.org, x.region].filter(Boolean).join(" · "))} · 마감일과 경력 조건은 원문 확인</span></div></li>`).join("") || '<li class="meta">지금 조건에 맞는 공고가 없습니다.</li>';
    $("jobsMeta").textContent = "대구·경북 공고를 먼저 골랐습니다. " + (D.meta && D.meta.jobs_issue ? D.meta.jobs_issue.replace(/-/g, ".") + " 기준. " : "") + "조기 마감될 수 있으니 원문을 확인하세요.";
  }

  function drawPast() {
    const q = $("q").value.trim().toLowerCase(), hit = ISSUES.slice(q ? 0 : 1).filter(x => !q || JSON.stringify(x).toLowerCase().includes(q));
    $("past").innerHTML = hit.map(x => `<li><a href="#${x.id}"><span class="meta">${when(x)}</span><b>${esc(x.title)}</b></a></li>`).join("") || '<li class="meta">검색 결과가 없습니다.</li>';
  }

  /* 읽기 창: 주소(#2026-05)로 열리므로 다른 페이지에서 바로 연결할 수 있다 */
  const box = $("reader");
  function read() {
    const i = ISSUES.findIndex(x => `#${x.id}` === location.hash), x = ISSUES[i];
    if (!x) { if (box.open) box.close(); return; }
    const near = [["이전 호", ISSUES[i + 1]], ["다음 호", ISSUES[i - 1]]].filter(n => n[1]);
    box.innerHTML = `<div class="reader-bar"><span class="tag">${when(x)}</span><button type="button" data-print="1">인쇄</button><button type="button" data-close="1">닫기</button></div>
      <article><h2 class="serif" id="readerTitle" tabindex="-1">${esc(x.title)}</h2><p class="post-lead">${esc(x.excerpt)}</p>
      <h3>꼭 볼 것</h3>${list(x.checklist)}${x.schedule.length ? `<h3>주간 일정</h3>${list(x.schedule)}` : ""}<h3>산학, 인턴, 공모전</h3>${list(x.opportunities)}
      <h3>${esc(x.insightTitle)}</h3><p>${esc(x.insightBody)}</p><p class="source">${esc(x.source)}</p>
      <nav class="near" aria-label="다른 호">${near.map(([t, n]) => `<a href="#${n.id}"><span class="meta">${t}</span>${esc(n.title)}</a>`).join("")}</nav></article>`;
    if (!box.open) box.showModal();
    box.scrollTop = 0;
    $("readerTitle").focus();
  }
  box.addEventListener("click", e => {
    if (e.target === box || e.target.closest("[data-close]")) box.close();
    else if (e.target.closest("[data-print]")) window.print();
  });
  box.addEventListener("close", () => { if (location.hash) history.replaceState(null, "", location.pathname + location.search); });

  drawLead();
  drawEvents();
  renderJobs();
  drawPast();
  $("q").addEventListener("input", drawPast);
  window.addEventListener("hashchange", read);
  read();
})();
