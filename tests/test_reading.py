import unittest
from pathlib import Path
from reading import read_bytes, rank, frequencies, openings, distribution, STOP


class Tokens(unittest.TestCase):
    def test_basalt(self):
        f = Path("notes/Basalt.txt")
        self.assertEqual(frequencies(f)[:2], [("basalt", 2), ("black", 2)])
        self.assertEqual(openings(f), [("black", 2), ("rain", 1)])
        result = distribution(f)
        self.assertEqual(result["sequence"], [5, 3, 4])
        self.assertEqual((result["mean"],result["median"]), (4,4))
        self.assertAlmostEqual(result["sd"], (2/3)**.5)

    def test_exclusions(self):
        sample = read_bytes(b"The and. The rain!")
        self.assertEqual(len(STOP), 127)
        self.assertEqual(sample["terms"], {"rain": 1})
        self.assertEqual(sample["starts"], {"the": 2})
        self.assertEqual(sample["lengths"]["sequence"], [2, 2])

    def test_stream(self):
        raw = "Dr. Noor’s map... 2.75 red-brown beds!".encode("utf-8-sig")
        sample = read_bytes(raw)
        self.assertEqual(sample["lengths"]["sequence"], [3, 3])
        self.assertIn("noor's", sample["terms"])
        self.assertIn("red-brown", sample["terms"])
        self.assertIn("2.75", sample["starts"])

    def test_limits(self):
        profile = read_bytes(" ".join(f"W{i:02d}." for i in range(65)).encode())
        self.assertEqual(rank(profile["terms"], 50)[-1], ("w49", 1))
        self.assertEqual(rank(profile["starts"], 30)[-1], ("w29", 1))

    def test_bad_file(self):
        for raw in (b"?!", b"   ", b"\xff", b"ab\x00cd", b"x"*97):
            with self.assertRaises(ValueError):
                read_bytes(raw)

    def test_even_and_final(self):
        two = read_bytes(b"A. The sun shines")["lengths"]
        self.assertEqual((two["mean"],two["median"],two["sd"]), (2,2,1))
        self.assertEqual(read_bytes(b"Rain")["lengths"]["sd"], 0)
