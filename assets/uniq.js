/* 대학경쟁력: 순위 자료(data/hub_data.js)를 탭, 검색, 정렬이 되는 표 하나로 보여 준다 */
(() => {
  const D = window.__HUB_DATA__, U = window.__UNIV__, ME = D.meta.target_univ;
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const ROWS = D.world.rows.map(([name, qs, the, cwur], i) => ({ no: i + 1, name, qs, the, cwur, type: U.info[name][0], area: U.info[name][1] }));
  const BY_NAME = Object.fromEntries(ROWS.map(r => [r.name, r]));
  const FIELDS = [["robot", "로봇", "robot"], ["ai", "AI", "ai"], ["mobility", "스마트모빌리티", "automotive"], ["space", "우주항공", "aerospace"], ["bio", "바이오·신약", "pharmacology"], ["medlife", "의생명", "bioengineering"]];
  const fieldRows = key => D.edurank.data[key].rows.map(([no, en, world]) => { const name = U.ko[en] || en; return { no, edu: world, qs: "", the: "", cwur: "", ...BY_NAME[name], name, no }; });
  const GROUPS = [["public", "국공립", r => /국립|공립/.test(r.type)], ["private", "사립", r => r.type === "사립"], ["science", "과학기술원", r => r.type === "과기원"],
    ["capital", "수도권", r => r.area === "수도권"], ["yeongnam", "영남권", r => r.area === "영남권"], ["honam", "호남권", r => r.area === "호남권"], ["chungcheong", "충청권", r => r.area === "충청권"], ["gangwon", "강원·제주", r => /강원|제주/.test(r.area)]];
  const WEIGHTS = [["추세", 40], ["성장률", 25], ["정책", 15], ["학령인구", 10], ["지역산업", 10]];
  const AREAS = [["학생", 25], ["교원", 10], ["연구", 20], ["산학·창업", 15], ["국제화", 5], ["정부사업", 25]];
  const COLS = { no: "순", name: "대학", edu: "EduRank", qs: "QS", the: "THE", cwur: "CWUR", type: "설립", area: "권역" };
  const PAGE = 20, OLD = { s1: "total", s2: "group", s3: "field", s4: "trend", s5: "design", ind: "design" };
  const S = { tab: "total", pick: "", sort: "no", down: false, all: false, q: "" };

  // "=481", "501–550", "1201+" 은 앞 숫자로 견준다. 빈칸은 늘 맨 뒤에 둔다.
  const value = (r, k) => k === "name" || k === "type" || k === "area" ? r[k] : parseInt(String(r[k]).replace(/[^\d]*/, ""), 10) || null;
  const order = list => [...list].sort((a, b) => {
    const x = value(a, S.sort), y = value(b, S.sort);
    if (x === null || y === null) return (x === null) - (y === null) || a.no - b.no;
    return (typeof x === "string" ? x.localeCompare(y, "ko") : x - y) * (S.down ? -1 : 1) || a.no - b.no;
  });
  const plain = s => s.toLowerCase().replace(/\s/g, "").replace(/대학교?$/, "대");
  const EN = {};
  Object.entries(U.ko).forEach(([en, ko]) => { EN[ko] = en.toLowerCase().replace(/\s/g, ""); });
  const hit = (r, q) => [r.name, U.alias[r.name] || "", EN[r.name] || ""].some(t => t.toLowerCase().replace(/\s/g, "").includes(q));
  const mark = name => {
    const i = S.q ? name.toLowerCase().indexOf(plain(S.q)) : -1;
    return i < 0 ? esc(name) : `${esc(name.slice(0, i))}<mark>${esc(name.slice(i, i + plain(S.q).length))}</mark>${esc(name.slice(i + plain(S.q).length))}`;
  };

  function current() {
    if (S.tab === "field") return { rows: fieldRows(FIELDS.find(f => f[0] === S.pick)[2]), cols: ["no", "name", "edu", "qs", "the", "cwur"] };
    const g = S.tab === "group" && GROUPS.find(x => x[0] === S.pick);
    return { rows: g ? ROWS.filter(g[2]) : ROWS, cols: ["no", "name", "qs", "the", "cwur", "type", "area"] };
  }

  function drawTable() {
    const { rows, cols } = current(), q = plain(S.q), found = order(q ? rows.filter(r => hit(r, q)) : rows);
    const shown = q || S.all ? found : found.slice(0, PAGE);
    $("count").innerHTML = q ? `검색 결과 <b>${found.length}곳</b>` : `전체 ${rows.length}곳 중 <b>${shown.length}곳</b> 표시`;
    $("table").innerHTML = found.length ? `<div class="scroll"><table class="rank wide"><thead><tr>${cols.map(k => {
      const on = S.sort === k, label = k === "no" && S.tab === "field" ? "국내" : COLS[k];
      return `<th scope="col" class="c-${k}" aria-sort="${on ? (S.down ? "descending" : "ascending") : "none"}"><button type="button" data-sort="${k}">${label}<i aria-hidden="true">${on ? (S.down ? "▼" : "▲") : "↕"}</i></button></th>`;
    }).join("")}</tr></thead><tbody>${shown.map(r => `<tr${r.name === ME ? ' class="me"' : ""}>${cols.map(k => k === "name" ? `<th scope="row" class="c-name">${mark(r.name)}</th>` : `<td class="c-${k}">${esc(r[k]) || "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
      + (shown.length < found.length ? `<button type="button" class="more" data-more="1">나머지 ${found.length - shown.length}곳 더 보기</button>` : "")
      : `<div class="empty"><b>'${esc(S.q)}' 검색 결과가 없습니다</b><p>${S.tab === "total" ? "QS, THE, CWUR 가운데 한 곳에라도 순위가 있는 59개 대학만 싣습니다." : "지금 고른 표에 없는 대학입니다."}</p>${S.tab === "total" ? "" : '<button type="button" data-total="1">전체 대학에서 찾기</button>'}</div>`;
  }

  function drawRanks() {
    const list = S.tab === "group" ? GROUPS.map(g => [g[0], g[1], ROWS.filter(g[2]).length]) : S.tab === "field" ? FIELDS.map(f => [f[0], f[1], ""]) : [];
    $("picks").hidden = !list.length;
    $("picks").innerHTML = `<div class="seg kinds">${list.map(([k, t, n]) => `<a href="#${S.tab}-${k}"${k === S.pick ? ' aria-current="page"' : ""}>${t}${n ? ` ${n}` : ""}</a>`).join("")}</div>`;
    drawTable();
    if (S.tab === "field") {
      const f = D.edurank.data[FIELDS.find(x => x[0] === S.pick)[2]];
      $("note").innerHTML = `<a href="${esc(f.url)}" target="_blank" rel="noopener">EduRank ${esc(f.subject)}</a> 국내 ${f.count}곳 가운데 1~15위입니다. 경북대가 15위 밖이면 맨 아래에 더했습니다. 국내와 EduRank 칸은 분야 순위, QS·THE·CWUR 칸은 비교용 종합 세계 순위입니다.`;
    } else $("note").innerHTML = "순서는 QS 2027 국내 순서이며, QS에 없는 대학은 THE, CWUR 순으로 뒤에 놓았습니다. =는 공동 순위, –는 순위가 없다는 뜻입니다. 설립 구분과 권역은 대학알리미 2025년 공시 기준입니다.";
  }

  function route() {
    const h = location.hash.slice(1);
    if (h === "main") return;
    const [tab, pick] = (OLD[h] || h || "total").split("-");
    S.tab = ["total", "group", "field", "trend", "design"].includes(tab) ? tab : "total";
    const list = S.tab === "group" ? GROUPS : S.tab === "field" ? FIELDS : [];
    S.pick = (list.find(x => x[0] === pick) || list[0] || [""])[0];
    Object.assign(S, { sort: "no", down: false, all: false });
    document.querySelectorAll("#tabs a").forEach(a => a.hash === `#${S.tab}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    const on = document.querySelector("#tabs [aria-current]");
    on.parentNode.scrollLeft = on.offsetLeft - on.parentNode.offsetLeft - 40;
    const ranks = !["trend", "design"].includes(S.tab);
    $("ranks").hidden = !ranks;
    $("trend").hidden = S.tab !== "trend";
    $("design").hidden = S.tab !== "design";
    if (ranks) drawRanks();
  }

  const fieldRank = (name, key) => (fieldRows(key).find(r => r.name === name) || {}).no;
  function drawFixed() {
    const me = BY_NAME[ME], eds = D.world.eds.map(e => `${e.l} ${(e.e.match(/\d{4}/) || [""])[0]}`);
    const mine = FIELDS.map(f => [f[1], fieldRank(ME, f[2])]).filter(x => x[1]).sort((a, b) => a[1] - b[1]);
    $("glance").innerHTML = `<section><div class="sec"><h2 class="serif">${esc(ME)} 한눈에</h2></div><div class="ranks">${[me.qs, me.the, me.cwur].map((v, i) => `<div><span>${esc(eds[i])}</span><b>${esc(v)}</b></div>`).join("")}</div><ul class="bars">${mine.map(([t, n]) => `<li${n <= 10 ? ' class="top"' : ""}><span>${t}</span><i style="width:${Math.max(6, (21 - n) * 5)}%"></i><b>${n}위</b></li>`).join("")}</ul><p class="source">EduRank 2026 국내 순위. 막대가 길수록 순위가 높습니다.</p></section>
      <section><div class="sec"><h2 class="serif">UNIQ 지표 배점</h2><a href="#design">자세히</a></div><ul class="points">${AREAS.map(([t, n]) => `<li><span>${t}</span><b>${n}</b></li>`).join("")}</ul></section>`;
    const i = ROWS.indexOf(me), near = ROWS.slice(Math.max(0, i - 2), i + 3);
    $("near").innerHTML = `<div class="scroll"><table class="rank wide around"><thead><tr><th scope="col" class="c-name">대학</th><th scope="col">QS</th>${FIELDS.map(f => `<th scope="col">${f[1]}</th>`).join("")}</tr></thead><tbody>${near.map(r => `<tr${r === me ? ' class="me"' : ""}><th scope="row" class="c-name">${esc(r.name)}</th><td>${esc(r.qs)}</td>${FIELDS.map(f => `<td>${fieldRank(r.name, f[2]) || "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
    $("weights").innerHTML = WEIGHTS.map(([t, n]) => `<li class="top"><span>${t}</span><i style="width:${n * 2}%"></i><b>${n}</b></li>`).join("");
  }

  $("ranks").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.sort) {
      S.down = S.sort === b.dataset.sort && !S.down;
      S.sort = b.dataset.sort;
      drawTable();
      document.querySelector(`[data-sort="${S.sort}"]`).focus();
    } else if (b.dataset.more) { S.all = true; drawTable(); } else if (b.dataset.total) location.hash = "#total";
  });
  $("q").addEventListener("input", e => { S.q = e.target.value.trim(); drawTable(); });
  drawFixed();
  window.addEventListener("hashchange", route);
  route();
})();
