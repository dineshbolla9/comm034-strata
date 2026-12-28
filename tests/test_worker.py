import subprocess
import sys
import unittest


class WorkerEnvironment(unittest.TestCase):
    def test_missing_main(self):
        # Reproduce the reduced module registry observed on Azure Python 3.12.
        snippet = """
import sys
from survey import warehouse
sys.modules.pop('__main__')
with warehouse() as (db, _):
    assert db.execute('SELECT count(*) FROM observations').fetchone() == (0,)
"""
        subprocess.run([sys.executable, "-c", snippet], check=True)
