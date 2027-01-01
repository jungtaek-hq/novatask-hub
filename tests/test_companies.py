"""python3 -m unittest discover tests  (네트워크 없이 실행)"""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("hub", Path(__file__).parent.parent / "scripts" / "update_hub_data.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)
NOW_ISO = hub.NOW.isoformat()


def gh(title, loc="Seoul, South Korea", n=1, posted=NOW_ISO, end=None):
    return {"title": title, "location": {"name": loc}, "absolute_url": f"https://x/jobs/{n}", "first_published": posted, "application_deadline": end}


class CompanyTest(unittest.TestCase):
    def titles(self, *rows):
        return [j["title"] for j in hub.co_items("gh", "t", "T", {"jobs": list(rows)})]

    def test_keeps_recent_korean_postings_only(self):
        self.assertEqual(self.titles(gh("A"), gh("B", "Tokyo"), gh("C", posted="2020-01-01T00:00:00Z"), gh("D", posted=None),
                                     gh("(인재풀) E"), gh("F", end="2020-01-01"), gh("G", "Paris; London; Tokyo; Seoul")), ["A"])

    def test_duplicates_and_cap(self):
        self.assertEqual(self.titles(gh("A", n=1), gh("A", n=2)), ["A"])
        self.assertEqual(len(self.titles(*[gh(f"T{i}", n=i) for i in range(40)])), hub.CO_PER_COMPANY)

    def test_all_formats(self):
        ms = hub.NOW.timestamp() * 1000
        cases = {
            "lv": [{"text": "A", "categories": {"allLocations": ["Seoul"]}, "hostedUrl": "https://x/1", "createdAt": ms}],
            "ab": {"jobs": [{"title": "A", "location": "Korea", "jobUrl": "https://x/1", "publishedAt": NOW_ISO},
                            {"title": "B", "location": "Korea", "jobUrl": "https://x/2", "publishedAt": NOW_ISO, "isListed": False}]},
            "bz": [{"name": "A", "url": "https://x/1", "published_date": NOW_ISO, "locations": [{"name": "Gumi, KR"}]}],
        }
        for kind, res in cases.items():
            got = hub.co_items(kind, "t", "T", res)
            self.assertEqual([(j["title"], j["posted"], j["deadline"]) for j in got], [("A", hub.TODAY, "")], kind)

    def test_failed_company_keeps_recent_items_only(self):
        data = {"rows": [{"id": "jobs_gen"}, {"id": "startup"}], "jobs": {"co_kr": [
            {"co": "a", "title": "t", "posted": "1", "seen": hub.TODAY}, {"co": "a", "title": "t", "posted": "1", "seen": "2020-01-01"}, {"co": "gone", "title": "t", "posted": "1", "seen": hub.TODAY}]}}
        with mock.patch.object(hub, "CO_BOARDS", [("gh", "a", "A"), ("gh", "b", "B")]), \
             mock.patch.object(hub, "fetch_url", side_effect=[OSError(), json.dumps({"jobs": [gh("N")]}).encode()]):
            hub.update_companies(data)
        self.assertEqual([j["co"] for j in data["jobs"]["co_kr"]], ["a", "b"])
        self.assertEqual([r["id"] for r in data["rows"]], ["jobs_gen", "jobs_co", "startup"])

    def test_order_mixes_companies_and_puts_robot_ai_first(self):
        def j(co, title, posted="2027-01-01"):
            return {"co": co, "title": title, "posted": posted}
        got = hub.co_order([j("coupang", "물류센터 보건관리자"), j("coupang", "가맹점 운영 담당자"), j("openai", "Account Director"), j("42dot", "AI Engineer"),
                            j("42dot", "Machine Learning Engineer", "2026-12-01"), j("seoulrobotics", "전장 설계 엔지니어", "2026-11-01")])
        self.assertEqual([x["co"] for x in got], ["seoulrobotics", "42dot", "42dot", "openai", "coupang", "coupang"])

    def test_drop_saramin(self):
        data = {"jobs": {"x": [{"url": "https://www.saramin.co.kr/a"}, {"url": "https://a.kr/1"}, {"url": "https://a.kr/2", "site": "사람인"}]}, "lnotices": [{"url": "http://saramin.co.kr/b"}]}
        self.assertEqual(hub.drop_saramin(data), 3)
        self.assertEqual((len(data["jobs"]["x"]), data["lnotices"]), (1, []))


if __name__ == "__main__":
    unittest.main()
