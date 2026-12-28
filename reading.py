"""A deterministic token stream keeps sentence order for the length trace."""
from collections import Counter
from pathlib import Path
from statistics import fmean, median, pstdev
from unicodedata import normalize
import re

STOP = frozenset(Path(__file__).with_name("stop.txt").read_text().split())
TOKEN = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+(?:['-][^\W_]+)*|[.!?…]+")
ABBREV = {"dr", "prof", "mr", "ms", "mrs", "fig", "no", "mt"}


def sentences(text):
    buf = []
    text = normalize("NFKC", text).casefold().replace("’", "'").replace("‑", "-").replace("‐", "-")
    for match in TOKEN.finditer(text):
        part = match[0]
        if part[0] in ".!?…":
            if buf and not (part == "." and buf[-1] in ABBREV):
                yield buf
                buf = []
        elif len(part) > 96:
            raise ValueError("A word exceeds 96 characters.")
        else:
            buf.append(part)
    if buf:
        yield buf


def read_bytes(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Save the note in UTF-8.") from exc
    if "\x00" in text:
        raise ValueError("Choose plain text.")
    sizes, terms, starts = [], Counter(), Counter()
    for row in sentences(text):
        sizes.append(len(row))
        starts[row[0]] += 1
        terms.update(t for t in row if t not in STOP)
    if not sizes:
        raise ValueError("No words to read.")
    return {"terms": dict(terms), "starts": dict(starts),
            "lengths": {"sequence": sizes, "mean": fmean(sizes),
                        "median": median(sizes), "sd": pstdev(sizes)}}


def rank(counts, limit):
    return sorted(counts.items(), key=lambda p: (-p[1], p[0]))[:limit]


def frequencies(filename):
    return rank(read_bytes(Path(filename).read_bytes())["terms"], 50)


def openings(filename):
    return rank(read_bytes(Path(filename).read_bytes())["starts"], 30)


def distribution(filename):
    return read_bytes(Path(filename).read_bytes())["lengths"]
