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
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.strftime("%Y-%m-%d")
CUTOFF_DATE = (NOW - datetime.timedelta(days=30)).strftime("%Y-%m-%d")
EXPIRE_CUTOFF = (NOW - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

SAME_STORY = 0.62   # 제목이 이만큼 겹치면 같은 사건으로 본다
KEEP_DAYS = 30      # 뉴스와 마감일이 없는 공고·채용은 30일, 마감일이 있으면 마감일까지 싣는다 (2027-01-02 결정)
MAX_ITEMS = 4000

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
BOOT_KW = ["부트캠프", "첨단산업 인재", "단기 집중교육", "ROS2", "경북대 로봇"]
JOB_KW = ["채용", "구인", "인턴", "연구원 모집", "교수 초빙", "직원 모집", "신입사원", "경력직", "연수생 모집", "현장실습"]
# 대학 입학 모집과 이미 끝난 일의 보도는 채용이나 사업공고가 아니다 (2027-01-01)
ADMISSION_KW = ["정시", "수시", "입시", "신입생", "편입", "모집단위", "모집요강", "원서접수", "원서 접수", "경쟁률", "계약학과", "모집정지", "모집 중단", "수험생", "입학"]
# "전주공고"(학교)·"인공고관절"·"항공모빌리티"·"공모금액"을 공고·공모로 잘못 읽지 않게 앞뒤 글자를 본다
NOTICE_RE = re.compile(r"모집|접수|공채|초빙|까지 신청|(?:^|[\s」’'\])]|모집|채용|재|통합|수정|연장|대회|사업|계획|결과|신청|과제|추가|지원)공고|(?<![항가-힣])공모(?!금액|전|주)|신규과제 공모")
DONE_KW = ["선정돼", "선정됐", "에 선정", "기관 선정", "대학 선정", "수상", "표창", "성료", "마무리", "업무협약", "MOU", "체결", "개최", "성과공유회", "수료식", "삭제", "급감", "급증", "증가", "시사", "포착", "선정결과", "면접", "맞손"]
INDUSTRY_KW = ["기업", "스타트업", "투자 유치", "투자유치", "수주", "양산", "출시", "매출", "상장", "공급 계약", "MOU", "협약"]
STARTUP_KW = ["창업", "예비창업", "초기창업", "액셀러레이팅", "스타트업 모집", "TIPS", "K-Startup"]
INTERN_KW = ["현장실습", "인턴", "인턴십", "체험형", "연수생"]


def fetch_url(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_feed(url):
    """언론 RSS는 접속이 끊기면 한 번만 더 받는다."""
    try:
        return fetch_url(url)
    except urllib.error.HTTPError:
        raise
    except OSError:
        time.sleep(4)
        return fetch_url(url, timeout=20)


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


TOPICS = ["robot", "ai", "mobility", "space", "bio", "medlife", "university", "biz"]
SOURCE_HINT = {name: (hf, hs) for name, _, hf, hs in DIRECT_FEEDS}
# 제목만으로 분야를 정하므로 전문지에서 자주 쓰는 낱말을 보탠다
TITLE_KW = {
    "robot": ["옵티머스", "보스턴다이내믹스", "보스턴 다이내믹스"],
    "ai": ["엔비디아", "챗봇", "코파일럿", "딥시크", "허깅페이스", "파운데이션 모델", "언어모델", "오픈 모델", "추론 모델", "AX"],
    "space": ["나로호", "스페이스X", "인공위성"],
    "medlife": ["디지털헬스", "의료기기", "바이오헬스"],
}
# 일상어와 겹치는 낱말은 이 표현이 제목에 있으면 분야로 보지 않는다
NOT_FIELD = {"space": ["항공권", "항공료", "저가항공", "항공사", "항공대", "대한항공", "아시아나", "제주항공", "티웨이", "진에어"], "medlife": ["병원비", "동물병원", "병원장 취임"], "ai": ["AI 이슈트렌드"]}
UNIV_TITLE_KW = [w for w in UNIV_KW if w != "앵커"] + ["앵커사업", "ANCHOR", "대입", "전문대", "국교위", "국가교육위", "학령인구", "총장", "학사", "석사", "박사", "학술", "교양교육", "대졸", "유학생"]
UNIV_NAME = re.compile(r"(?<![가-힣])[가-힣]{1,8}대(?:학교)?(?=[\s,·‘'“\"\[(….:/]|$)")
NOT_UNIV = re.compile(r"(?:시|세|확|최|군|우|상|절|현|지|휴|초|침|무|기|반|증|연|토|거|일|부|고|막|극|중|방|등|청|쌍|\d)대$")
STARTUP_TITLE_KW = STARTUP_KW + ["스타트업", "벤처", "액셀러레이터"]
INDUSTRY_TITLE_KW = ["투자 유치", "투자유치", "수주", "양산", "매출", "상장", "공급 계약", "중소기업", "참여기업", "지원사업", "산업계", "합작"]
# 소식이 아닌 글(신년사·인사·기고·서평·사진)과 분야와 무관한 정치 기사는 싣지 않는다
SKIP_TAG = re.compile(r"[\[<【(][^\]>】)]*(신년사|인사|부고|부음|동정|포토|사설|기고|칼럼|시론|기자수첩|신간|서평|서가|책꽂이|메디톡|특징주|카드뉴스|운세|이슈트렌드|건강 ?365|종목|애프터마켓)[^\]>】)]*[\]>】)]")
SKIP_KW = ["신년사", "별세", "상한가", "특징주", "배당", "이혼", "수감", "모델로 발탁", "새 모델로"]
POLITICS_KW = ["검찰", "탄핵", "특검", "필리버스터", "민주당", "국민의힘", "총선", "대선", "지방선거", "선거 후보", "공소청", "규탄"]
COUNCIL = re.compile(r"(?:시|도|구|군)의원|(?:시|도|구|군)의회|의원 대표발의|5분 발언")


def skip_story(title):
    """싣지 않을 기사인지 제목으로 판단한다."""
    return bool(SKIP_TAG.search(title) or COUNCIL.search(title)) or has_kw(title, SKIP_KW) or has_kw(title, POLITICS_KW)


def is_university(title):
    title = title.replace("검찰총장", "")
    return has_kw(title, UNIV_TITLE_KW) or any(not NOT_UNIV.search(re.sub("학교$", "", m)) for m in UNIV_NAME.findall(title))


def classify(title, summary, hint_f, hint_sec, source_name):
    """주제(rows)와 유형(k, jb)을 정한다. 주제는 제목에 드러난 것만 인정한다.

    전문지·검색어가 준 분야(hint)는 요약에라도 그 분야 낱말이 있을 때만 쓴다.
    rows 가 비면 허브의 어느 주제에도 맞지 않는 기사이므로 싣지 않는다.
    """
    fields = []
    for fk, kws in FIELD_KW.items():
        words = [w for w in kws if w != "진단"] + TITLE_KW.get(fk, [])  # "경영진단"처럼 뜻이 넓은 낱말은 뺀다
        if has_kw(title, NOT_FIELD.get(fk, [])):
            continue
        if has_kw(title, words) or (fk in hint_f and has_kw(summary or "", words)):
            fields.append(fk)

    secs = ["university"] if is_university(title) else []
    if has_kw(title, BOOT_KW):
        secs.append("bootcamp")
    closed = has_kw(title, ADMISSION_KW) or has_kw(title, DONE_KW)
    is_notice = source_name in ("기업마당", "K-Startup") or (bool(NOTICE_RE.search(title)) and not closed)
    is_job = is_notice and has_kw(title, JOB_KW)  # "채용률 하락" 같은 동향 기사는 뉴스다
    if is_job:
        secs.append("jobs")

    rows = list(fields)
    if "university" in secs:
        rows.append("university")
    if has_kw(title, STARTUP_TITLE_KW) or (has_kw(title, INDUSTRY_TITLE_KW) and (fields or is_notice)):
        rows.append("biz")
    return fields, secs, rows, "notice" if is_notice else "news", 1 if is_job else 0


SENTENCE_END = re.compile(r"(?<=[다요음됨함임])[.](?=[\s”’\"'가-힣\[(A-Z0-9]|$)[”’\"']?")


def tidy_summary(s):
    """요약을 문장이 끝나는 곳에서 맺는다. 첫 문장도 다 들어오지 않으면 낱말 단위로 자르고 …를 붙인다."""
    s = clean_text(s)
    s = re.sub(r"^\s*[\[(【][^\])】]{0,40}[\])】]\s*", "", s)  # "[○○신문 아무개 기자]" 머리말
    s = re.sub(r"^[가-힣]{2,4} 기자\s*[=·]?\s*", "", s)
    s = re.sub(r"(?<=[다요][.])(?=[가-힣A-Z0-9\[(])", " ", s)  # "했다.이번" → "했다. 이번"
    if len(s) < 16:
        return None
    ends = [m.end() for m in SENTENCE_END.finditer(s[:200])]
    if ends and ends[-1] >= 30:
        return s[:ends[-1]].strip()
    if s.endswith("…"):
        return s
    return s[:180].rsplit(" ", 1)[0].rstrip(" ,.·") + "…"


TITLE_DEADLINE = re.compile(r"(?:(\d{4})년 ?)?(\d{1,2})월 ?(\d{1,2})일 ?(?:까지|마감)")


def title_deadline(title, d0):
    """제목에 적힌 마감일("1월 18일까지 신청"). 없으면 빈 문자열."""
    m = TITLE_DEADLINE.search(title)
    if not m:
        return ""
    try:
        seen = datetime.date.fromisoformat(d0)
        end = datetime.date(int(m.group(1) or seen.year), int(m.group(2)), int(m.group(3)))
        if not m.group(1) and (seen - end).days > 180:  # 12월 기사의 "1월"은 이듬해다
            end = end.replace(year=end.year + 1)
        return end.isoformat()
    except ValueError:
        return ""


def relabel(c):
    """이미 실린 기사에도 지금 분류 기준을 적용한다. 계속 실을 기사인지 돌려준다.

    뉴스레터에서 옮긴 항목(lt)은 사람이 고른 것이라 빼지 않는다.
    """
    title = c.get("t", "")
    src = (c.get("src") or [{}])[0].get("n", "")
    hint_f, hint_sec = SOURCE_HINT.get(src, ([], []))
    fields, secs, rows, k, jb = classify(title, c.get("s"), hint_f, hint_sec, src)
    c["s"] = tidy_summary(c.get("s"))
    if c.get("lt"):
        c["f"] = fields or c.get("f") or []
        c["r"] = rows or [x for x in c.get("r") or [] if x in TOPICS] or c["f"] or ["university"]
        return True
    c.update(f=fields, sec=secs, r=rows, k=k, jb=jb)
    c.pop("dl", None)
    if k == "notice":
        if has_kw(title, SERVICE_KW + ADMIN_KW + STAFF_KW):  # 병원·행정 직원 모집
            return False
        dl = title_deadline(title, str(c.get("d0") or ""))
        if dl:
            c["dl"] = dl
            if dl < TODAY:
                return False
    return bool(rows) and not skip_story(title)


def grams(title):
    t = norm_title(re.sub(r"^\s*(\[[^\]]*\]\s*)+", "", title or ""))
    return {t[i:i + 2] for i in range(len(t) - 1)}


def who(title):
    """제목의 대학 이름과 앞머리 지역. 서로 다르면 비슷한 제목이라도 다른 소식이다."""
    univ = {x.replace("국립", "") for x in re.findall(r"([가-힣A-Z]{2,}대)(?:학교)?(?![가-힣])", title or "")}
    head = re.match(r"\s*\[([^\]]+)\]", title or "")
    return univ, head.group(1) if head else ""


def different(a, b):
    (ua, ha), (ub, hb) = who(a.get("t")), who(b.get("t"))
    return a.get("k") != b.get("k") or bool(ua and ub and not ua & ub) or bool(a.get("k") == "notice" and ha != hb and ha and hb)


def merge_same_story(items):
    """사흘 안에 나온 비슷한 제목을 한 기사로 묶고, 나머지 매체는 출처 목록에 더한다. 묶은 건수를 돌려준다."""
    index, kept, merged = {}, [], 0
    for c in sorted(items, key=lambda x: (not x.get("lt"), str(x.get("d", "")))):
        g, hits = grams(c.get("t")), {}
        serial = re.match(r"\s*\[(인사|부고|신년사|포토|동정)", c.get("t") or "") or len(g) < 10
        if not serial:
            for x in g:
                for n in index.get(x, ()):
                    hits[n] = hits.get(n, 0) + 1
        best = None
        for n, same in hits.items():
            o, og = kept[n]
            if same * 2 / (len(g) + len(og)) >= SAME_STORY and abs(day_no(o) - day_no(c)) <= 3 and not different(o, c):
                best = o
                break
        if best is not None:
            have = {s.get("u") for s in best["src"]} | {s.get("n") for s in best["src"]}
            best["src"] += [s for s in c.get("src", []) if s.get("u") not in have and s.get("n") not in have]
            if not best.get("s") and c.get("s"):
                best["s"] = c["s"]
            merged += 1
            continue
        kept.append((c, g))
        if not serial:
            for x in g:
                index.setdefault(x, []).append(len(kept) - 1)
    return [c for c, _ in kept], merged


def day_no(c):
    try:
        return datetime.date.fromisoformat(str(c.get("d0") or "")[:10]).toordinal()
    except ValueError:
        return 0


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

        summary = tidy_summary(desc)
        fields, secs, rows, k, jb = classify(title, summary, hint_f, hint_sec, src_name)

        # 어느 주제에도 맞지 않거나 소식이 아닌 글은 싣지 않는다
        if not rows or skip_story(title):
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


def prune_expired(items):
    """마감일이 지난 항목을 뺀다. 마감일을 읽을 수 없는 항목은 그대로 둔다."""
    def open_(it):
        m = re.search(r"\d{4}-\d{2}-\d{2}", str(it.get("deadline") or ""))
        return not m or m.group(0) >= EXPIRE_CUTOFF
    return [it for it in items if open_(it)]


# ── 공공기관 채용공고 (잡알리오) 자동 추가 ─────────────────────────────
# 출처: 공공데이터포털 "재정경제부_공공기관 채용정보 조회서비스" (data.go.kr/data/15125273)
# job.alio.go.kr 은 해외 서버 접속이 막히는 경우가 많아 공식 오픈API를 쓴다.
# 인증키는 저장소 Secret DATA_GO_KR_KEY 로만 전달한다. 키가 없거나 조회에 실패하면 기존 목록을 그대로 둔다.
ALIO_API = "https://apis.data.go.kr/1051000/recruitment/list"
ALIO_DETAIL_API = "https://apis.data.go.kr/1051000/recruitment/detail"
ALIO_VIEW = "https://job.alio.go.kr/recruitview.do?idx="
ALIO_DETAIL_MAX = 120      # 하루 호출 한도(개발계정 1,000회) 안에서 쓴다
ALIO_DETAIL_SECONDS = 240  # 상세 조회가 길어져도 전체 갱신을 막지 않게 한다
ALIO_DETAIL_KEYS = ("qual", "pref", "notice_file", "detail_at")
ALIO_PAGE = 100
ALIO_MAX_PAGES = 20
ALIO_BUCKETS = ("staff_dg", "staff_nat", "stu_adv_dg", "stu_adv_nat", "stu_gen_dg", "stu_gen_nat")
ALIO_CAPS = {"staff_nat": 30, "stu_adv_nat": 30, "stu_gen_nat": 20}  # 대구·경북은 건수 제한 없음
ALIO_KEEP = 2  # 이미 실린 공고는 마감까지 남기되, 상한의 두 배를 넘지 않게 한다
DG_REGIONS = ("대구", "경북", "경상북도")
RESEARCH_KW = ["연구원", "연구직", "연구위원", "교수", "박사후", "석사후", "포닥", "Post-Doc", "박사급"]
ENTRY_KW = ["인턴", "신입", "체험형", "채용형"]
TECH_NCS = {"정보통신", "전기.전자", "기계"}
# "병원", "진단", "임상"처럼 의료 공고 대부분에 걸리는 낱말은 첨단 분야 판단에서 뺀다
TECH_KW = [w for kws in FIELD_KW.values() for w in kws if w not in ("병원", "진단", "임상", "항공", "우주", "방산")]
# 진료·간호·현장 노무직은 지역과 관계없이 싣지 않는다 (2026-12-26 결정)
SERVICE_KW = ["의사", "의료진", "전문의", "전공의", "레지던트", "수련생", "진료교수", "진료전담", "(진료)교수", "임상교수", "교수요원", "간호", "요양보호사",
              "치료사", "병리사", "심리사", "심리전문가", "방사선사", "위생사", "응급구조사", "영양사", "약사", "약무", "조리",
              "미화", "청소", "경비", "운전직", "운전원", "운전기사", "노무원", "일용", "보안직", "보안요원", "보안, 청소", "조경"]


def fetch_retry(url, tries=5, timeout=20):
    """공공데이터포털은 접속이 가끔 끊기므로 연결 오류일 때만 간격을 늘려 다시 시도한다."""
    for n in range(1, tries + 1):
        try:
            return fetch_url(url, timeout=timeout)
        except urllib.error.HTTPError:
            raise  # 키 오류 등 서버가 답한 경우는 다시 시도해도 같다
        except OSError as e:
            print(f"  [WARN] data.go.kr try {n}/{tries}: {e}")
            if n == tries:
                raise
            time.sleep(5 * n)


def fetch_alio_rows(key):
    """접수 중인 공고 전체를 돌려준다. 중간에 하나라도 실패하면 예외를 던진다."""
    key = urllib.parse.unquote(key.strip())  # 인코딩 키, 디코딩 키 모두 허용
    rows = []
    for page in range(1, ALIO_MAX_PAGES + 1):
        qs = urllib.parse.urlencode({
            "serviceKey": key, "resultType": "json", "ongoingYn": "Y",
            "numOfRows": ALIO_PAGE, "pageNo": page,
        })
        res = json.loads(fetch_retry(f"{ALIO_API}?{qs}").decode("utf-8"))
        if str(res.get("resultCode")) != "200":
            raise RuntimeError(f"ALIO API resultCode={res.get('resultCode')} {res.get('resultMsg', '')}")
        got = res.get("result") or []
        rows.extend(got)
        if not got or page * ALIO_PAGE >= int(res.get("totalCount") or 0):
            return rows
    print(f"  [WARN] ALIO: only the first {ALIO_MAX_PAGES} pages were read")
    return rows


def split_list(v):
    return [x.strip() for x in str(v or "").split(",") if x.strip()]


def with_rest(names):
    return "" if not names else names[0] if len(names) == 1 else f"{names[0]} 외 {len(names) - 1}"


def ymd(v):
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})", str(v or "").strip())
    return "-".join(m.groups()) if m else ""


# 언론 검색에 걸린 병원·행정 직원 모집 글을 거르는 낱말. 공공기관 공고는 잡알리오에서 따로 받는다
ADMIN_KW = ["총무", "인사팀", "일반행정", "행정직", "행정원", "행정인턴", "행정보조", "사무원", "사무직", "사무보조", "사무운영", "업무지원", "경영지원", "회계", "비서", "상담", "변호사", "기록물", "사회복지",
            "냉난방원", "제설", "정비원", "순찰원", "생산보조", "보조원", "모니터링단", "보상일반", "보상전문", "시설운영직"]
STAFF_KW = ["임기제공무원", "대체근로자", "임시직원", "업무지원직", "청년인턴직", "의료인력", "의료요원", "대체인력", "보건직", "병원] 전문계약직"]
# 공사·공공기관 공고는 행정직도 싣고, 아래 기관과 부서만 뺀다 (2027-01-03)
SKIP_ORG = ["전쟁기념사업회"]
SKIP_JOB = ["총무인사팀"]


def job_fits(title, org):
    """허브에 실을 채용공고인지 본다. 이미 실린 공고에도 날마다 같은 기준을 적용한다."""
    body = title.replace(org, " ") if org else title
    return not (org in SKIP_ORG or has_kw(body, SERVICE_KW + SKIP_JOB))


EN_FIELD = {"robot": r"robot|autonomy|slam", "ai": r"\bai\b|\bml\b|llm|machine learning|deep learning|computer vision|\bnlp\b|\bnpu\b|data scien|반도체", "mobility": r"autonomous|self-driving|vehicle|automotive", "bio": r"biolog|pharma|drug", "medlife": r"medical|clinical|health"}


def posting_topics(j, bucket):
    """공고·채용 한 건의 주제. 제목과 기관 이름으로 정하고, 뉴스레터에서 옮긴 것은 적힌 분야를 함께 본다."""
    text = f"{j.get('title', '')} {j.get('org', '')}"
    out = []
    for fk, kws in FIELD_KW.items():
        kws = [w for w in kws if w not in ("병원", "진단")]
        if has_kw(text, kws) or re.search(EN_FIELD.get(fk, r"$^"), j.get("title", ""), re.I):
            out.append(fk)
    if bucket == CO_BUCKET and "seoulrobotics" == j.get("co") or j.get("co") == "bear-robotics":
        out.append("robot")
    if re.search(r"대학|앵커|KAIST|GIST|POSTECH", text):
        out.append("university")
    if bucket.startswith("su_") or j.get("startup") or bucket == CO_BUCKET or j.get("gk") == "funding":
        out.append("biz")
    return [t for t in TOPICS if t in out]


def mark_topics(data):
    for b, items in (data.get("jobs") or {}).items():
        for j in items or []:
            j["r"] = posting_topics(j, b)
            if b == CO_BUCKET:
                j["foreign"] = j.get("co") not in CO_DOMESTIC
    for j in data.get("lnotices") or []:
        j["r"] = posting_topics(j, "")


def drop_unfit_jobs(jobs):
    """잡알리오 목록에서 분야와 무관한 공고를 뺀다. 뺀 건수를 돌려준다."""
    n = 0
    for b in ALIO_BUCKETS:
        kept = [j for j in jobs.get(b) or [] if j.get("src") != "alio" or job_fits(j.get("title", ""), j.get("org", ""))]
        n += len(jobs.get(b) or []) - len(kept)
        jobs[b] = kept
    return n


def alio_item(row, listed=None):
    """API 한 건을 허브의 채용 항목으로 바꾼다. 싣지 않을 공고는 None.

    listed: 이미 실려 있는 공고의 분류. 마감 전이면 그 자리에 그대로 둔다.
    """
    sn = str(row.get("recrutPblntSn") or "").strip()
    title = clean_text(row.get("recrutPbancTtl"))
    org = clean_text(row.get("instNm"))
    deadline = ymd(row.get("pbancEndYmd"))
    if not sn.isdigit() or not title or not org or not deadline or deadline < TODAY:
        return None
    regions = split_list(row.get("workRgnNmLst"))
    emps = split_list(row.get("hireTypeNmLst"))
    ncs = split_list(row.get("ncsCdNmLst"))
    dg = [x for x in regions if x.startswith(DG_REGIONS)]
    if dg:  # 대구·경북을 앞에 표시
        regions = dg + [x for x in regions if x not in dg]
    area = "dg" if dg else "nat"
    body = title.replace(org, " ")  # 기관명의 "연구원"이 직무로 잡히지 않게 한다
    # 여러 직무를 묶어 뽑는 공고는 기술직이 일부 섞여 있어도 첨단 분야로 보지 않는다
    tech = has_kw(body, TECH_KW) or (len(ncs) <= 2 and bool(TECH_NCS & set(ncs)))
    if not job_fits(title, org):
        return None
    if listed in ALIO_BUCKETS:
        section = listed
    elif has_kw(body, RESEARCH_KW):
        section = f"staff_{area}"
    elif tech:
        section = f"stu_adv_{area}"
    elif dg or has_kw(f"{body} {' '.join(emps)}", ENTRY_KW):
        section = f"stu_gen_{area}"
    else:
        return None  # 전국 일반직은 신입·인턴만 싣는다
    region, emp = with_rest(regions), with_rest(emps)
    begin = ymd(row.get("pbancBgngYmd"))
    site = str(row.get("srcUrl") or "").strip()
    return {
        "src": "alio", "id": sn, "title": title, "url": ALIO_VIEW + sn, "org": org,
        "region": region, "emp": emp, "deadline": deadline,
        "edu": with_rest(split_list(row.get("acbgCondNmLst"))),
        "recruit_type": clean_text(row.get("recrutSeNm")),
        "headcount": clean_text(str(row.get("recrutNope") or "")),
        "org_url": site if site.lower().startswith(("http://", "https://")) else "",
        "period": f"{begin} ~ {deadline}" if begin else "",
        "summary": " · ".join(x for x in (org, region and f"근무지 {region}", emp) if x),
        "section": section,
    }


def merge_alio(jobs, rows):
    """잡알리오 항목만 최신 목록으로 바꾼다. 다른 출처의 항목은 건드리지 않는다. 새로 추가한 건수를 돌려준다."""
    before = {str(j.get("id")): (j, j.get("section") or b)
              for b, items in jobs.items() if isinstance(items, list)
              for j in items if j.get("src") == "alio"}
    old = {sn: section for sn, (_, section) in before.items()}
    fresh = {}
    for row in rows:
        it = alio_item(row, old.get(str(row.get("recrutPblntSn"))))
        if it:
            prev = before.get(it["id"], ({}, ""))[0]
            if (prev.get("title"), prev.get("deadline")) == (it["title"], it["deadline"]):  # 공고가 바뀌면 상세를 다시 받는다
                it.update({k: prev[k] for k in ALIO_DETAIL_KEYS if k in prev})
            fresh[it["id"]] = it
    if not fresh:
        raise RuntimeError("ALIO API returned no usable postings")
    shown = set()
    print("  ALIO usable:", {b: sum(x["section"] == b for x in fresh.values()) for b in ALIO_BUCKETS})
    for b in ALIO_BUCKETS:
        mine = sorted((x for x in fresh.values() if x["section"] == b), key=lambda x: int(x["id"]), reverse=True)
        cap = ALIO_CAPS.get(b)
        if cap:  # 새로 올라온 공고 우선. 이미 실린 공고는 상한에 밀려 마감 전에 사라지지 않게 한다
            mine = (mine[:cap] + [x for x in mine[cap:] if x["id"] in old])[:cap * ALIO_KEEP]
        shown.update(x["id"] for x in mine)
        others = [j for j in jobs.get(b) or [] if j.get("src") != "alio"]
        jobs[b] = sorted(others + mine, key=lambda x: str(x.get("deadline") or "9999"))
    return len(shown - set(old))


def alio_detail(key, sn):
    """공고 한 건의 지원 자격, 우대 사항, 공고문 첨부 주소를 돌려준다. 빈 항목은 넣지 않는다."""
    qs = urllib.parse.urlencode({"serviceKey": urllib.parse.unquote(key.strip()), "resultType": "json", "sn": sn})
    res = json.loads(fetch_retry(f"{ALIO_DETAIL_API}?{qs}", tries=2, timeout=12).decode("utf-8"))
    row = res.get("result")
    if str(res.get("resultCode")) != "200" or not isinstance(row, dict):
        raise RuntimeError(f"ALIO detail resultCode={res.get('resultCode')}")
    if str(row.get("recrutPblntSn")) != str(sn):
        raise RuntimeError("ALIO detail: 다른 공고가 옴")
    files = [f.get("file") if isinstance(f.get("file"), dict) else f for f in row.get("files") or [] if isinstance(f, dict)]
    notice = next((str(f.get("url") or "") for f in files if f.get("atchFileType") == "A"), "")
    out = {
        "qual": clean_text(row.get("aplyQlfcCn"))[:400],
        "pref": clean_text(row.get("prefCn"))[:200],
        "notice_file": notice if notice.startswith("https://") else "",
    }
    return {k: v for k, v in out.items() if v} | {"detail_at": TODAY}


def add_alio_details(jobs, key):
    """상세를 아직 받지 않은 잡알리오 공고만 조회한다. 실패해도 목록은 그대로 둔다. 받은 건수를 돌려준다."""
    todo = [j for b in ALIO_BUCKETS for j in jobs.get(b) or [] if j.get("src") == "alio" and not j.get("detail_at")]
    got, failed, start = 0, 0, time.monotonic()
    for j in todo[:ALIO_DETAIL_MAX]:
        if failed >= 3 or time.monotonic() - start > ALIO_DETAIL_SECONDS:
            break
        try:
            j.update(alio_detail(key, j["id"]))
            got, failed = got + 1, 0
        except Exception as e:
            failed += 1
            print(f"  [WARN] ALIO detail {j.get('id')}: {type(e).__name__}")  # 주소에 키가 있어 내용은 찍지 않는다
    print(f"  ALIO details: {got}/{len(todo)}")
    return got


def update_jobs(data):
    """채용공고를 갱신하고 성공 여부를 돌려준다."""
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if not key:
        print("::warning::DATA_GO_KR_KEY 가 없어 새 채용공고를 추가하지 못했습니다.")
        return False
    try:
        rows = fetch_alio_rows(key)
        added = merge_alio(data.setdefault("jobs", {}), rows)
    except Exception as e:
        print(f"::warning::채용공고 갱신 실패, 기존 목록 유지: {type(e).__name__}: {str(e).replace(key, '***')}")
        return False
    print(f"  [OK] ALIO jobs: fetched={len(rows)}, added={added}")
    add_alio_details(data["jobs"], key)
    return True


# ── 창업지원 공고 (K-Startup) 자동 추가 ─────────────────────────────
# 출처: 공공데이터포털 "창업진흥원_K-Startup 조회서비스" (data.go.kr/data/15125364)
# 잡알리오와 같은 인증키(DATA_GO_KR_KEY)를 쓴다. 조회에 실패하면 기존 목록을 그대로 둔다.
KSTARTUP_API = "https://apis.data.go.kr/B552735/kisedKstartupService02/getAnnouncementInformation02"
KSTARTUP_VIEW = "https://www.k-startup.go.kr/web/contents/bizpbanc-ongoing.do?schM=view&pbancSn="
KSTARTUP_PAGE = 100
KSTARTUP_MAX_PAGES = 5
KSTARTUP_BUCKETS = ("su_dg", "su_nat", "su_jobs")
KSTARTUP_CAPS = {"su_nat": 80, "su_jobs": 20}  # 대구·경북은 건수 제한 없음


def fetch_kstartup_rows(key):
    """모집 중인 공고 전체를 돌려준다. 중간에 하나라도 실패하면 예외를 던진다."""
    key = urllib.parse.unquote(key.strip())
    rows = []
    for page in range(1, KSTARTUP_MAX_PAGES + 1):
        qs = urllib.parse.urlencode({
            "serviceKey": key, "returnType": "json", "page": page, "perPage": KSTARTUP_PAGE,
            "cond[rcrt_prgs_yn::EQ]": "Y",
        })
        res = json.loads(fetch_retry(f"{KSTARTUP_API}?{qs}").decode("utf-8"))
        got = res.get("data")
        if not isinstance(got, list):
            raise RuntimeError("K-Startup API: data 배열이 없음")
        # 응답 모양이 {"item": {...}} 로 감싸진 경우도 허용
        rows.extend(x["item"] if isinstance(x, dict) and isinstance(x.get("item"), dict) else x for x in got)
        total = int(res.get("matchCount") or res.get("totalCount") or 0)
        if not got or page * KSTARTUP_PAGE >= total:
            return rows
    print(f"  [WARN] K-Startup: only the first {KSTARTUP_MAX_PAGES} pages were read")
    return rows


def kstartup_item(row, listed=None):
    """API 한 건을 허브의 창업지원 항목으로 바꾼다. 싣지 않을 공고는 None."""
    if str(row.get("rcrt_prgs_yn") or "Y").strip().upper() != "Y":
        return None
    sn = str(row.get("pbanc_sn") or "").strip()
    title = clean_text(row.get("biz_pbanc_nm") or row.get("intg_pbanc_biz_nm"))
    deadline = ymd(row.get("pbanc_rcpt_end_dt"))
    # 마감일이 없거나 오늘 이전이면 싣지 않는다 (추측해서 채우지 않음)
    if not sn.isdigit() or not title or not deadline or deadline < TODAY:
        return None
    org = clean_text(row.get("pbanc_ntrp_nm"))
    region = clean_text(row.get("supt_regin"))
    field = clean_text(row.get("supt_biz_clsfc"))
    target = clean_text(row.get("aply_trgt"))
    career = clean_text(row.get("biz_enyy"))
    begin = ymd(row.get("pbanc_rcpt_bgng_dt"))
    if listed in KSTARTUP_BUCKETS:
        section = listed
    elif region.startswith(DG_REGIONS):
        section = "su_dg"
    else:
        section = "su_nat"
    return {
        "src": "kstartup", "id": sn, "title": title, "url": KSTARTUP_VIEW + sn, "org": org,
        "region": region, "field": field, "target": target,
        "age": clean_text(row.get("biz_trgt_age")), "career": career,
        "inst_type": clean_text(row.get("sprv_inst")),
        "period": f"{begin} ~ {deadline}" if begin else "", "deadline": deadline,
        "summary": " · ".join(x for x in (org, field, target and f"대상 {target}", region and f"지역 {region}") if x),
        "section": section,
    }


def merge_kstartup(jobs, rows):
    """창업지원 칸의 K-Startup 항목만 최신 목록으로 바꾼다. 새로 추가한 건수를 돌려준다."""
    old = {str(j.get("id")): b for b in KSTARTUP_BUCKETS for j in jobs.get(b) or [] if j.get("src") == "kstartup"}
    fresh = {}
    for row in rows:
        it = kstartup_item(row, old.get(str(row.get("pbanc_sn"))))
        if it:
            fresh[it["id"]] = it
    if not fresh:
        raise RuntimeError("K-Startup API returned no usable postings")
    shown = set()
    for b in KSTARTUP_BUCKETS:
        mine = sorted((x for x in fresh.values() if x["section"] == b), key=lambda x: int(x["id"]), reverse=True)
        mine = mine[:KSTARTUP_CAPS.get(b, len(mine))]
        shown.update(x["id"] for x in mine)
        others = [j for j in jobs.get(b) or [] if j.get("src") != "kstartup"]
        jobs[b] = sorted(others + mine, key=lambda x: str(x.get("deadline") or "9999"))
    print("  K-Startup shown:", {b: len(jobs[b]) for b in KSTARTUP_BUCKETS})
    return len(shown - set(old))


def update_startup(data):
    """창업지원 공고를 갱신하고 성공 여부를 돌려준다."""
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    if not key:
        print("::warning::DATA_GO_KR_KEY 가 없어 새 창업공고를 추가하지 못했습니다.")
        return False
    try:
        rows = fetch_kstartup_rows(key)
        added = merge_kstartup(data.setdefault("jobs", {}), rows)
    except Exception as e:
        msg = str(e).replace(key, "***").replace(urllib.parse.quote(key, safe=""), "***")
        print(f"::warning::창업공고 갱신 실패, 기존 목록 유지: {type(e).__name__}: {msg}")
        return False
    print(f"  [OK] K-Startup: fetched={len(rows)}, added={added}")
    return True


# ── 기업 공식 채용 (외국계·기술기업) 자동 추가 ────────────────────────
# 기업이 채용 페이지용으로 공개한 주소(Greenhouse·Lever·Ashby·Breezy)를 읽는다. 인증키가 필요 없다.
# 제목·근무지·게시일과 원문 링크만 싣고 공고 본문은 저장하지 않는다. 대부분 마감일이 없어 게시일을 함께 보인다.
CO_BOARDS = [  # (방식, 기업 식별자, 표시 이름)
    ("gh", "seoulrobotics", "서울로보틱스"), ("bz", "bear-robotics", "베어로보틱스"), ("ab", "42dot", "42dot"),
    ("gh", "lgairesearch", "LG AI연구원"), ("gh", "furiosaai", "퓨리오사AI"), ("ab", "twelve-labs", "트웰브랩스"),
    ("ab", "friendliai", "프렌들리AI"), ("lv", "zoyi", "채널코퍼레이션"), ("gh", "daangn", "당근"),
    ("gh", "coupang", "쿠팡"), ("gh", "krafton", "크래프톤"), ("gh", "moloco", "몰로코"), ("gh", "sendbird", "센드버드"),
    ("ab", "openai", "OpenAI"), ("gh", "anthropic", "Anthropic"), ("ab", "cohere", "Cohere"), ("ab", "applied", "Applied Intuition"),
    ("lv", "palantir", "Palantir"), ("gh", "databricks", "Databricks"), ("ab", "snowflake", "Snowflake"),
    ("gh", "datadog", "Datadog"), ("gh", "mongodb", "MongoDB"), ("gh", "gitlab", "GitLab"), ("gh", "elastic", "Elastic"),
    ("gh", "dataiku", "Dataiku"), ("gh", "commvault", "Commvault"), ("gh", "purestorage", "Pure Storage"), ("gh", "celonis", "Celonis"),
    ("gh", "okta", "Okta"), ("gh", "zscaler", "Zscaler"), ("gh", "tenstorrent", "Tenstorrent"), ("gh", "verkada", "Verkada"),
    ("ab", "uipath", "UiPath"), ("ab", "sierra", "Sierra"), ("ab", "elevenlabs", "ElevenLabs"), ("ab", "notion", "Notion"),
    ("gh", "figma", "Figma"), ("gh", "riotgames", "Riot Games"), ("gh", "roblox", "Roblox"), ("lv", "xsolla", "Xsolla"),
    ("gh", "agoda", "Agoda"), ("gh", "airbnb", "Airbnb"), ("ab", "airwallex", "Airwallex"), ("gh", "payoneer", "Payoneer"),
    ("gh", "thetradedesk", "The Trade Desk"), ("gh", "braze", "Braze"), ("gh", "appsflyer", "AppsFlyer"), ("ab", "speak", "스픽"),
]
CO_URL = {
    "gh": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
    "lv": "https://api.lever.co/v0/postings/{}?mode=json",
    "ab": "https://api.ashbyhq.com/posting-api/job-board/{}",
    "bz": "https://{}.breezy.hr/json",
}
CO_BUCKET = "co_kr"
CO_ROW = {"id": "jobs_co", "label": "외국계·기술기업", "group": "취·창업", "jobs": [CO_BUCKET]}
CO_DAYS = KEEP_DAYS      # 게시한 지 오래된 공고는 이미 채용이 끝났을 수 있어 싣지 않는다
CO_PER_COMPANY = 12
CO_CAPS = {"coupang": 5}  # 공고가 수백 건인 기업이 목록을 덮지 않게 한다
CO_ROBOT = {"seoulrobotics", "bear-robotics"}
CO_DOMESTIC = CO_ROBOT | {"42dot", "lgairesearch", "furiosaai", "twelve-labs", "friendliai", "zoyi", "daangn", "coupang", "krafton", "moloco", "sendbird", "speak"}
CO_TECH = re.compile(r"engineer|developer|엔지니어|개발|설계|연구", re.I)
CO_FIRST = re.compile(r"(?<![a-z])(ai|ml|llm|nlp|npu|amr|slam)(?![a-z])|robot|autonom|self-driving|machine learning|deep learning|computer vision|research|scientist|perception|로봇|로보틱스|자율주행|인공지능|머신러닝|딥러닝|연구", re.I)
CO_KEEP_DAYS = 3   # 접속이 안 된 기업의 기존 공고를 남겨 두는 기간
CO_KR = re.compile(r"korea|seoul|pangyo|seongnam|busan|daegu|daejeon|incheon|suwon|changwon|hwaseong|gyeong|한국|서울|판교|부산|대구|대전|인천|경기|경북|경남", re.I)
CO_POOL = re.compile(r"talent (pool|community|network)|general application|expression of interest|인재풀|인재 풀|관심등록|Bangkok Based", re.I)


def iso_day(v):
    """ISO 문자열 또는 밀리초를 한국 날짜로 바꾼다. 읽지 못하면 빈 값."""
    try:
        if isinstance(v, (int, float)):
            return datetime.datetime.fromtimestamp(v / 1000, KST).strftime("%Y-%m-%d")
        dt = datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return (dt.astimezone(KST) if dt.tzinfo else dt).strftime("%Y-%m-%d")
    except (ValueError, OverflowError, OSError):
        return ""


def co_rows(kind, res):
    """네 방식의 응답을 (제목, 근무지 목록, 주소, 마감일, 게시일)로 맞춘다."""
    if kind == "gh":
        for j in res["jobs"]:
            yield j["title"], re.split(r"\s*;\s*", (j.get("location") or {}).get("name") or ""), j["absolute_url"], iso_day(j.get("application_deadline")), iso_day(j.get("first_published"))
    elif kind == "lv":
        for j in res:
            c = j.get("categories") or {}
            yield j["text"], c.get("allLocations") or [c.get("location") or ""], j["hostedUrl"], "", iso_day(j.get("createdAt"))
    elif kind == "ab":
        for j in res["jobs"]:
            if j.get("isListed", True):
                yield j["title"], [j.get("location") or ""] + [x.get("location") or "" for x in j.get("secondaryLocations") or []], j["jobUrl"], "", iso_day(j.get("publishedAt"))
    else:
        for j in res:
            yield j["name"], [x.get("name") or "" for x in j.get("locations") or [j.get("location") or {}]], j["url"], "", iso_day(j.get("published_date"))


def co_items(kind, token, org, res):
    """국내에서 일하는 최근 공고만 새 것부터 고른다."""
    oldest = (NOW - datetime.timedelta(days=CO_DAYS)).strftime("%Y-%m-%d")
    out = {}
    for title, locs, url, deadline, posted in co_rows(kind, res):
        title = clean_text(title)
        kr = [x for x in locs if CO_KR.search(x) or x.endswith(", KR")]
        if not title or not kr or len(locs) > 3 or CO_POOL.search(title) or not url.startswith("https://"):
            continue
        if not posted or posted < oldest or (deadline and deadline < TODAY):
            continue
        out.setdefault((title, kr[0]), {
            "src": "co", "id": f"{token}:{url.rstrip('/').rsplit('/', 1)[-1]}", "co": token, "title": title, "url": url, "org": org,
            "region": clean_text(kr[0]), "deadline": deadline, "posted": posted, "seen": TODAY,
            "f": [k for k, kws in FIELD_KW.items() if has_kw(title, kws)], "section": CO_BUCKET,
        })
    items = sorted(out.values(), key=lambda x: x["posted"], reverse=True)
    return sorted(items, key=co_tier)[:CO_CAPS.get(token, CO_PER_COMPANY)]


def co_tier(j):
    """0: 로봇·AI·연구 직무, 1: 외국계 기업의 다른 직무, 2: 국내 기업의 다른 직무"""
    if CO_TECH.search(j["title"]) and j["co"] in CO_ROBOT or CO_FIRST.search(j["title"]):
        return 0
    return 2 if j["co"] in CO_DOMESTIC else 1


def co_order(items):
    """로봇·AI·연구직, 외국계, 나머지 순서로 놓고 그 안에서는 기업마다 한 건씩 돌아가며 싣는다."""
    board = {token: n for n, (_, token, _) in enumerate(CO_BOARDS)}
    seen, keyed = {}, []
    for j in sorted(items, key=lambda x: x["posted"], reverse=True):
        k = (co_tier(j), j["co"])
        seen[k] = seen.get(k, 0) + 1
        keyed.append(((k[0], seen[k], board.get(j["co"], 999)), j))
    return [j for _, j in sorted(keyed, key=lambda x: x[0])]


def update_companies(data):
    """기업마다 따로 받는다. 접속이 안 된 기업은 기존 공고를 며칠만 남긴다."""
    jobs = data.setdefault("jobs", {})
    old, items, failed = jobs.get(CO_BUCKET) or [], [], []
    keep = (NOW - datetime.timedelta(days=CO_KEEP_DAYS)).strftime("%Y-%m-%d")
    for kind, token, org in CO_BOARDS:
        try:
            items += co_items(kind, token, org, json.loads(fetch_url(CO_URL[kind].format(token), timeout=25).decode("utf-8")))
        except Exception as e:
            failed.append(f"{token}({type(e).__name__})")
            items += [j for j in old if j.get("co") == token and str(j.get("seen")) >= keep]
    jobs[CO_BUCKET] = co_order(items)
    rows = data.setdefault("rows", [])
    if not any(r.get("id") == CO_ROW["id"] for r in rows):
        at = next((n + 1 for n, r in enumerate(rows) if r.get("id") == "jobs_gen"), len(rows))
        rows.insert(at, dict(CO_ROW))
    print(f"  Company boards: {len(items)} postings, {len({j['co'] for j in items})} companies, failed={failed}")
    return len(failed) < len(CO_BOARDS)


def drop_saramin(data):
    """사람인 공고는 게재 허락을 확인할 때까지 싣지 않는다 (2027-01-01 기준). 뺀 건수를 돌려준다."""
    def ok(j):
        return not (isinstance(j, dict) and (j.get("site") == "사람인" or "saramin.co.kr" in json.dumps(j).lower()))
    lists = [(data.get("jobs") or {}, k) for k in data.get("jobs") or {}] + [(data, "lnotices"), (data, "clusters")]
    dropped = 0
    for box, k in lists:
        if isinstance(box.get(k), list):
            kept = [j for j in box[k] if ok(j)]
            dropped += len(box[k]) - len(kept)
            box[k] = kept
    return dropped


def tidy_clusters(items):
    """분류를 다시 매기고, 무관한 글을 빼고, 같은 사건을 묶고, 30일 안의 것만 남긴다."""
    kept = [c for c in items if relabel(c)]
    out, merged = merge_same_story(kept)
    out.sort(key=lambda x: str(x.get("d", "")), reverse=True)
    return [c for c in out if str(c.get("d0", "")) >= CUTOFF_DATE][:MAX_ITEMS], merged, len(items) - len(kept)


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

    # 예비 실행: 오늘 자료와 채용공고가 이미 정상이면 아무것도 바꾸지 않는다
    done = data.get("meta", {})
    if os.environ.get("BACKUP_RUN") == "1" and str(done.get("built", ""))[:10] == TODAY and done.get("jobs_issue") == done.get("startup_issue") == TODAY:
        print("Already up to date today. Nothing to do.")
        return 0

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
            xml_bytes = fetch_feed(url)
            got = parse_rss_items(xml_bytes, name, hf, hs, is_gnews=False, limit=30)
            fetched.extend(got)
            ok_feeds += 1
            print(f"  [OK] {name}: {len(got)} items")
        except Exception as e:
            print(f"  [WARN] {name} failed: {e}")

    for q, hf, hs in GNEWS_QUERIES:
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=ko&gl=KR&ceid=KR:ko"
        try:
            xml_bytes = fetch_feed(url)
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

    recent, merged, dropped = tidy_clusters(existing)
    print(f"  [OK] same stories merged: {merged}, off-topic dropped: {dropped}")

    # Safety validation before mutating
    if len(recent) < 300:
        print(f"ERROR: cluster count unexpectedly low ({len(recent)}), aborting write", file=sys.stderr)
        return 1

    data["clusters"] = recent

    jobs_ok = update_jobs(data)
    startup_ok = update_startup(data)
    update_companies(data)
    print(f"  Saramin postings removed: {drop_saramin(data)}")

    jobs = data.get("jobs")
    if isinstance(jobs, dict):
        print(f"  Off-topic postings removed: {drop_unfit_jobs(jobs)}")
        for k, v in jobs.items():
            if isinstance(v, list):
                jobs[k] = prune_expired(v)
    if isinstance(data.get("lnotices"), list) and data["lnotices"]:
        # Deduplicate lnotices by title while pruning expired
        pruned_ln = prune_expired(data["lnotices"])
        seen_ln = set()
        dedup_ln = []
        for x in pruned_ln:
            kt = (x.get("title") or "").strip()
            if kt and kt not in seen_ln:
                seen_ln.add(kt)
                dedup_ln.append(x)
        data["lnotices"] = dedup_ln

    mark_topics(data)

    # Update meta
    meta = data.setdefault("meta", {})
    meta["built"] = NOW.strftime("%Y-%m-%dT%H:%M+09:00")
    if jobs_ok:  # 기준일은 채용공고를 실제로 확인한 날에만 바꾼다
        meta["jobs_issue"] = TODAY
    if startup_ok:
        meta["startup_issue"] = TODAY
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
