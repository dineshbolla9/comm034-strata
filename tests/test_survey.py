from unittest import TestCase
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from survey import publish, read_survey
from indexer import Memory, process


class Survey(TestCase):
    def setUp(self):
        self.db = Memory()
        self.files = [(p.name,p.read_bytes()) for p in Path("notes").glob("*.txt")]
        process(self.db,self.files,["terms"])

    def test_snapshot(self):
        self.assertEqual(read_survey(self.db)["totals"]["notes"],0)
        self.assertEqual(publish(self.db,"Manual"),3)
        report = read_survey(self.db)
        self.assertEqual(report["totals"],dict(notes=3,words=31,sentences=8,mean=3.88))
        self.assertEqual(report["terms"][0],dict(term="rain",uses=3,sites=3))
        self.assertEqual(report["breadth"][0]["term"],"rain")
        self.assertEqual(sum(x["uses"] for x in report["lengths"]), 8)

    def test_updated(self):
        publish(self.db,"Manual")
        process(self.db,[("Sand.txt",b"Wind lifts red dust. Wind clears.")]*2,["starts"])
        self.assertEqual(read_survey(self.db)["totals"]["notes"],3)
        self.assertEqual(publish(self.db,"Timer"),1)
        self.assertEqual(publish(self.db,"Timer"),0)
        report=read_survey(self.db)
        self.assertEqual(report["totals"],dict(notes=4,words=37,sentences=10,mean=3.7))
        self.assertEqual([x["imported"] for x in report["history"]],[0,1,3])

    def test_consistency(self):
        with ThreadPoolExecutor(3) as pool:
            fresh=list(pool.map(lambda _:publish(self.db,"Manual"),range(3)))
        self.assertEqual(sorted(fresh),[0,0,3])
        self.assertEqual(len(read_survey(self.db)["history"]),3)

    def test_retain(self):
        publish(self.db,"Timer")
        self.db.completed = lambda: []
        with self.assertRaises(RuntimeError):
            publish(self.db,"Manual")
        self.assertEqual(read_survey(self.db)["totals"]["notes"],3)

    def test_deep_term(self):
        self.db=Memory()
        rows=[(str(i),(" ".join(f"a{i}t{j}" for j in range(60))+" zinc").encode()) for i in range(3)]
        process(self.db,rows,["terms"])
        publish(self.db,"Manual")
        self.assertEqual(read_survey(self.db)["terms"][0]["term"],"zinc")
