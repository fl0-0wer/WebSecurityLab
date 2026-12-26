import unittest
import sqlite3
import json
from lab import ROOT, read_order, review
from policy import can_read


class Audit(unittest.TestCase):
    def setUp(self):
        self.events = [json.loads(s) for s in (ROOT/"events.jsonl").read_text(encoding="utf8").splitlines() if s.strip()]

    def test_classification(self):
        rows = review(self.events)
        self.assertEqual([v for _,v in rows], ["本人成功","请求被拒绝","非本人成功，需复核","匿名成功，需复核","归属缺失，待核查","请求被拒绝","服务端错误，待核查"])

    def test_conflicting_id(self):
        with self.assertRaisesRegex(ValueError, self.events[0]['id']):
            review(self.events + [dict(self.events[0], status=401)])

    def test_server_error(self):
        self.assertEqual(review([dict(self.events[0],status=500)])[0][1],"服务端错误，待核查")

    def test_anonymous_success_needs_review(self):
        event = dict(self.events[0], id="E08", actor=None, status=200)
        self.assertEqual(review([event])[0][1], "匿名成功，需复核")

    def test_e07_owner_request_failed(self):
        rows = {e["id"]: (e, verdict) for e, verdict in review(self.events)}
        event, verdict = rows["E07"]
        self.assertEqual(event, dict(rows["E01"][0], id="E07", status=500))
        self.assertEqual(verdict, "服务端错误，待核查")
        self.assertEqual({key for key, (_, v) in rows.items() if "需复核" in v}, {"E03", "E04"})


class Orders(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL, destination TEXT)")
        self.db.executemany("INSERT INTO orders VALUES(?,?,?)",[(101,7,"成都"),(102,8,"重庆")])

    def test_own_order(self):
        self.assertEqual(read_order(self.db,7,101),(200,{"destination":"成都"}),"本人也被拒绝了，请检查 policy.py")
        self.assertEqual(read_order(self.db,8,102),(200,{"destination":"重庆"}))

    def test_other_order(self):
        self.assertEqual(read_order(self.db,8,101),(404,None))

    def test_order_102_visible_only_to_owner(self):
        self.assertEqual(read_order(self.db, 8, 102), (200, {"destination": "重庆"}))
        self.assertEqual(read_order(self.db, 7, 102), (404, None))

    def test_anonymous(self):
        self.assertEqual(read_order(self.db,None,101),(401,None))

    def test_missing_order(self):
        self.assertEqual(read_order(self.db,7,999),(404,None))

    def test_missing_identity(self):
        self.assertFalse(can_read(None,None))
        self.assertFalse(can_read(None,7))
        self.assertFalse(can_read(7,None))


if __name__=="__main__":
    unittest.main(verbosity=2)
