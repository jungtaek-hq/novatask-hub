// 채용·대학정책·대학경쟁력·창업 뉴스레터의 지난 호. 호마다 핵심만 담은 한 페이지로 싣고, 새 호는 맨 위에 더한다.
// 부트캠프 호는 data/bootcamp.js 에 있다. items 는 [제목, 설명, 마감일, 주소] 순서이고 마감일과 주소는 비워도 된다.
// 사람인 공고는 싣지 않는다.
window.__LETTERS__ = [
  {
    letter: "jobs", date: "2026-12-31",
    title: "국방기술진흥연구소 채용형 인턴 27명, 한국사학진흥재단 23명 모집",
    lead: "새해 연휴와 1월 초에 접수를 마치는 연구직, 인턴, 공공기관 공고를 정리했습니다.",
    sections: [
      { name: "인턴", items: [
        ["GC녹십자, 2027년 상반기 채용전제형 인턴·1분기 경력", "인턴은 7개 직무, 약 4개월. 의약품 영업은 전국, 생산기획은 충북 청주, 나머지는 경기 용인 본사", "2027-01-03", "https://recruit.gccorp.com/kor/recruit/list"],
        ["국가수리과학연구소, 청년인턴·박사후연구원 9명", "인턴은 만 34세 이하. 암호, 인공지능, 수학문화 분야 · 대전", "2027-01-05", "https://job.alio.go.kr/recruitview.do?idx=308118"],
        ["국방기술진흥연구소, 채용형 인턴 27명", "연구직·관리직, 4년제 졸업 이상 · 서울·대전·경남 · 오후 3시 마감", "2027-01-11", "https://job.alio.go.kr/recruitview.do?idx=308419"]
      ] },
      { name: "연구직과 공공기관", items: [
        ["IBS 원자제어 저차원 전자계 연구단, 박사후연구원 2명", "박사, 비정규직 · 경북", "2027-01-04", "https://job.alio.go.kr/recruitview.do?idx=308141"],
        ["한국해양수산개발원, 석사 연구직 2명", "정규직, 석사학위 취득 예정자 가능 · 부산", "2027-01-07", "https://job.alio.go.kr/recruitview.do?idx=308138"],
        ["한국사학진흥재단, 계약직·무기계약직 23명", "1월 4일 오전 9시 접수 시작, 학력 무관 · 대구 외 · 오후 2시 마감", "2027-01-11", "https://job.alio.go.kr/recruitview.do?idx=308413"],
        ["엔바이어스, 로봇 전장 설계·제어 연구원", "정규직, 경력 무관, 전기·전자·기계 전공 4년제 졸업 이상 · 서울 성동구", "2027-01-24", "https://freehire.me/jobs/2026-habangi-airobossaeobbu-yeonguweon-caeyong-robos-jeonjang-seolgye-jeeo-gaebal-ju-enbaieoseu-j5rjnr2m"]
      ] }
    ],
    note: ["마감 시각도 확인이 필요", "1월 11일에 마감하는 두 곳은 모두 오후에 접수를 닫습니다. 한국사학진흥재단은 오후 2시, 국방기술진흥연구소는 오후 3시입니다."],
    source: "잡알리오, freehire, GC녹십자 채용 홈페이지 (2026.12.30 확인)"
  },
  {
    letter: "jobs", date: "2026-12-29",
    title: "올해 마지막 이틀, 로봇 기업과 공공기관 인턴 접수 마감",
    lead: "휴머노이드 액추에이터 연구원과 KOTRA 청년인턴은 12월 30일, 화인로보틱스와 주택도시보증공사 인턴은 31일에 접수를 마쳤습니다.",
    sections: [
      { name: "로봇", items: [
        ["패러데이다이나믹스, 휴머노이드 로봇용 액추에이터 생산기술 연구원", "정규직, 경력·학력 무관 · 인천 송도", "2026-12-30", "https://freehire.me/jobs/hyumeonoideu-robosyong-aegcueiteo-saengsangisul-yeonguweon-ju-paereodeidainamigseu-zftdclu4"],
        ["화인로보틱스, 로봇 기술지원·개발 엔지니어", "정규직 신입·경력, 4년제 공학계열 졸업 · 경기 안양", "2026-12-31", "https://freehire.me/jobs/bumunbyeol-sinib-gyeongryeog-caeyong-ju-hwainrobotigseu-epq77mka"],
        ["트윔, AI 로봇비전 개발자", "경력 2년 이상 · 경기 화성", "2026-12-31", "https://freehire.me/jobs/ai-robosbijeon-gaebalja-caeyong-gyeongryeog-ju-teuwim-a7kagu64"]
      ] },
      { name: "청년인턴", items: [
        ["KOTRA, 2027년 1기 체험형 청년인턴", "고졸 이상, 만 34세 이하 · 대구·경북 포함 전국 14개 시도", "2026-12-30", "https://job.alio.go.kr/recruitview.do?idx=308092"],
        ["주택도시보증공사, 체험형 청년인턴 132명", "학력 무관 · 대구 포함 11개 시도", "2026-12-31", "https://job.alio.go.kr/recruitview.do?idx=308283"],
        ["LH, 체험형 청년인턴 780명", "학력 무관 · 대구·경북 포함 전국", "2027-01-06", "https://job.alio.go.kr/recruitview.do?idx=308272"],
        ["한국주택금융공사, 체험형 인턴 185명", "학력 무관 · 대구·경북 포함 전국", "2027-01-08", "https://job.alio.go.kr/recruitview.do?idx=308352"]
      ] },
      { name: "공공기관과 연구직", items: [
        ["IBS 고심도 파동 이미징 연구단, 연구직·박사후연구원 15명", "박사, 비정규직 · 대구", "2027-01-04", "https://job.alio.go.kr/recruitview.do?idx=307864"],
        ["한국남동발전, 신입사원 109명", "정규직, 일반전형 토익 700점 이상 · 인천 외", "2027-01-06", "https://job.alio.go.kr/recruitview.do?idx=308291"],
        ["한국원자력통제기술원, 연구직 4명", "정규직 신입, 2027년 2월 학위취득 예정자 가능 · 대전", "2027-01-06", "https://job.alio.go.kr/recruitview.do?idx=308316"]
      ] }
    ],
    note: ["청년인턴 나이 기준일은 기관마다 다름", "주택도시보증공사와 한국주택금융공사는 접수 마감일, LH는 공고일(12월 23일)을 기준으로 만 34세 이하인지 봅니다."],
    source: "잡알리오, freehire (2026.12.28 확인)"
  },
  {
    letter: "jobs", date: "2026-12-24",
    title: "연말 마감 로봇·AI 기업과 국책연구소 채용",
    lead: "12월 말부터 1월 초 사이에 접수를 마치는 신산업 기업, 국책연구소, 대학 공고를 정리했습니다.",
    sections: [
      { name: "로봇과 AI", items: [
        ["로봇앤드디자인, 하반기 부문별 정규직", "웨이퍼 이송로봇 제어·기구 개발", "2026-12-26", "https://freehire.me/jobs/26nyeon-habangi-gag-bumun-jeonggyujig-caeyong-ju-robosaendeudijain-d7cxm3xn"],
        ["한국피아이엠, 휴머노이드 로봇 개발자 2명", "정규직, 로봇 구동·제어 연구개발", "2026-12-27", "https://freehire.me/jobs/hangugpiaiem-ju-hyumeonoideu-robos-gaebalja-jeonggyujig-caeyong-hangugpiaiem-ju-rszqo5jo"]
      ] },
      { name: "대학과 연구기관", items: [
        ["국립한밭대학교, 앵커사업단 비전임 산학협력중점교수", "산학협력 기획과 기업연계 실무 경력자", "2026-12-28", "https://www.hibrain.net/recruitment/recruits/3610266"],
        ["한국원자력연구원, 2027년 상반기 석사후·박사후연수생", "대구·경북", "2026-12-29", "https://www.hibrain.net/recruitment/recruits/3610158"],
        ["국립대구과학관, 2027년 제1차 직원", "무기계약직 외", "2026-12-29", "https://job.alio.go.kr/recruitview.do?idx=308058"],
        ["기초과학연구원(IBS), 선임연구원·박사후연구원", "", "2027-01-04", "https://www.hibrain.net/recruitment/recruits/3609362"],
        ["한국뇌연구원, 뇌신경과학연구부 연수연구원", "", "2027-01-05", "https://www.hibrain.net/recruitment/recruits/3609040"]
      ] }
    ],
    source: "잡알리오, 하이브레인넷, freehire (2026.12.24 기준)"
  },
  {
    letter: "policy", date: "2026-12-30",
    title: "국교위 10년 계획 시안, 대학 지원을 일반재정 중심으로",
    lead: "국가교육위원회가 12월 28일 「중장기 국가교육발전계획(2028~2037) 시안」을 공개했습니다. 용도를 미리 정한 사업비를 줄이고, 대학이 발전계획에 따라 쓰는 일반재정을 늘리는 방향입니다. 최종안은 2027년 3월 말에 확정됩니다.",
    figures: [["3월 말", "국가교육발전계획 확정"], ["2.84%", "2027학년도 등록금 인상 한도"], ["8,192억 원", "2027년 일반대 대학혁신지원사업, 올해와 같음"]],
    sections: [
      { name: "이 호의 핵심", items: [
        ["기본요건을 갖춘 대학에 일반재정을 포괄 지원", "대학기관평가인증 등이 요건입니다. 다만 시안에는 구체적인 예산이 없어, 실제로 늘어나는지는 최종안과 2028년 예산안에서 확인해야 합니다.", "", "https://www.kyosu.net/news/articleView.html?idxno=214229"],
        ["대학 입학연령 인구, 2028년 약 47만 명에서 2038년 약 27만 명으로", "시안은 권역별 수요를 반영한 구조개혁 계획을 세우도록 했습니다. 한계대학 퇴출 기준과 지역별 정원 조정 규모는 담지 않았습니다.", "", "https://news.unn.net/news/articleView.html?idxno=603358"],
        ["2027학년도 등록금 인상 한도 2.84%, 3년 연속 하락", "최근 3년 평균 소비자물가 상승률 2.37%에 1.2배를 적용한 값입니다.", "", "https://www.kyosu.net/news/articleView.html?idxno=214168"]
      ] },
      { name: "1월 마감 대학 공고", items: [
        ["2027년 첨단산업 특성화대학 재정지원", "KIAT. 반도체·이차전지·바이오·로봇·항공방산 40개 사업단, 1,448억 원", "2027-01-08", "https://www.k-pass.kr/notice/ancList.do"],
        ["2027년 청년도약 인재양성 부트캠프", "KIAT. 10개 사업단, 연 14억 원씩 2년", "2027-01-08", "https://www.k-pass.kr/notice/ancList.do"],
        ["2027년 첨단산업 인재양성 부트캠프(문제해결형)", "KIAT. 100개 사업단, 연 9억 원", "2027-01-11", "https://www.k-pass.kr/notice/ancList.do"],
        ["지역앵커기업-지역대학 전략기술공동개발 품목 수요조사", "KIAT. 과제 공모가 아닌 수요조사", "2027-01-13", "https://www.k-pass.kr/notice/ancList.do"],
        ["2027년 대학생 첫 경력 프로젝트", "교육부·KIAT. 1월 18일 접수 시작, 대학생 6만 명 현장실습에 4,650억 원", "2027-01-22", "https://www.k-pass.kr/notice/ancList.do"]
      ] }
    ],
    source: "교수신문, 한국대학신문 (2026.12.28), 교육부 공고 (2026.12.24), KIAT 과제관리시스템 (2026.12.28 확인)"
  },
  {
    letter: "policy", date: "2026-12-23",
    title: "2027년 학술연구지원 1조 1,584억 원 확정, 거점국립대 기초연구소 2배로",
    lead: "교육부와 한국연구재단이 12월 22일 「2027년 학술연구지원사업 종합계획」을 발표했습니다. 대학 연구장비를 함께 쓰는 사업(SHARE)이 신설되고, 세부 공고는 2027년 1월부터 차례로 나옵니다.",
    figures: [["1조 1,584억 원", "전년 대비 8.1% 증가"], ["16,426개", "지원 과제, 신규 7,460개"], ["3→6개교", "거점국립대 인문사회 기초연구소"]],
    sections: [
      { name: "이 호의 핵심", items: [
        ["이공 분야 6,448억 원, 225억 원 증가", "「대학연구지원기반구축(SHARE)」이 신설되고, 지역대학 부설연구소 중심의 글로컬 R&D와 글로컬랩이 확대됩니다.", "", "https://www.nrf.re.kr"],
        ["인문사회 분야 5,136억 원, 14.4% 증가", "신진·중견 연구비가 오르고 「인문사회성장연구」와 「지역대학핵심학자」가 신설됩니다.", "", "https://www.nrf.re.kr"],
        ["교육분야 인공지능 윤리원칙 개정안 시안", "과제와 연구물에 AI를 쓴 사실과 범위를 밝히고, 평가할 때 사람이 다시 검토하도록 했습니다.", "", "https://www.moe.go.kr"]
      ] },
      { name: "함께 실은 공고", items: [
        ["경북테크노파크 입주기업 모집 통합공고", "대구·경북, 입주를 원하는 창업·기술기업", "2026-12-31", ""],
        ["2027년 스마트공장 구축지원사업", "중소벤처기업부. 1,021개사, 2,696억 원 · 오후 5시 마감", "2027-01-06", "https://www.smart-factory.kr/"],
        ["경북 지역특화형(방산·모빌리티) 스마트공장 보급확산(2차)", "경북테크노파크. 경북 방산·모빌리티 제조기업", "2027-01-31", ""]
      ] }
    ],
    source: "교육부·한국연구재단 종합계획 (2026.12.22), 교육부 보도자료 (2026.12.16, 12.21)"
  }
];
