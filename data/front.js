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
  letters: [
    { name: "로봇·AI 부트캠프", when: "매주 월", text: "로봇 교육과 지역 로봇 사업 소식", issue: "05호 · 12월 28일", link: "bootcamp/index.html", action: "지난 호 보기" },
    { name: "채용·취업 브리프", when: "매주 화·목", text: "마감이 가까운 연구·기술직 공고", issue: "최근 호 12월 31일", subscribe: "jobs" },
    { name: "대학정책 브리핑", when: "매주 수", text: "앵커(구 RISE)·글로컬 정책과 정부사업", issue: "최근 호 12월 30일", subscribe: "policy" },
    { name: "UNIQ 대학경쟁력", when: "목요일", text: "세계 순위와 분야별 대학 경쟁력", issue: "첫 호 1월 7일", subscribe: "uniq" },
    { name: "창업", when: "금요일", text: "창업 지원사업과 마감 일정", issue: "첫 호 1월 8일", link: "#hub-biz-biz", action: "창업 공고 보기" }
  ]
};
