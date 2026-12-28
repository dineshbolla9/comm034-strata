from hashlib import sha256
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from infra.ship import assemble, empty_setting


class Archive(unittest.TestCase):
    def test_permissions(self):
        with TemporaryDirectory() as d:
            zip_path=Path(d)/"check.zip"
            file="web.py"
            version=sha256(sha256(Path(file).read_bytes()).hexdigest().encode()).hexdigest()
            assemble([file],version,zip_path)
            with ZipFile(zip_path) as z:
                self.assertEqual(z.read(file),Path(file).read_bytes())
                self.assertEqual(z.getinfo(file).external_attr>>16,0o100644)
            with self.assertRaises(ValueError):
                assemble([file],"stale",zip_path)
            with self.assertRaises(ValueError):
                assemble(["../outside.py"],version,zip_path)

    def test_identity_only(self):
        self.assertTrue(empty_setting("a",""))
        self.assertFalse(empty_setting("a","AccountName=b"))
        self.assertFalse(empty_setting("a","AccountKey=value"))
