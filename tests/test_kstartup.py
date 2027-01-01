"""python3 -m unittest discover tests  (네트워크 없이 실행)"""
import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock

spec = importlib.util.spec_from_file_location("hub_ks", Path(__file__).parent.parent / "scripts" / "update_hub_data.py")
hub = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hub)


def row(sn, title="예비창업자 모집", region="서울특별시", end="20991231", yn="Y"):
    return {"pbanc_sn": sn, "biz_pbanc_nm": title, "pbanc_ntrp_nm": "가나센터", "supt_regin": region,
            "supt_biz_clsfc": "사업화", "aply_trgt": "예비창업자", "biz_enyy": "예비창업자", "biz_trgt_age": "전체",
            "sprv_inst": "공공기관", "pbanc_rcpt_bgng_dt": "20270101", "pbanc_rcpt_end_dt": end, "rcrt_prgs_yn": yn}


def reply(rows, match):
    return json.dumps({"currentCount": len(rows), "matchCount": match, "totalCount": 30805, "data": rows}).encode()


class KStartupTest(unittest.TestCase):
    def test_region_and_filters(self):
        self.assertEqual(hub.kstartup_item(row(1, region="대구광역시"))["section"], "su_dg")
        self.assertEqual(hub.kstartup_item(row(2, region="경상북도"))["section"], "su_dg")
        self.assertEqual(hub.kstartup_item(row(3))["section"], "su_nat")
        self.assertIsNone(hub.kstartup_item(row(4, end="20200101")))
        self.assertIsNone(hub.kstartup_item(row(5, end="")))
        self.assertIsNone(hub.kstartup_item(row(6, yn="N")))

    def test_merge_replaces_closed_and_keeps_others(self):
        jobs = {"su_nat": [{"src": "kstartup", "id": "9", "deadline": "2026-12-31"}, {"src": "ext", "id": "x"}],
                "stu_gen_dg": [{"src": "alio", "id": "7"}]}
        self.assertEqual(hub.merge_kstartup(jobs, [row(1), row(2, region="대구광역시")]), 2)
        self.assertEqual({j["id"] for j in jobs["su_nat"]}, {"1", "x"})
        self.assertEqual([j["id"] for j in jobs["su_dg"]], ["2"])
        self.assertEqual(jobs["stu_gen_dg"], [{"src": "alio", "id": "7"}])

    def test_pages_and_wrapped_rows(self):
        pages = [reply([row(i) for i in range(1, 101)], 101), reply([{"item": row(101)}], 101)]
        with mock.patch.object(hub, "fetch_url", side_effect=pages) as f:
            self.assertEqual(len(hub.fetch_kstartup_rows("k%3D")), 101)
            self.assertIn("cond%5Brcrt_prgs_yn%3A%3AEQ%5D=Y", f.call_args[0][0])

    def test_failure_keeps_list_and_hides_key(self):
        data = {"jobs": {"su_nat": [{"src": "kstartup", "id": "9"}]}}
        with mock.patch.dict("os.environ", {"DATA_GO_KR_KEY": "SECRET="}), \
                mock.patch.object(hub, "fetch_kstartup_rows", side_effect=RuntimeError("bad SECRET%3D SECRET=")), \
                mock.patch("builtins.print") as p:
            self.assertFalse(hub.update_startup(data))
        self.assertEqual(data["jobs"]["su_nat"], [{"src": "kstartup", "id": "9"}])
        self.assertNotIn("SECRET", str(p.call_args_list))


if __name__ == "__main__":
    unittest.main()
