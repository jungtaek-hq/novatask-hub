// 사람이 고르는 대문 내용. 자동 수집(data/hub_data.js)은 이 파일을 건드리지 않는다.
// lead 는 until 날짜까지만 보이고, 지나면 그날 가장 많이 보도된 기사가 자동으로 올라온다.
window.__FRONT__ = {
  lead: {
    until: "2027-01-06",
    topic: "university",
    title: "거점국립대 이공계 박사, 열에 여섯은 권역을 떠난다",
    text: "지역 거점국립대에서 직장을 병행하지 않고 공부한 이공계 신규 박사의 60.4%가 졸업 후 해당 권역을 떠난 것으로 나타났다. 장학금 지원이 늘었지만 지역 정착으로 이어지는 데는 한계가 뚜렷하다는 분석이다.",
    url: "https://www.kyosu.net/news/articleView.html?idxno=214271",
    source: "교수신문", date: "2026-12-30",
    figure: { value: "60.4%", label: "졸업 뒤 권역을 떠난 비율", ten: 6 }
  },
  // 구독 신청이 쌓이는 구글 신청서. letters 의 form 은 신청서 선택지와 글자까지 같아야 접수된다.
  // form 이 없는 뉴스레터는 고를 수 없게 보인다. 신청서 문구를 바꾸면 여기도 함께 바꾼다.
  form: { url: "https://docs.google.com/forms/d/e/1FAIpQLSeN2uApPxECMH4AzosyBpKb_sMGwSRSlUR6NuXzFb3Wr03itA/formResponse", email: "entry.384996911", name: "entry.398577649", letter: "entry.200315066", agree: "entry.594979912" },
  letters: [
    { id: "boot", form: "로봇.AI 부트캠프 (월요일)", name: "로봇·AI 부트캠프", when: "매주 월", text: "로봇 교육과 지역 로봇 사업 소식", issue: "05호 · 12월 28일", link: "bootcamp/index.html", action: "지난 호 보기" },
    { id: "jobs", form: "채용.취업 브리프 (매주 화.목요일)", name: "채용·취업 브리프", when: "매주 화·목", text: "마감이 가까운 연구·기술직 공고", issue: "최근 호 12월 31일" },
    { id: "policy", form: "대학정책 브리핑 (매주 수요일)", name: "대학정책 브리핑", when: "매주 수", text: "앵커(구 RISE)·글로컬 정책과 정부사업", issue: "최근 호 12월 30일" },
    { id: "uniq", form: "UNIQ 대학경쟁력 (매주 목요일)", name: "UNIQ 대학경쟁력", when: "매주 목", text: "세계 순위와 분야별 대학 경쟁력", issue: "첫 호 1월 7일" },
    { id: "startup", form: "창업 (매주 금요일)", name: "창업", when: "매주 금", text: "창업 지원사업과 마감 일정", issue: "첫 호 1월 8일" }
  ]
};
