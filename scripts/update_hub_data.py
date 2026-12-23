#!/usr/bin/env python3
"""
nova/task Info-Hub Daily Data Auto-Updater (data/hub_data.js ONLY)
- Strictly updates ONLY data/hub_data.js (never touches index.html, uniq.html, bootcamp/, sw.js)
- Zero third-party dependencies (Python 3 stdlib only)
- Incremental merge: preserves static structures & existing non-expired items, adds fresh RSS news/notices/jobs
"""
import datetime
import email.utils
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.strftime("%Y-%m-%d")
CUTOFF_DATE = (NOW - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
EXPIRE_CUTOFF = (NOW - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

UA = "Mozilla/5.0 (compatible; NovaTaskHubBot/3.0; +https://novatask.co.kr)"

DIRECT_FEEDS = [
    ("AI타임스", "https://www.aitimes.com/rss/allArticle.xml", ["ai"], []),
    ("로봇신문", "https://www.irobotnews.com/rss/allArticle.xml", ["robot"], []),
    ("인공지능신문", "https://www.aitimes.kr/rss/allArticle.xml", ["ai"], []),
    ("지디넷코리아", "https://feeds.feedburner.com/zdkorea", [], []),
    ("전자신문", "https://rss.etnews.com/Section901.xml", [], []),
    ("전자신문", "https://rss.etnews.com/Section902.xml", [], []),
    ("한국대학신문", "https://news.unn.net/rss/allArticle.xml", [], ["university"]),
    ("교수신문", "https://www.kyosu.net/rss/allArticle.xml", [], ["university"]),
    ("베리타스알파", "https://www.veritas-a.com/rss/allArticle.xml", [], ["university"]),
]

GNEWS_QUERIES = [
    ("기업마당 OR 중소벤처기업부 지원사업 참여기업 모집 공고 when:7d", [], ["jobs"]),
    ("로봇 휴머노이드 OR 피지컬AI OR 협동로봇 when:3d", ["robot"], []),
    ("생성형AI OR 에이전트AI OR 온디바이스AI when:3d", ["ai"], []),
    ("글로컬대학 OR 경북대 OR 대학 재정지원사업 OR RISE 앵커 when:5d", [], ["university"]),
    ("경북대 부트캠프 OR 첨단산업 인재양성 부트캠프 로봇 when:14d", ["robot"], ["university", "bootcamp"]),
    ("스마트모빌리티 OR 자율주행 OR UAM 도심항공교통 when:5d", ["mobility"], []),
    ("우주항공청 OR 뉴스페이스 OR 위성 발사체 when:7d", ["space"], []),
    ("바이오 신약 OR AI신약 개발 임상 when:5d", ["bio"], []),
    ("의생명 OR 디지털헬스케어 OR 의료AI when:5d", ["medlife"], []),
    ("예비창업패키지 OR 초기창업패키지 OR K-Startup 모집 공고 when:7d", [], ["jobs"]),
    ("로봇 AI 대학생 현장실습 OR 인턴십 모집 when:7d", ["robot", "ai"], ["jobs"]),
]

FIELD_KW = {
    "robot": ["로봇", "휴머노이드", "협동로봇", "AMR", "AGV", "로보틱스", "ROS", "피지컬 AI", "피지컬AI", "액추에이터", "그리퍼", "드론"],
    "ai": ["AI", "인공지능", "LLM", "생성형", "딥러닝", "머신러닝", "에이전트", "GPU", "NPU", "반도체", "VLA", "챗GPT", "클로드", "제미나이", "오픈AI", "앤트로픽"],
    "mobility": ["모빌리티", "자율주행", "전기차", "배터리", "UAM", "SDV", "전장", "라이다", "완성차", "현대차", "테슬라"],
    "space": ["우주", "항공", "위성", "발사체", "누리호", "우주항공청", "뉴스페이스", "방산", "항공우주"],
    "bio": ["바이오", "신약", "제약", "임상", "항체", "유전자", "세포치료", "줄기세포", "ADC"],
    "medlife": ["의생명", "의료AI", "헬스케어", "의료기기", "디지털치료", "뇌과학", "진단", "재활로봇", "병원"],
}

UNIV_KW = ["대학", "경북대", "글로컬", "RISE", "앵커", "교육부", "연구재단", "NRF", "교수", "캠퍼스", "대학원", "산학협력", "학술연구", "등록금", "입시"]
BOOT_KW = ["부트캠프", "인재양성", "첨단산업 인재", "단기 집중교육", "ROS2", "KIAT", "경북대 로봇"]
JOB_KW = ["채용", "모집", "구인", "인턴", "연구원 모집", "신입", "경력직", "공개채용", "연수생", "현장실습"]
NOTICE_KW = ["모집", "공고", "지원사업", "채용", "신청", "접수", "선정", "참여기업"]
INDUSTRY_KW = ["기업", "스타트업", "투자 유치", "투자유치", "수주", "양산", "출시", "매출", "상장", "공급 계약", "MOU", "협약"]
STARTUP_KW = ["창업", "예비창업", "초기창업", "액셀러레이팅", "스타트업 모집", "TIPS", "K-Startup"]
INTERN_KW = ["현장실습", "인턴", "인턴십", "체험형", "연수생"]


def fetch_url(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def clean_text(s):
    if not s:
        return ""
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def norm_title(t):
    t = re.sub(r"[^0-9a-zA-Z가-힣]+", "", (t or "").lower())
    return t[:50]


def parse_pubdate(raw):
    if not raw:
        return NOW.strftime("%Y-%m-%dT%H:%M"), TODAY
    raw = raw.strip()
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=KST)
        dt = dt.astimezone(KST)
        return dt.strftime("%Y-%m-%dT%H:%M"), dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    m = re.search(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})(?:[T\s](\d{1,2}):(\d{2}))?", raw)
    if m:
        y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
        hh, mm = int(m.group(4) or 9), int(m.group(5) or 0)
        return f"{y:04d}-{mo:02d}-{da:02d}T{hh:02d}:{mm:02d}", f"{y:04d}-{mo:02d}-{da:02d}"
    return NOW.strftime("%Y-%m-%dT%H:%M"), TODAY


def has_kw(text, kws):
    for w in kws:
        if w.isascii() and len(w) <= 4:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])", text):
                return True
        elif w in text:
            return True
    return False


def classify(title, summary, hint_f, hint_sec, source_name):
    text = f"{title} {summary or ''}"
    fields = list(dict.fromkeys(hint_f))
    for fk, kws in FIELD_KW.items():
        if fk not in fields and has_kw(text, kws):
            fields.append(fk)

    secs = list(dict.fromkeys(hint_sec))
    if "university" not in secs and has_kw(text, UNIV_KW):
        secs.append("university")
    if "bootcamp" not in secs and has_kw(text, BOOT_KW):
        secs.append("bootcamp")
    is_job = has_kw(title, JOB_KW) or (source_name in ("공공기관 채용(ALIO)",) and has_kw(text, JOB_KW))
    if "jobs" not in secs and is_job:
        secs.append("jobs")

    is_notice = source_name in ("기업마당", "K-Startup", "공공기관 채용(ALIO)") or has_kw(title, NOTICE_KW)
    k = "notice" if is_notice else "news"
    jb = 1 if is_job else 0

    rows = ["general"]
    for fk in fields:
        if fk not in rows:
            rows.append(fk)
    if "university" in secs and "university" not in rows:
        rows.append("university")
    if "bootcamp" in secs and "bootcamp" not in rows:
        rows.append("bootcamp")
    if is_job:
        rows.append("jobs_adv" if fields else "jobs_gen")
    if has_kw(text, INDUSTRY_KW) and "industry" not in rows:
        rows.append("industry")
    if has_kw(text, STARTUP_KW) and "startup" not in rows:
        rows.append("startup")
    if has_kw(text, INTERN_KW) and "intern" not in rows:
        rows.append("intern")

    return fields, secs, rows, k, jb


def parse_rss_items(xml_bytes, default_src, hint_f, hint_sec, is_gnews=False, limit=25):
    items = []
    try:
        root = ET.fromstring(xml_bytes)
    except Exception:
        return items

    # Support RSS 2.0 (<item>) and Atom (<entry>)
    nodes = root.findall(".//item")
    if not nodes:
        nodes = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    for node in nodes[:limit]:
        def get_tag(names):
            for n in names:
                el = node.find(n)
                if el is not None and (el.text or el.attrib.get("href")):
                    return el.text or el.attrib.get("href")
            return ""

        title = clean_text(get_tag(["title", "{http://www.w3.org/2005/Atom}title"]))
        link = clean_text(get_tag(["link", "{http://www.w3.org/2005/Atom}link"]))
        pub = get_tag(["pubDate", "published", "updated", "{http://www.w3.org/2005/Atom}published", "{http://www.w3.org/2005/Atom}updated", "{http://purl.org/dc/elements/1.1/}date"])
        desc = clean_text(get_tag(["description", "summary", "{http://www.w3.org/2005/Atom}summary"]))
        src_name = default_src

        if is_gnews:
            src_el = node.find("source")
            if src_el is not None and src_el.text:
                src_name = clean_text(src_el.text)
            # Strip trailing " - 언론사명" from Google News title
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                if len(parts[0]) >= 10:
                    title = parts[0].strip()
                    if not src_name or src_name == "Google News":
                        src_name = parts[1].strip()
            desc = ""  # Google News description is just HTML links

        if not title or len(title) < 8 or not link.startswith("http"):
            continue

        d_iso, d0 = parse_pubdate(pub)
        if d0 < CUTOFF_DATE or d0 > (NOW + datetime.timedelta(days=2)).strftime("%Y-%m-%d"):
            continue

        summary = desc[:180] if desc and len(desc) > 15 else None
        fields, secs, rows, k, jb = classify(title, summary, hint_f, hint_sec, src_name)

        # For general broad feeds (전자신문/헬로티), keep only relevant domain items
        if not hint_f and not hint_sec and not fields and not secs and "startup" not in rows:
            continue

        items.append({
            "t": title,
            "s": summary,
            "d": d_iso,
            "d0": d0,
            "k": k,
            "jb": jb,
            "f": fields,
            "sec": secs,
            "src": [{"n": src_name or "뉴스", "u": link}],
            "r": rows,
        })
    return items


def prune_expired(items, min_keep=1):
    if not isinstance(items, list):
        return items
    active = []
    for it in items:
        dl = str(it.get("deadline") or "")
        m = re.search(r"(\d{4}-\d{2}-\d{2})", dl)
        if m and m.group(1) < EXPIRE_CUTOFF:
            continue
        active.append(it)
    return active if len(active) >= min_keep else items


def main():
    repo_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    data_path = repo_root / "data" / "hub_data.js"
    if not data_path.exists():
        print(f"ERROR: {data_path} not found", file=sys.stderr)
        return 1

    raw = data_path.read_text(encoding="utf-8")
    eq = raw.find("=")
    if eq < 0:
        print("ERROR: invalid hub_data.js format", file=sys.stderr)
        return 1

    prefix = raw[: eq + 1]
    body = raw[eq + 1 :].strip()
    has_semi = body.endswith(";")
    data = json.loads(body[:-1] if has_semi else body)

    existing = data.get("clusters", [])
    max_id = max((int(c.get("id", 0)) for c in existing if isinstance(c.get("id"), int)), default=4000)

    seen_urls = set()
    seen_titles = set()
    for c in existing:
        seen_titles.add(norm_title(c.get("t", "")))
        for s in c.get("src", []):
            if s.get("u"):
                seen_urls.add(s["u"])

    fetched = []
    ok_feeds = 0
    for name, url, hf, hs in DIRECT_FEEDS:
        try:
            xml_bytes = fetch_url(url)
            got = parse_rss_items(xml_bytes, name, hf, hs, is_gnews=False, limit=30)
            fetched.extend(got)
            ok_feeds += 1
            print(f"  [OK] {name}: {len(got)} items")
        except Exception as e:
            print(f"  [WARN] {name} failed: {e}")

    for q, hf, hs in GNEWS_QUERIES:
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=ko&gl=KR&ceid=KR:ko"
        try:
            xml_bytes = fetch_url(url)
            got = parse_rss_items(xml_bytes, "Google News", hf, hs, is_gnews=True, limit=18)
            fetched.extend(got)
            ok_feeds += 1
            print(f"  [OK] GNews({q[:18]}...): {len(got)} items")
        except Exception as e:
            print(f"  [WARN] GNews({q[:18]}...) failed: {e}")

    added = 0
    for it in fetched:
        u = it["src"][0]["u"]
        nt = norm_title(it["t"])
        if u in seen_urls or nt in seen_titles or not nt:
            continue
        max_id += 1
        it["id"] = max_id
        existing.append(it)
        seen_urls.add(u)
        seen_titles.add(nt)
        added += 1

    # Filter rolling 30-day window (always keep at least 600 newest items)
    existing.sort(key=lambda x: str(x.get("d", "")), reverse=True)
    recent = [c for c in existing if str(c.get("d0", "")) >= CUTOFF_DATE]
    if len(recent) < 600:
        recent = existing[:1500]
    else:
        recent = recent[:1500]

    # Safety validation before mutating
    if len(recent) < 300:
        print(f"ERROR: cluster count unexpectedly low ({len(recent)}), aborting write", file=sys.stderr)
        return 1

    data["clusters"] = recent

    # Prune expired jobs/lnotices safely (never empty a non-empty bucket)
    if isinstance(data.get("jobs"), dict):
        for k, v in list(data["jobs"].items()):
            if isinstance(v, list) and v:
                data["jobs"][k] = prune_expired(v, min_keep=1)
    if isinstance(data.get("lnotices"), list) and data["lnotices"]:
        # Deduplicate lnotices by title while pruning expired
        pruned_ln = prune_expired(data["lnotices"], min_keep=3)
        seen_ln = set()
        dedup_ln = []
        for x in pruned_ln:
            kt = (x.get("title") or "").strip()
            if kt and kt not in seen_ln:
                seen_ln.add(kt)
                dedup_ln.append(x)
        data["lnotices"] = dedup_ln

    # Update meta
    meta = data.setdefault("meta", {})
    meta["built"] = NOW.strftime("%Y-%m-%dT%H:%M+09:00")
    meta["jobs_issue"] = TODAY
    meta["items"] = max(int(meta.get("items", 0)), len(recent)) + added

    out_str = f"{prefix} {json.dumps(data, ensure_ascii=False)};\n"
    # Final JSON roundtrip check
    json.loads(out_str[out_str.find("=") + 1 :].strip().rstrip(";"))

    tmp_path = data_path.with_suffix(".js.tmp")
    tmp_path.write_text(out_str, encoding="utf-8")
    tmp_path.replace(data_path)

    print(f"SUCCESS: ok_feeds={ok_feeds}, added={added}, total_clusters={len(recent)}, built={meta['built']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
