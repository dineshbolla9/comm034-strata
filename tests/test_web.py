import io
import unittest
from itertools import combinations
from web import app_for, OPTIONS, LIMIT
from indexer import Memory


class Requests(unittest.TestCase):
    def setUp(self):
        self.http = app_for(Memory()).test_client()

    def upload(self, views, note=b"Deep slate.",title="site.txt"):
        return self.http.post("/read", data={"view":views, "note":(io.BytesIO(note),title)})

    def test_all_selections(self):
        for n in range(1,4):
            for group in combinations(sorted(OPTIONS),n):
                resp = self.upload(list(group))
                self.assertEqual(resp.status_code,200)
                self.assertEqual(set(resp.json["items"][0]["result"]),set(group))
                self.assertEqual("terms" in group,"matrix" in resp.json)

    def test_input(self):
        self.assertEqual(self.upload([]).status_code,400)
        self.assertEqual(self.upload(["extra"]).status_code,400)
        self.assertEqual(self.upload(["starts"],b"z"*(LIMIT+1)).status_code,413)
        self.assertEqual(self.upload(["terms"],b"\x80").status_code,422)
        self.assertEqual(self.upload(["terms"],title="a.csv").status_code,400)

    def test_refresh(self):
        self.assertEqual(self.http.get("/refresh").status_code,405)
        self.assertEqual(self.http.post("/refresh",json={}).status_code,400)
        self.upload(["terms"])
        self.assertEqual(self.http.post("/refresh",json={"refresh":True}).json,{"imported":1})
        self.assertEqual(self.http.get("/report").json["totals"]["words"],2)

    def test_safe_name(self):
        item=self.upload(["starts"],title="../../rock.txt").json["items"][0]
        self.assertEqual(item["name"],"rock.txt")

    def test_examples(self):
        response=self.http.get("/examples")
        self.assertEqual(len(response.json),3)
        self.assertIn("frame-ancestors 'none'",response.headers["Content-Security-Policy"])
