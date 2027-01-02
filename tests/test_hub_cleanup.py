import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import update_hub_data as hub


def item(title, day="2026-12-30", name="A", **kw):
    return {"t": title, "s": None, "d": day + "T09:00", "d0": day, "src": [{"n": name, "u": "https://x/" + name}], "r": ["general"], "k": "news", "f": [], "sec": [], **kw}


class Classify(unittest.TestCase):
    def kind(self, title):
        _, _, rows, k, jb = hub.classify(title, None, [], [], "뉴스")
        return k, jb, rows

    def test_admission_is_not_a_job(self):
        self.assertEqual(self.kind("국립목포대, 2027학년도 정시모집 244명 선발…신입생 등록금 전액 지원")[:2], ("news", 0))

    def test_award_is_not_a_notice(self):
        self.assertEqual(self.kind("대구가톨릭대, 초등돌봄 프로그램 우수기관 선정…교육부장관 표창")[0], "news")

    def test_real_notice_and_job_stay(self):
        self.assertEqual(self.kind("중기부, 스마트서비스 지원사업 주관기관 모집… 1월 18일까지 신청")[0], "notice")
        self.assertEqual(self.kind("기초과학연구원 선임연구원 채용 공고")[:2], ("notice", 1))

    def test_bootcamp_row(self):
        self.assertNotIn("bootcamp", self.kind("제주 앵커, 내년 360억원 투입해 인재양성")[2])
        self.assertIn("bootcamp", hub.classify("경남대 반도체부트캠프사업단 경진대회 개최", None, [], [], "뉴스")[1])


    def test_topic_comes_from_title(self):
        _, _, rows, _, _ = hub.classify("초대 검찰총장 지명", "AI 수사 체계를 갖춘다", [], ["university"], "한국대학신문")
        self.assertEqual(rows, [])
        self.assertEqual(hub.classify("월드랩스, 도시 규모 3D 공간 생성", "생성형 모델이다", ["ai"], [], "AI타임스")[2], ["ai"])
        for t, want in (("시대 전환의 길목", False), ("국립창원대, 연합대학 출범", True), ("확대 개편", False), ("전북대 공동대응 TF 출범", True)):
            self.assertEqual(hub.is_university(t), want, t)

    def test_lookalikes_are_not_notices(self):
        for t in ("전주공고, 피지컬 AI 인재 양성", "큐렉소 로봇 인공고관절 수술 100례", "경운대, 미래항공모빌리티 연구", "11월 공모금액 급감", "채용률 하락 해법은"):
            self.assertEqual(self.kind(t)[0], "news", t)

    def test_skipped_stories(self):
        for t in ("[신년사] 국토부 장관 “주택공급”", "[기고] AI와 대학", "[신간] 로봇의 시대", "공소청 검찰 개혁", "서울시의원 UAM 조례 통과", "[인사] 서원대"):
            self.assertTrue(hub.skip_story(t), t)
        self.assertFalse(hub.skip_story("李대통령 “국민 AI 역량 강화는 국가 책임”"))

    def test_hospital_staff_notice_is_dropped(self):
        self.assertFalse(hub.relabel(item("[충남대학교병원] 신규의료진(임상교수요원) 공개채용 모집공고")))

    def test_title_deadline(self):
        self.assertEqual(hub.title_deadline("지원사업 모집… 1월 18일까지 신청", "2026-12-31"), "2027-01-18")
        self.assertEqual(hub.title_deadline("모집… 2027년 1월 6일까지 신청", "2026-12-25"), "2027-01-06")
        self.assertEqual(hub.title_deadline("12월 9일 공고 16건", "2026-12-09"), "")

    def test_summary_ends_at_sentence(self):
        self.assertEqual(hub.tidy_summary("테슬라가 3세대 휴머노이드 로봇 모델을 지난주 공개했다.이번 모델은 원격 조종 없이 " + "움직인다 " * 60), "테슬라가 3세대 휴머노이드 로봇 모델을 지난주 공개했다.")
        cut = hub.tidy_summary("끝나지 않는 문장 " * 40)
        self.assertTrue(cut.endswith("…") and len(cut) <= 181)
        self.assertEqual(hub.tidy_summary(cut), cut)


class Merge(unittest.TestCase):
    def test_same_story_is_grouped(self):
        out, n = hub.merge_same_story([
            item("박중화 서울시의원 발의 ‘서울시 UAM 육성 조례’ 본회의 통과", name="A"),
            item("박중화 서울시의원 대표발의 ‘서울시 UAM 육성 조례’ 본회의 통과", name="B")])
        self.assertEqual((len(out), n, [s["n"] for s in out[0]["src"]]), (1, 1, ["A", "B"]))

    def test_far_apart_or_personnel_stays(self):
        out, n = hub.merge_same_story([
            item("과기정통부 2027년 개인기초연구 신규과제 공모", "2026-12-10"),
            item("과기정통부 2027년 개인기초연구 신규과제 공모", "2026-12-30", "B"),
            item("[인사] 서원대", name="C"), item("[인사] 서원대학교", name="D")])
        self.assertEqual((len(out), n), (4, 0))

    def test_other_university_stays(self):
        _, n = hub.merge_same_story([
            item("국립순천대 ‘2027년 초기창업패키지’ 신규 주관기관 선정"),
            item("단국대, ‘2027년도 초기창업패키지’ 주관기관 재선정", name="B")])
        self.assertEqual(n, 0)

    def test_running_twice_changes_nothing(self):
        once, _ = hub.merge_same_story([item("로봇 산업 전망 보고서 발표, 시장 규모 두 배 성장"), item("로봇 산업 전망 보고서 발표 시장 규모 2배 성장", name="B")])
        twice, n = hub.merge_same_story(once)
        self.assertEqual((len(twice), n), (len(once), 0))


if __name__ == "__main__":
    unittest.main()
