/* nova/task 대문과 정보허브. 화면 상태(주제·유형·기간·정렬)는 주소(#hub-robot-news-14-new)에 담는다. */
(() => {
  const D = window.__HUB_DATA__, FRONT = window.__FRONT__ || { letters: [] };
  const $ = id => document.getElementById(id);
  if (!D) {
    $("home").hidden = false;
    $("home").innerHTML = '<div class="wrap empty"><b>자료를 불러오지 못했습니다</b>잠시 뒤 새로고침해 주세요.</div>';
    return;
  }

  /* ── 기준값 ── */
  const TOPICS = [["all", "전체"], ["robot", "로봇"], ["ai", "AI"], ["mobility", "스마트모빌리티"], ["space", "우주항공"], ["bio", "바이오·신약"], ["medlife", "의생명"], ["university", "대학·정책"], ["biz", "창업·산업계"]];
  const TOPIC = Object.fromEntries(TOPICS);
  const TYPES = [["news", "뉴스"], ["biz", "사업공고"], ["job", "채용"], ["rank", "대학순위"]];
  const KINDS = [["all", "전체"], ["research", "교수·연구원"], ["public", "공사·공공기관"], ["foreign", "외국계"], ["company", "국내 기업"], ["intern", "인턴"], ["dg", "대구·경북"]];
  const DAYS = [["7", "7일"], ["14", "14일"], ["30", "30일"]];
  const SORTS = [["new", "최신순"], ["hot", "많이 보도된 순"]];
  const RANK_FIELDS = { robot: ["robot"], ai: ["ai"], mobility: ["automotive", "transportation"], space: ["aerospace"], bio: ["pharmacology"], medlife: ["bioengineering"] };
  const RANK_NAME = { robot: "로봇공학", ai: "인공지능", automotive: "자동차공학", transportation: "교통공학", aerospace: "항공우주공학", pharmacology: "약리학", bioengineering: "의공학" };
  const UNIV_KO = window.__UNIV__.ko;
  const ME = D.meta.target_univ;
  const PAGE = 30, RANK_PAGE = 20, DAY = 864e5;

  /* ── 도구 ── */
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = n => n.toLocaleString("ko-KR");
  const kst = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10);
  const built = D.meta.built.slice(0, 10);
  const today = kst > built ? kst : built;
  const gap = (a, b) => Math.round((Date.parse(a) - Date.parse(b)) / DAY);
  const md = d => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`;
  const squash = s => s.toLowerCase().replace(/대학교/g, "대").replace(/\s+/g, "");
  const link = (url, text, cls = "") => `<a${cls ? ` class="${cls}"` : ""} href="${esc(url)}"${/^https?:/.test(url) ? ' target="_blank" rel="noopener"' : ""}>${text}</a>`;
  const press = (list, now, key, cls = "") => `<div class="seg ${cls}" role="group">${list.map(([v, t]) => `<button type="button" data-${key}="${v}" aria-pressed="${v === now}">${t}</button>`).join("")}</div>`;

  /* ── 자료를 한 가지 모양으로 ── */
  const jobKind = (title, bucket, j = {}) => {
    const k = [];
    if (/^(staff|prof)/.test(bucket) || /교수|연구원|연구직|교원|박사후|연구교수/.test(title)) k.push("research");
    if (j.src === "alio") k.push("public");
    else if (bucket === "co_kr") k.push(j.foreign ? "foreign" : "company");
    else if (/^stu_/.test(bucket) || j.src === "letter") k.push("company");
    if (/대구|경북|경상북도|daegu/i.test(`${j.region || ""} ${title}`)) k.push("dg");
    if (/인턴|현장실습|intern\b/i.test(title)) k.push("intern");
    return k;
  };

  /* 카드 요약은 두 줄이다. 두 줄(약 90자)에 들어가는 문장까지만 보인다. */
  const brief = s => {
    let out = "";
    for (const part of (s || "").split(/(?<=[다요][.]["”’']?)\s+/)) {
      if (out && (out + " " + part).length > 90) break;
      out = out ? `${out} ${part}` : part;
    }
    return out;
  };
  /* 공고문의 지원 자격에서 글머리표와 모든 공고에 붙는 결격사유 문구를 뺀다 */
  const qualification = s => {
    const t = (s || "").replace(/[ㅇ○●◦▪■□※*•]|\s\?(?=\s)|\[(필수|응시자격)[^\]]*\]|(^|\s)[-–]\s/g, " ").replace(/\s+/g, " ").trim()
      .split(/「?(?:국가공무원법|병역|결격|부패방지|공고문|채용공고|홈페이지)/)[0].replace(/[\s:,(「·\-]+$/, "");
    return t.length >= 12 ? `지원 자격: ${t.length > 110 ? t.slice(0, 110).replace(/\s\S*$/, "") + "…" : t}` : "";
  };

  const fromCluster = c => ({
    type: c.k === "news" ? "news" : c.jb ? "job" : "biz",
    title: c.t, text: brief(c.s), url: c.src[0].u, topics: c.r, date: c.d, src: c.src,
    deadline: c.dl || "", letters: c.lt || [], kinds: c.jb ? jobKind(c.t, "") : [],
    find: squash(`${c.t} ${c.s || ""} ${c.src.map(s => s.n).join(" ")}`)
  });
  const fromPosting = (j, bucket) => {
    const biz = j.src === "kstartup" || (j.src === "letter" && j.gk !== "jobs");
    return {
      type: biz ? "biz" : "job", posting: true,
      title: j.title, url: j.url, topics: j.r || [], date: j.posted || "", org: j.src === "letter" ? "" : j.org || "", region: j.region || "",
      deadline: (j.deadline || "").slice(0, 10), letters: j.lt ? [j.lt] : [], kinds: biz ? [] : jobKind(j.title, bucket, j),
      text: j.qual ? qualification(j.qual) : j.src === "letter" ? j.summary || "" : [j.target && `대상 ${j.target.replace(/,/g, ", ")}`, j.career && `업력 ${j.career.replace(/,/g, ", ")}`].filter(Boolean).join(" · "),
      find: squash(`${j.title} ${j.org || ""} ${j.region || ""}`)
    };
  };

  const ITEMS = [
    ...D.clusters.map(fromCluster),
    ...Object.entries(D.jobs || {}).flatMap(([b, list]) => (list || []).map(j => fromPosting(j, b))),
    ...(D.lnotices || []).map(j => fromPosting(j, ""))
  ].filter(x => !x.deadline || x.deadline >= today);

  const inTopic = (x, t) => t === "all" || x.topics.includes(t);
  const byDate = (a, b) => b.date.localeCompare(a.date);
  const byDeadline = (a, b) => (a.deadline || "9").localeCompare(b.deadline || "9") || byDate(a, b);

  /* ── 상태와 주소 ── */
  const START = { topic: "all", type: "news", days: "14", sort: "new", kind: "all" };
  const S = { ...START, q: "", shown: PAGE };

  const address = s => {
    const tail = [s.topic, s.type, s.days, s.sort];
    const base = [START.topic, START.type, START.days, START.sort];
    while (tail.length && tail[tail.length - 1] === base[tail.length - 1]) tail.pop();
    return "#" + ["hub", ...tail].join("-");
  };
  const pick = (v, list, fallback) => list.some(([k]) => k === v) ? v : fallback;

  function readAddress(hash) {
    // 예전 주소(#hub/robot/job)로 들어와도 같은 화면을 연다
    const old = { general: "all", startup: "biz", industry: "biz", jobs_staff: "all", jobs_adv: "all", jobs_gen: "all", jobs_co: "all", intern: "all", bootcamp: "robot" };
    const [, topic, type, days, sort] = hash.slice(1).split(/[-/]/);
    S.topic = pick(old[topic] || topic, TOPICS, START.topic);
    S.type = pick(/^jobs|^intern/.test(topic || "") && !type ? "job" : type, TYPES, START.type);
    S.days = pick(days, DAYS, START.days);
    S.sort = pick(sort, SORTS, START.sort);
  }

  /* ── 고르기 ── */
  const hasRank = t => t === "all" || t === "university" || Boolean(RANK_FIELDS[t]);

  /* 기간은 뉴스에만 쓴다. 공고와 채용은 마감 전이면 모두 보인다. */
  function select({ topic, type, kind }) {
    const q = squash(S.q);
    return ITEMS.filter(x => x.type === type && inTopic(x, topic)
      && (type !== "news" || gap(built, x.date.slice(0, 10)) < +S.days)
      && (type !== "job" || !kind || kind === "all" || x.kinds.includes(kind))
      && (!q || x.find.includes(q)));
  }

  /* 주제마다 대표 기사 한 건: 최근 사흘 기사 가운데 여러 매체가 다루고 요약이 있는 것 */
  const DULL = /^\s*[[<【(]|수상|표창|출시|봉사|나눔|체험|캠페인|행사|주가|급등|취임|사장|회장|대표 |신년|새해|협약|MOU|맞손|선정|기자|기부|후원|발전기금|이야기|참가|세미나|특강|수업|합격|학생/;
  const WEIGHTY = /\d(?:억|조|만)|정부|교육부|과기정통부|산업부|복지부|중기부|우주항공청|국내 첫|세계 첫|최초|투자|예산|정책|규제|법안|가이드라인|기본계획/;
  const score = x => Math.min(x.src.length, 6) * 2 + (x.text ? 2 : 0) + x.letters.length * 2 - gap(built, x.date.slice(0, 10)) * .7 - (DULL.test(x.title) ? 6 : 0) + (WEIGHTY.test(x.title) ? 3 : 0) - (x.title.length > 60 ? 2 : 0);
  const ranked = ITEMS.filter(x => x.type === "news" && gap(built, x.date.slice(0, 10)) < 7).map(x => [score(x), x]).sort((a, b) => b[0] - a[0] || byDate(a[1], b[1])).map(x => x[1]);

  const LEAD = (() => {
    const l = FRONT.lead;
    if (l && l.until >= today) return { ...l, topics: [l.topic], src: [{ n: l.source }] };
    return ranked.find(x => x.text) || ranked[0];
  })();
  /* 이미 고른 기사와 같은 사건(제목의 긴 낱말이 둘 이상 겹침)은 다시 고르지 않는다 */
  const words = t => new Set(t.match(/[가-힣A-Za-z0-9]{3,}/g) || []);
  const chosen = [LEAD];
  const fresh = x => chosen.every(c => c.url !== x.url && [...words(c.title)].filter(w => words(x.title).has(w)).length < 2);
  const take = test => {
    const x = ranked.find(x => test(x) && fresh(x));
    if (x) chosen.push(x);
    return x;
  };
  const BRIEF = TOPICS.slice(1).map(([t]) => [t, take(x => x.topics[0] === t && (t === "university" || !x.topics.includes("university"))) || take(x => x.topics.includes(t))]).filter(x => x[1]);
  const SECOND = [take(x => x.text), take(x => x.text)].filter(Boolean);

  /* ── 조각 ── */
  const topicText = x => x.topics.map(t => TOPIC[t]).filter(Boolean).slice(0, 2).join(" · ");
  const srcText = x => `${esc(x.src[0].n)}${x.src.length > 1 ? ` 외 ${x.src.length - 1}곳` : ""} · ${md(x.date)}`;
  const dday = d => { const n = gap(d, today); return [n ? `D-${n}` : "오늘", n <= 3 ? "soon" : ""]; };

  const briefing = () => `<div class="brief">${BRIEF.map(([t, x]) => `<article><a class="tag" href="${address({ ...START, topic: t })}">${TOPIC[t]}</a><h3>${link(x.url, esc(x.title))}</h3><span class="meta">${srcText(x)}</span></article>`).join("")}</div>`;

  function dueList(topic, n) {
    const orgs = new Set();
    return ITEMS.filter(x => x.posting && x.deadline && inTopic(x, topic) && gap(x.deadline, today) <= 14).sort(byDeadline)
      .filter(x => !x.org || (!orgs.has(x.org) && orgs.add(x.org))) // 한 기관이 목록을 채우지 않게 한 건씩
      .slice(0, n).map(x => {
        const [t, c] = dday(x.deadline);
        return `<li><b class="${c}">${t}</b><div>${link(x.url, esc(x.title))}<span class="meta">${[x.type === "biz" ? "사업공고" : "채용", esc(x.org), esc(x.region)].filter(Boolean).join(" · ")}</span></div></li>`;
      }).join("");
  }

  /* 뉴스레터 지난 호: 부트캠프는 data/bootcamp.js, 나머지는 data/letters.js 에서 읽어 같은 한 페이지로 보인다 */
  const ISSUES = [
    ...((window.__BOOTCAMP__ || {}).issues || []).map(x => ({
      letter: "boot", date: x.date.slice(0, 10), no: x.vol.replace(/^\d+년 /, ""), title: x.title, lead: x.excerpt,
      sections: [["꼭 볼 것", x.checklist], ["주간 일정", x.schedule], ["산학, 인턴, 공모전", x.opportunities]].filter(([, a]) => a.length).map(([name, a]) => ({ name, items: a.map(t => [t]) })),
      note: [x.insightTitle, x.insightBody], source: x.source.replace(/^출처: /, "")
    })),
    ...(window.__LETTERS__ || [])
  ].sort((a, b) => b.date.localeCompare(a.date));
  const issuesOf = id => ISSUES.filter(x => x.letter === id);
  const dayOf = iso => `${md(iso)}(${"일월화수목금토"[new Date(iso + "T00:00:00Z").getUTCDay()]})`;
  const issueNo = x => `${x.no ? x.no + " · " : ""}${dayOf(x.date)}`;

  const latest = l => { const x = issuesOf(l.id)[0]; return x ? `최근 호 ${md(x.date)}` : `첫 호 ${md(l.first)}`; };

  function letterCards() {
    return FRONT.letters.map(l => {
      const x = issuesOf(l.id)[0];
      return `<article><span class="meta">${esc(l.when)}</span><h3 class="serif">${esc(l.name)}</h3><p>${esc(l.text)}</p><span class="meta">${latest(l)}</span><div class="acts">${x ? link(`#letters-${l.id}`, "지난 호 보기") : ""}${link(`#subscribe-${l.id}`, "구독 신청")}</div></article>`;
    }).join("");
  }

  function drawLetters(rest) {
    const [, id, date] = rest.match(/^-([a-z]+)(?:-(\d{4}-\d{2}-\d{2}))?$/) || [];
    const l = FRONT.letters.find(x => x.id === id) || FRONT.letters.find(x => x.id === (ISSUES[0] || {}).letter) || FRONT.letters[0];
    const all = issuesOf(l.id), i = Math.max(0, all.findIndex(x => x.date === date)), x = all[i];
    $("letterTabs").innerHTML = FRONT.letters.map(t => `<a href="#letters-${t.id}"${t === l ? ' aria-current="true"' : ""}>${esc(t.name)}<span>${issuesOf(t.id).length || ""}</span></a>`).join("");
    const tabs = $("letterTabs"), on = tabs.querySelector("[aria-current]");
    tabs.scrollLeft = on.offsetLeft - tabs.offsetLeft - 18;
    $("letterPast").innerHTML = all.map(p => `<li><a href="#letters-${l.id}-${p.date}"${p === x ? ' aria-current="true"' : ""}><span class="meta">${issueNo(p)}</span><b>${esc(p.title)}</b></a></li>`).join("") || '<li class="meta">아직 발행한 호가 없습니다.</li>';
    const join = `<div class="issue-join"><p><b>${esc(l.name)}</b> ${esc(l.when)} 아침 8시에 메일로 보냅니다.</p>${link(`#subscribe-${l.id}`, "무료 구독", "btn dark")}</div>`;
    if (!x) { $("letterIssue").innerHTML = `<h2 class="serif">첫 호는 ${dayOf(l.first)}에 발행합니다</h2><p class="post-lead">${esc(l.text)}을 정리해 보냅니다. 발행한 뒤에는 이곳에서 지난 호를 볼 수 있습니다.</p>${join}`; return; }
    const item = ([t, d, due, url]) => `<li><div><b>${url ? link(url, esc(t)) : esc(t)}</b>${d ? `<p>${esc(d)}</p>` : ""}</div>${due ? `<span class="due${due < today ? " over" : ""}">${md(due)} ${due < today ? "접수 마감" : "마감"}</span>` : ""}</li>`;
    const near = [["이전 호", all[i + 1]], ["다음 호", all[i - 1]]].filter(n => n[1]);
    $("letterIssue").innerHTML = `<span class="tag">${issueNo(x)}</span><h2 class="serif">${esc(x.title)}</h2><p class="post-lead">${esc(x.lead)}</p>
      ${x.figures ? `<dl class="figures">${x.figures.map(([v, k]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>` : ""}
      ${x.sections.map(s => `<section><h3>${esc(s.name)}</h3><ul${l.id === "boot" ? ' class="plain"' : ""}>${s.items.map(item).join("")}</ul></section>`).join("")}
      ${x.note ? `<section><h3>${esc(x.note[0])}</h3><p>${esc(x.note[1])}</p></section>` : ""}
      <p class="source">출처: ${esc(x.source)}. 발행본에서 핵심만 간추렸습니다. 접수 전에 원문을 확인하세요.</p>${join}
      <nav class="near" aria-label="다른 호">${near.map(([t, n]) => `<a href="#letters-${l.id}-${n.date}"><span class="meta">${t}</span>${esc(n.title)}</a>`).join("")}</nav>`;
  }

  // 허브 기사에 붙는 '부트캠프 12.14 호 수록' 표시. 그 호가 보관함에 있으면 바로 연다
  const letterBadge = name => {
    const label = `${esc(name.replace("Bootcamp", "부트캠프"))} 호 수록`, [, m, d] = name.match(/(\d+)\.(\d+)$/) || [];
    const x = /^Bootcamp/.test(name) && issuesOf("boot").find(i => i.date.slice(5) === `${m}-${d}`);
    return x ? link(`#letters-boot-${x.date}`, label, "badge") : `<span class="badge">${label}</span>`;
  };

  function itemHtml(x) {
    const meta = [];
    if (x.deadline) { const [t, c] = dday(x.deadline); meta.push(`<span class="dday ${c}">${t}</span> ${md(x.deadline)} 마감`); }
    if (x.src) meta.push(srcText(x));
    if (x.org) meta.push(esc(x.org));
    if (x.region) meta.push(esc(x.region));
    if (x.posting && !x.deadline) meta.push(`${md(x.date)} 게시, 마감일은 원문 확인`);
    x.letters.forEach(l => meta.push(letterBadge(l)));
    const others = x.src && x.src.length > 1 ? `<details><summary>보도한 매체 ${x.src.length}곳</summary><ul>${x.src.map(s => `<li>${link(s.u, esc(s.n))}</li>`).join("")}</ul></details>` : "";
    return `<article class="item">${x.topics.length ? `<span class="tag">${topicText(x)}</span>` : ""}<h3>${link(x.url, esc(x.title))}</h3>${x.text ? `<p>${esc(x.text)}</p>` : ""}<span class="meta">${meta.join(" · ")}</span>${others}</article>`;
  }

  /* ── 대학순위 ── */
  function rankTables() {
    const q = squash(S.q), hit = n => !q || squash(n).includes(q);
    if (!RANK_FIELDS[S.topic]) {
      const rows = D.world.rows.map((r, i) => [i + 1, ...r]);
      return [{
        cols: ["QS", "THE", "CWUR"], all: rows.length, rows: rows.filter(r => hit(r[1])).map(r => [r[0], r[1], r[2], r[3], r[4]]),
        source: `${D.world.eds.map(e => link(e.u, esc(e.e))).join(", ")} · 순서는 QS 기준 · <a href="uniq.html">대학경쟁력에서 자세히 보기</a>`
      }];
    }
    return RANK_FIELDS[S.topic].map(k => {
      const v = D.edurank.data[k];
      const rows = v.rows.map(r => [r[0], UNIV_KO[r[1]] || r[1], r[2], r[1]]);
      return {
        title: `${RANK_NAME[k]} 국내 순위`, cols: ["세계"], all: rows.length,
        rows: rows.filter(r => hit(r[1]) || hit(r[3])).map(r => r.slice(0, 3)),
        source: `${link(v.url, esc(D.edurank.edition.replace(/ \(.*/, "")))} · 국내 ${v.count}개 대학 가운데 상위권과 ${esc(ME)}`
      };
    });
  }

  function drawRank() {
    const tables = rankTables(), total = tables.reduce((n, t) => n + t.all, 0), found = tables.reduce((n, t) => n + t.rows.length, 0);
    const limit = S.q ? Infinity : S.shown;
    const shown = tables.reduce((n, t) => n + Math.min(t.rows.length, limit), 0);
    const html = found ? tables.map(t => t.rows.length ? `<div class="rank-group">${t.title ? `<h3>${t.title}</h3>` : ""}<table class="rank"><thead><tr><th scope="col" class="no">순위</th><th scope="col" class="name">대학</th>${t.cols.map(c => `<th scope="col">${c}</th>`).join("")}</tr></thead><tbody>${t.rows.slice(0, limit).map(([n, name, ...v]) => `<tr${name === ME ? ' class="me"' : ""}><td class="no">${n}</td><td class="name">${esc(name)}</td>${v.map(c => `<td>${esc(c) || "–"}</td>`).join("")}</tr>`).join("")}</tbody></table><p class="source">${t.source}</p></div>` : "").join("") : nothing();
    return [html, shown, S.q ? found : total, "개 대학"];
  }

  const nothing = () => S.q
    ? `<div class="empty"><b>‘${esc(S.q)}’ 검색 결과가 없습니다</b>다른 낱말로 찾거나 전체 주제에서 찾아보세요.<br><button type="button" data-clear="1">검색 지우기</button></div>`
    : `<div class="empty"><b>지금 실린 자료가 없습니다</b>${S.type === "news" ? "기간을 30일로 넓혀 보세요." : "새 공고가 올라오면 이곳에 나타납니다."}<br><button type="button" data-topic="all">전체 주제 보기</button></div>`;

  /* ── 정보허브 그리기 ── */
  function drawHub() {
    const typeCount = Object.fromEntries(TYPES.map(([t]) => [t, t === "rank" ? (hasRank(S.topic) ? -1 : 0) : select({ topic: S.topic, type: t }).length]));
    // 자료가 없는 유형은 숨긴다. 고른 유형이 비어 있으면 그대로 두고 없다고 알린다.
    $("types").innerHTML = TYPES.filter(([t]) => typeCount[t] || t === S.type).map(([t, l]) => `<button type="button" role="tab" data-type="${t}" aria-selected="${t === S.type}">${l}${typeCount[t] >= 0 ? `<span>${num(typeCount[t])}</span>` : ""}</button>`).join("");

    $("topics").innerHTML = TOPICS.filter(([t]) => S.type !== "rank" || hasRank(t)).map(([t, l]) => `<button type="button" data-topic="${t}" aria-pressed="${t === S.topic}">${l}${S.type === "rank" ? "" : `<span>${num(select({ topic: t, type: S.type }).length)}</span>`}</button>`).join("");

    let html, shown, total, unit = "건";
    if (S.type === "rank") [html, shown, total, unit] = drawRank();
    else {
      const list = select(S).sort(S.type !== "news" ? byDeadline : S.sort === "hot" ? (a, b) => b.src.length - a.src.length || byDate(a, b) : byDate);
      total = list.length;
      shown = Math.min(S.shown, total);
      html = total ? list.slice(0, shown).map(itemHtml).join("") : nothing();
    }
    const step = S.type === "rank" ? total - shown : Math.min(PAGE, total - shown);
    $("list").innerHTML = html + (shown < total ? `<button type="button" class="more" data-more="1">${num(step)}${unit} 더 보기</button>` : "");

    $("tools").innerHTML = (S.q ? `<div class="query"><span>‘${esc(S.q)}’ 검색 결과</span><button type="button" data-clear="1">검색 지우기</button></div>` : "")
      + (S.type === "news" ? press(DAYS, S.days, "days") + press(SORTS, S.sort, "sort") : "")
      + (S.type === "job" ? press(KINDS.map(([k, t]) => [k, t, select({ ...S, kind: k }).length]).filter(([k, , n]) => k === S.kind || n).map(([k, t, n]) => [k, `${t} ${num(n)}`]), S.kind, "kind", "kinds") : "")
      + (S.type === "biz" ? '<span class="meta">마감이 가까운 순</span>' : "")
      + `<span class="count">전체 ${num(total)}${unit} 중 <b>${num(shown)}${unit}</b> 표시</span>`;

    $("due").innerHTML = dueList(S.topic, 6) || '<li style="display:block" class="meta">이 주제에는 2주 안에 마감하는 공고가 없습니다.</li>';
  }

  /* ── 대문 그리기 ── */
  function figure(f) {
    if (!f) return "";
    const one = i => { const x = i * 46 + 20, c = i < f.ten ? "#A63A2B" : "#B9B0A1"; return `<circle cx="${x}" cy="15" r="11" fill="${c}"/><path d="M${x - 17} 84V50a17 17 0 0 1 34 0v34z" fill="${c}"/>`; };
    return `<div class="fig"><div><b class="serif">${esc(f.value)}</b><span class="meta">${esc(f.label)}</span></div><svg viewBox="0 0 454 86" role="img" aria-label="열 명 가운데 ${f.ten}명">${[...Array(10).keys()].map(one).join("")}</svg></div>`;
  }

  function uniqBand() {
    const w = D.world.rows.find(r => r[0] === ME), place = D.world.rows.indexOf(w) + 1;
    const fields = Object.entries(RANK_FIELDS).map(([t, [k]]) => [TOPIC[t], (D.edurank.data[k].rows.find(r => UNIV_KO[r[1]] === ME) || [])[0]]).filter(x => x[1]).sort((a, b) => a[1] - b[1]);
    const top = fields.filter(x => x[1] <= 10);
    const ed = D.world.eds.map(e => `${e.l} ${(e.e.match(/\d{4}/) || [""])[0]}`);
    return `<section class="uniq"><div class="wrap"><div><h2 class="serif">${esc(ME)}, ${top.length ? `${top.map(x => x[0]).join(", ")}에서 국내 10위 안` : "분야별 국내 순위"}</h2><p>QS 기준 국내 ${place}번째입니다. 여섯 분야 가운데 ${top.length}곳이 10위 안에 듭니다.</p><div class="ranks">${w.slice(1, 4).map((v, i) => `<div><span>${ed[i]}</span><b>${esc(v)}</b></div>`).join("")}</div><a class="btn" href="uniq.html">대학경쟁력 보기</a></div><div><ul class="bars">${fields.map(([n, r]) => `<li${r <= 10 ? ' class="top"' : ""}><span>${n}</span><i style="width:${Math.max(6, Math.round((21 - r) / 20 * 100))}%"></i><b>${r}위</b></li>`).join("")}</ul><p class="meta" style="color:inherit">${esc(D.edurank.edition.replace(/ \(.*/, ""))} 국내 순위. 막대가 길수록 순위가 높습니다.</p></div></div></section>`;
  }

  const secHead = (t, note, href, more) => `<div class="sec"><h2 class="serif">${t}</h2>${note ? `<span class="meta">${note}</span>` : ""}${href ? `<a href="${href}">${more}</a>` : ""}</div>`;

  function drawHome() {
    const l = LEAD;
    $("home").innerHTML = `<div class="wrap lead"><div><span class="tag">${topicText(l)}</span><h1 class="serif">${link(l.url, esc(l.title))}</h1>${l.text ? `<p class="lead-text">${esc(l.text)}</p>` : ""}<span class="meta">${srcText(l)}</span>${figure(l.figure)}
      <div class="duo">${SECOND.map(x => `<article><span class="tag">${topicText(x)}</span><h3 class="serif">${link(x.url, esc(x.title))}</h3><span class="meta">${srcText(x)}</span></article>`).join("")}</div></div>
      <aside>${secHead("마감 임박", "", address({ ...START, type: "job" }), "채용 전체 보기")}<ul class="due">${dueList("all", 7)}</ul></aside></div>
      <section class="wrap block">${secHead("주제별 브리핑", `${md(built)} ${D.meta.built.slice(11, 16)} 기준`, address(START), "뉴스 전체 보기")}${briefing()}</section>
      ${POSTS.length ? `<section class="wrap block">${secHead("리뷰", "", "#review", "글 모두 보기")}<div class="posts">${postList(POSTS.slice(0, 3))}</div></section>` : ""}
      ${uniqBand()}
      <section class="wrap block">${secHead("뉴스레터", "무료 · 아침 8시 발송", "#letters", "모두 보기")}<div class="letters">${letterCards()}</div></section>`;
  }

  /* ── 리뷰 게시판과 자료실 (내용은 data/board.js) ── */
  const BOARD = window.__BOARD__ || { posts: [], files: [] };
  const GROUPS = [["all", "전체"], ["review", "리뷰"], ["analysis", "분석"], ["summary", "현황 요약"]];
  const GROUP = Object.fromEntries(GROUPS);
  const POSTS = [...BOARD.posts].sort(byDate);
  const fullDate = d => `${d.slice(0, 4)}년 ${md(d)}`;
  const AUTHOR = "jtchoe"; // 리뷰 게시판의 글쓴이는 항상 같다
  const postMeta = x => `<span class="tag">${GROUP[x.group]}</span><span class="meta">${fullDate(x.date)}</span><span class="meta">글 ${AUTHOR}</span>`;

  const postList = list => list.map(p => `<article><div class="post-meta">${postMeta(p)}</div><div><h2 class="serif"><a href="#review-${p.id}">${esc(p.title)}</a></h2><p>${esc(p.summary)}</p></div></article>`).join("");

  /* 본문은 문단 배열이다. "## "로 시작하면 소제목, "- "로 시작하면 목록 한 줄로 보인다. */
  const rich = t => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  const bodyHtml = lines => lines.map(l => l.startsWith("## ") ? `<h2>${rich(l.slice(3))}</h2>` : l.startsWith("- ") ? `<li>${rich(l.slice(2))}</li>` : `<p>${rich(l)}</p>`).join("").replace(/(<li>.*?<\/li>)(?!<li>)/g, "$1</ul>").replace(/(^|<\/p>|<\/h2>|<\/ul>)<li>/g, "$1<ul><li>");

  function drawReview(key) {
    const i = POSTS.findIndex(x => x.id === key), x = POSTS[i];
    if (x) {
      const near = [["다음 글", POSTS[i - 1]], ["이전 글", POSTS[i + 1]]].filter(n => n[1]);
      $("review").innerHTML = `<article class="wrap post"><a class="back" href="#review">글 목록</a><div class="post-meta">${postMeta(x)}</div><h1 class="serif">${esc(x.title)}</h1><p class="post-lead">${esc(x.summary)}</p><div class="post-body">${bodyHtml(x.body)}</div>${x.sources && x.sources.length ? `<div class="post-source"><b>출처</b>${x.sources.map(s => link(s.u, esc(s.n))).join("")}</div>` : ""}${x.note ? `<p class="source end">${esc(x.note)}</p>` : ""}${near.length ? `<nav class="near" aria-label="다른 글">${near.map(([t, n]) => `<a href="#review-${n.id}"><span class="meta">${t}</span>${esc(n.title)}</a>`).join("")}</nav>` : ""}</article>`;
      return;
    }
    const g = GROUP[key] ? key : "all", list = POSTS.filter(p => g === "all" || p.group === g);
    $("review").innerHTML = `<div class="wrap page-title"><h1 class="serif">리뷰</h1><p>신산업과 대학을 직접 읽고 분석한 글입니다</p></div><div class="wrap"><nav class="tabs" aria-label="글 분류">${GROUPS.map(([k, t]) => `<a href="#review${k === "all" ? "" : `-${k}`}"${k === g ? ' aria-current="page"' : ""}>${t}<span>${POSTS.filter(p => k === "all" || p.group === k).length}</span></a>`).join("")}</nav><div class="posts">${postList(list) || '<div class="empty"><b>첫 글을 준비하고 있습니다</b></div>'}</div></div>`;
  }

  function drawFiles() {
    $("files").innerHTML = (BOARD.notice ? `<p class="notice">${esc(BOARD.notice)}</p>` : "") + (BOARD.files.length
      ? `<ul class="files">${BOARD.files.map(f => `<li><span class="kind">${esc(f.kind)}</span><div><h2>${esc(f.title)}</h2><p>${esc(f.text)}</p><span class="meta">${esc(f.meta)}</span></div><button type="button" class="btn dark" disabled>${esc(f.button || "회원 전용")}</button></li>`).join("")}</ul>`
      : '<div class="empty"><b>자료를 준비하고 있습니다</b></div>');
  }

  /* ── 무료 구독 신청 ── */
  const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  function drawJoin(id) {
    const all = !FRONT.letters.some(l => l.id === id && l.form);
    $("join").innerHTML = `<fieldset class="pick"><legend>1. 받을 뉴스레터</legend>
        ${FRONT.letters.map(l => `<label${l.form ? "" : ' class="off"'}><input type="checkbox" name="letter" value="${l.id}"${!l.form ? " disabled" : all || l.id === id ? " checked" : ""}><span class="day">${esc(l.when)}</span><span><b class="serif">${esc(l.name)}</b><span>${esc(l.text)}</span></span><span class="meta">${l.form ? latest(l) : "신청 준비 중"}</span></label>`).join("")}
        <p class="error" id="letterError" role="alert" hidden>뉴스레터를 하나 이상 골라 주세요.</p></fieldset>
      <div class="who"><h2>2. 받을 주소</h2>
        <label for="email">이메일</label><input id="email" type="email" autocomplete="email" inputmode="email" placeholder="name@example.com" aria-describedby="emailError"><p class="error" id="emailError" role="alert" hidden>이메일 주소를 확인해 주세요.</p>
        <label for="name">이름 <span>(선택)</span></label><input id="name" autocomplete="name">
        <label class="agree"><input type="checkbox" id="agree"><span>개인정보 수집·이용에 동의합니다</span></label>
        <p class="error" id="agreeError" role="alert" hidden>동의하셔야 뉴스레터를 보내 드릴 수 있습니다.</p>
        <ul class="terms"><li><b>항목</b>이메일, 이름(선택), 받을 뉴스레터</li><li><b>목적</b>뉴스레터 발송과 구독 관리</li><li><b>보관</b>구독을 해지할 때까지</li></ul><p class="meta">동의하지 않으실 수 있으며, 이 경우 뉴스레터를 보내 드릴 수 없습니다.</p>
        <button class="btn dark" type="submit">무료로 구독하기</button><p class="error" id="sendError" role="alert" hidden>보내지 못했습니다. 인터넷 연결을 확인하고 다시 눌러 주세요.</p>
        <p class="meta">메일 아래 수신거부 링크로 언제든 해지할 수 있습니다. <a href="privacy.html">개인정보 처리방침</a></p></div>`;
  }
  $("join").addEventListener("submit", async e => {
    e.preventDefault();
    const ids = [...document.querySelectorAll("[name=letter]:checked")].map(x => x.value), picked = FRONT.letters.filter(l => ids.includes(l.id)), mail = $("email").value.trim();
    const bad = [["letterError", !ids.length, "join"], ["emailError", !EMAIL.test(mail), "email"], ["agreeError", !$("agree").checked, "agree"]];
    bad.forEach(([k, no]) => { $(k).hidden = !no; });
    $("email").setAttribute("aria-invalid", String(bad[1][1]));
    const first = bad.find(x => x[1]);
    if (first) { (first[2] === "join" ? document.querySelector("[name=letter]") : $(first[2])).focus(); return; }
    const F = FRONT.form, body = new URLSearchParams([[F.email, mail], [F.name, $("name").value.trim()], [F.agree, "동의합니다"]]), go = e.target.querySelector("[type=submit]");
    picked.forEach(l => body.append(F.letter, l.form));
    go.disabled = true;
    go.textContent = "보내는 중";
    try {
      await fetch(F.url, { method: "POST", mode: "no-cors", body });
    } catch {
      go.disabled = false;
      go.textContent = "무료로 구독하기";
      $("sendError").hidden = false;
      return;
    }
    $("join").innerHTML = `<div class="done" tabindex="-1" role="status"><h2 class="serif">구독 신청을 받았습니다</h2><p>${esc(mail)} 주소로 아래 뉴스레터를 보내 드립니다.</p><ul>${picked.map(l => `<li><span class="day">${esc(l.when)}</span><b>${esc(l.name)}</b></li>`).join("")}</ul><p class="meta">첫 메일이 보이지 않으면 스팸함을 확인해 주세요.</p><a class="btn dark" href="#hub">정보허브 보기</a></div>`;
    $("join").firstChild.focus();
    window.scrollTo(0, 0);
  });

  /* ── 움직임 ── */
  const go = change => {
    Object.assign(S, change, { shown: S.type === "rank" || change.type === "rank" ? RANK_PAGE : PAGE });
    if (change.topic && S.type === "rank" && !hasRank(S.topic)) S.type = "news";
    if (S.type === "rank") S.shown = RANK_PAGE;
    if (S.type !== "job") S.kind = "all";
    const a = address(S);
    if (location.hash === a) drawHub(); else location.hash = a;
  };

  $("hub").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    const d = b.dataset;
    if (d.topic) go({ topic: d.topic });
    else if (d.type) go({ type: d.type });
    else if (d.days) go({ days: d.days });
    else if (d.sort) go({ sort: d.sort });
    else if (d.kind) { S.kind = d.kind; S.shown = PAGE; drawHub(); }
    else if (d.clear) { S.q = $("q").value = ""; go({}); }
    else if (d.more) { S.shown = S.type === "rank" ? Infinity : S.shown + PAGE; drawHub(); }
  });

  let wait;
  $("q").addEventListener("input", e => {
    clearTimeout(wait);
    wait = setTimeout(() => {
      S.q = e.target.value.trim();
      if (!location.hash.startsWith("#hub")) location.hash = "#hub";
      else go({});
    }, 150);
  });
  $("q").addEventListener("keydown", e => {
    if (e.key === "Enter") { closeMenu(); $("types").scrollIntoView({ block: "start" }); }
  });

  const closeMenu = () => { $("nav").classList.remove("open"); $("menuBtn").setAttribute("aria-expanded", "false"); };
  $("menuBtn").addEventListener("click", () => $("menuBtn").setAttribute("aria-expanded", String($("nav").classList.toggle("open"))));
  $("nav").addEventListener("click", e => { if (e.target.closest("a")) closeMenu(); });

  const PAGES = ["letters", "intl", "subscribe", "review", "library"];
  let last = "";
  function route() {
    const h = location.hash, view = h.startsWith("#hub") ? "hub" : h.startsWith("#review") ? "review" : h.startsWith("#subscribe") ? "subscribe" : h.startsWith("#letters") ? "letters" : PAGES.includes(h.slice(1)) ? h.slice(1) : "home";
    if (h === "#main") return;
    for (const v of ["home", "hub", ...PAGES]) $(v).hidden = v !== view;
    if (view === "hub") {
      if (last !== "hub") S.shown = PAGE;
      readAddress(h);
      if (S.type === "rank" && S.shown === PAGE) S.shown = RANK_PAGE;
      drawHub();
    }
    const tab = view === "hub" && S.topic === "biz" ? "startup" : view;
    document.querySelectorAll("[data-view]").forEach(a => a.dataset.view === tab ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    if (view === "review") drawReview(h.slice(8));
    if (view === "letters") drawLetters(h.slice(8));
    if (view === "subscribe") drawJoin(h.slice(11));
    // 같은 화면 안에서 거르기만 할 때는 읽던 자리를 지킨다
    const place = view === "letters" ? h : view === "review" && POSTS.some(x => x.id === h.slice(8)) ? h : view;
    if (place !== last) window.scrollTo(0, 0);
    last = place;
  }

  const t = new Date(today + "T00:00:00Z");
  $("date").textContent = `${t.getUTCFullYear()}년 ${md(today)} ${"일월화수목금토"[t.getUTCDay()]}요일 · 자료 ${md(built)} ${D.meta.built.slice(11, 16)} 갱신`;
  $("briefBand").innerHTML = `<div class="wrap">${secHead("오늘의 주제별 브리핑", "주제마다 한 건을 골랐습니다")}${briefing()}</div>`;
  drawHome();
  drawFiles();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  window.addEventListener("hashchange", route);
  route();
})();
