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
        self.assertIn("bootcamp", self.kind("경남대 반도체부트캠프사업단 경진대회 개최")[2])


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
