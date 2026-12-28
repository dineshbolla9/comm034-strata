from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from unittest import TestCase
from unittest.mock import patch
from indexer import Memory, process
import reading


class Index(TestCase):
    def setUp(self):
        self.store = Memory()
        self.files = [("A.txt", b"Rain. Rain."), ("B.txt", b"Rain on slate.")]

    def read(self, files, views=("terms",)):
        return process(self.store, files, views)

    def test_identity(self):
        with patch.object(reading,"read_bytes",wraps=reading.read_bytes) as call:
            a = self.read(self.files)["items"][0]
            b = self.read([("New.txt", self.files[0][1])],["starts"])["items"][0]
            self.assertEqual(a["digest"], sha256(b"Rain. Rain.").hexdigest())
            self.assertEqual((a["status"],b["status"]), ("New","Stored"))
            self.assertEqual(b["result"], {"starts":[("rain",2)]})
            self.assertEqual(call.call_count,2)

    def test_matrix(self):
        items = self.read(self.files+[self.files[1]])
        self.assertEqual(items["unique"], 2)
        self.assertEqual(items["matrix"][0],["rain",[2,1,1]])
        self.assertEqual(items["items"][2]["status"],"Twin")

    def test_parallel(self):
        with patch.object(reading,"read_bytes",wraps=reading.read_bytes) as fn:
            with ThreadPoolExecutor(8) as pool:
                out = list(pool.map(lambda _:self.read(self.files),range(16)))
            self.assertEqual(fn.call_count, 2)
            self.assertEqual(sum(i["status"]=="New" for b in out for i in b["items"]), 2)

    def test_expiry(self):
        digest = sha256(self.files[0][1]).hexdigest()
        old = self.store.replace(digest,None,{"Phase":"busy","Until":0})
        self.read(self.files)
        self.assertIsNone(self.store.replace(digest,old,{}))

    def test_partial(self):
        a = self.read([("empty.txt",b""),self.files[1]])
        self.assertIn("error",a["items"][0])
        self.assertEqual(len(self.store.completed()),1)

    def test_line_endings(self):
        self.assertEqual(self.read([("1",b"Rain.\r\n"),("2",b"Rain.\n")])["unique"],2)
