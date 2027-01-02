"""python3 -m unittest discover tests  (네트워크 없이 실행)"""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("hub", Path(__file__).parent.parent / "scripts" / "update_hub_data.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)


def row(sn, title, org="가나기술공사", region="서울", emp="정규직", ncs="경영.회계.사무", end="20991231"):
    return {"recrutPblntSn": sn, "recrutPbancTtl": title, "instNm": org, "workRgnNmLst": region,
            "hireTypeNmLst": emp, "ncsCdNmLst": ncs, "pbancBgngYmd": "20261226", "pbancEndYmd": end}


class AlioTest(unittest.TestCase):
    def section(self, *a, **k):
        it = hub.alio_item(row(*a, **k))
        return it and it["section"]

    def test_sections(self):
        self.assertEqual(self.section(1, "로봇 분야 직원 채용", region="서울,대구"), "stu_adv_dg")
        self.assertEqual(self.section(2, "연구직 채용", region="경북"), "staff_dg")
        self.assertEqual(self.section(3, "한국식품연구원 행정직 신입 채용", org="한국식품연구원"), "stu_gen_nat")
        self.assertEqual(self.section(4, "시설관리 직원 채용", region="대구"), "stu_gen_dg")
        self.assertIsNone(self.section(7, "재활병원 물리치료사 채용"))
        self.assertIsNone(self.section(8, "병원 간호사 채용", region="대구"))
        self.assertEqual(self.section(11, "정보보안 담당 채용", region="대구", ncs="정보통신"), "stu_adv_dg")
        self.assertIsNone(self.section(9, "기간제근로자 채용", ncs="건설,기계,전기.전자"))
        self.assertEqual(self.section(10, "직원 채용", ncs="정보통신"), "stu_adv_nat")
        self.assertIsNone(self.section(5, "행정직 경력 채용"))
        self.assertIsNone(self.section(6, "신입 채용", end="20200101"))

    def test_public_institutions_stay_except_named(self):
        self.assertIsNone(self.section(1, "청년인턴(업무지원/감염관리실, 총무인사팀) 채용 공고", org="경북대학교치과병원", region="대구"))
        self.assertIsNone(self.section(2, "전쟁기념사업회 2026-4차 직원 채용 공고", org="전쟁기념사업회", ncs="정보통신"))
        self.assertEqual(self.section(3, "체험형 청년인턴 신규채용 공고", org="한국토지주택공사", region="대구"), "stu_gen_dg")
        self.assertEqual(self.section(4, "사무직 신입 채용", org="한국수자원공사"), "stu_gen_nat")

    def test_unfit_listed_posting_is_removed(self):
        jobs = {"stu_gen_dg": [{"src": "alio", "id": "1", "title": "직원 채용", "org": "전쟁기념사업회"},
                               {"src": "hibrain", "id": "2", "title": "직원 채용", "org": "x"}]}
        self.assertEqual(hub.drop_unfit_jobs(jobs), 1)
        self.assertEqual([j["id"] for j in jobs["stu_gen_dg"]], ["2"])

    def test_item_shape(self):
        it = hub.alio_item(row(308058, "직원 채용", region="서울,대구", emp="무기계약직,비정규직"))
        self.assertEqual(it["region"], "대구 외 1")
        self.assertEqual(it["emp"], "무기계약직 외 1")
        self.assertEqual(it["deadline"], "2099-12-31")
        self.assertEqual(it["url"], "https://job.alio.go.kr/recruitview.do?idx=308058")

    def test_merge_keeps_other_sources_and_drops_closed(self):
        jobs = {"stu_gen_dg": [{"src": "alio", "id": "1", "section": "stu_gen_dg", "deadline": "2099-01-01"},
                               {"src": "alio", "id": "2", "section": "stu_gen_dg", "deadline": "2099-01-01"},
                               {"src": "hibrain", "id": "9", "deadline": "2099-01-01"}],
                "su_nat": [{"src": "kstartup", "id": "7"}]}
        n = hub.merge_alio(jobs, [row(1, "로봇 직원 채용", region="대구"), row(3, "직원 채용", region="대구")])
        self.assertEqual(n, 1)
        self.assertEqual({j["id"] for j in jobs["stu_gen_dg"]}, {"1", "3", "9"})
        self.assertEqual(jobs["su_nat"], [{"src": "kstartup", "id": "7"}])

    def test_listed_posting_stays_until_deadline(self):
        jobs = {"stu_adv_nat": [{"src": "alio", "id": "5", "section": "stu_adv_nat"}]}
        hub.merge_alio(jobs, [row(5, "설비 경력 채용")])
        self.assertEqual([j["id"] for j in jobs["stu_adv_nat"]], ["5"])

    def test_national_cap_prefers_newest(self):
        jobs = {}
        hub.merge_alio(jobs, [row(i, "신입 채용") for i in range(1, 51)])
        self.assertEqual({int(j["id"]) for j in jobs["stu_gen_nat"]}, set(range(31, 51)))

    def test_listed_posting_survives_cap(self):
        jobs = {"stu_gen_nat": [{"src": "alio", "id": "1", "section": "stu_gen_nat"}]}
        hub.merge_alio(jobs, [row(i, "신입 채용") for i in range(1, 51)])
        self.assertEqual({int(j["id"]) for j in jobs["stu_gen_nat"]}, {1} | set(range(31, 51)))

    def test_detail_is_kept_until_posting_changes(self):
        old = hub.alio_item(row(1, "직원 채용", region="대구")) | {"qual": "학사 이상", "detail_at": "2027-01-01"}
        jobs = {"stu_gen_dg": [dict(old)]}
        hub.merge_alio(jobs, [row(1, "직원 채용", region="대구")])
        self.assertEqual(jobs["stu_gen_dg"][0]["qual"], "학사 이상")
        hub.merge_alio(jobs, [row(1, "직원 채용", region="대구", end="20991130")])
        self.assertNotIn("detail_at", jobs["stu_gen_dg"][0])

    def test_detail_fields(self):
        res = {"resultCode": 200, "result": {"recrutPblntSn": 1, "aplyQlfcCn": "1. 학사 이상\r\n - 2027년 2월 졸업 예정자 포함",
               "prefCn": None, "files": [{"atchFileType": "C", "url": "https://x/c"}, {"atchFileType": "A", "url": "https://x/a"}]}}
        with mock.patch.object(hub, "fetch_url", lambda u, timeout=0: json.dumps(res).encode()):
            d = hub.alio_detail("k", "1")
            self.assertEqual(d, {"qual": "1. 학사 이상 - 2027년 2월 졸업 예정자 포함", "notice_file": "https://x/a", "detail_at": hub.TODAY})
            self.assertRaises(RuntimeError, hub.alio_detail, "k", "2")

    def test_detail_failure_stops_early_and_keeps_list(self):
        jobs = {"stu_gen_dg": [{"src": "alio", "id": str(i)} for i in range(10)]}
        with mock.patch.object(hub, "fetch_url", side_effect=ValueError) as m:
            self.assertEqual(hub.add_alio_details(jobs, "k"), 0)
        self.assertEqual((m.call_count, len(jobs["stu_gen_dg"])), (3, 10))

    def test_paging_and_key(self):
        urls = []

        def fake(url, timeout=0):
            urls.append(url)
            return json.dumps({"resultCode": 200, "totalCount": 150, "result": [row(1, "x")]}).encode()
        with mock.patch.object(hub, "fetch_url", fake):
            hub.fetch_alio_rows("a%2Bb%3D")
        self.assertEqual(len(urls), 2)
        self.assertIn("serviceKey=a%2Bb%3D&", urls[0])

    def test_retry_on_connection_error(self):
        replies = [TimeoutError("timed out"), b"ok"]
        with mock.patch.object(hub, "fetch_url", side_effect=replies), mock.patch.object(hub.time, "sleep"):
            self.assertEqual(hub.fetch_retry("u"), b"ok")

    def test_failure_leaves_jobs_untouched(self):
        data = {"jobs": {"stu_gen_dg": [{"src": "alio", "id": "1"}]}}
        for reply in (b'{"resultCode": 401, "resultMsg": "bad"}', b"<xml/>", b'{"resultCode": 200, "result": []}'):
            with mock.patch.dict("os.environ", {"DATA_GO_KR_KEY": "k"}), \
                 mock.patch.object(hub, "fetch_url", lambda *a, **k: reply):
                self.assertFalse(hub.update_jobs(data))
        with mock.patch.dict("os.environ", {"DATA_GO_KR_KEY": ""}):
            self.assertFalse(hub.update_jobs(data))
        self.assertEqual(data, {"jobs": {"stu_gen_dg": [{"src": "alio", "id": "1"}]}})


if __name__ == "__main__":
    unittest.main()
