import unittest
import tempfile
from contextlib import closing
from lab import ROOT, review, read_order, json, Path
from evidence import open_fixture, replay, evidence


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/"demo.sqlite3"
        self.events = [json.loads(s) for s in (ROOT/"events.jsonl").read_text(encoding="utf8").splitlines() if s.strip()]
        self.rows = review(self.events)

    def test_e05(self):
        with closing(open_fixture(self.path)) as db:
            self.assertEqual(db.execute("SELECT owner FROM orders WHERE id=103").fetchone(), (7,))
            self.assertEqual(read_order(db,8,103), (404,None))
            self.assertIsNone(next(e for e in self.events if e["id"]=="E05")["owner"])
            result = replay(db,self.rows,read_order)
            self.assertEqual(len(result),7)
            self.assertEqual(result[4][1:8],(7,103,7,1,"允许",200,1))

    def test_differences(self):
        with closing(open_fixture(self.path)) as db:
            result = replay(db,self.rows,read_order)
            self.assertEqual([(x[0],x[6],x[9]) for x in result if x[6]!=x[9]], [("E03",200,404),("E04",200,401),("E07",500,200)])
            self.assertEqual([x[0] for x in result if x[7]],["E01","E05"])

    def test_repeat(self):
        html = evidence(self.root,self.rows,read_order)
        data = self.path.read_bytes()
        self.assertEqual(evidence(self.root,self.rows,read_order),html)
        self.assertEqual(self.path.read_bytes(),data)
        self.assertEqual(html.count('id="row-E03"'),1)
        self.assertIn('id="row-103"',(self.root/"订单表.html").read_text(encoding="utf8"))
