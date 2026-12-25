"""Stream the official synthetic splits without extracting private copies."""

import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

SPLITS = ("train", "validate", "test")
FIELDS = [
    "AGE",
    "DIFFERENTIAL_DIAGNOSIS",
    "SEX",
    "PATHOLOGY",
    "EVIDENCES",
    "INITIAL_EVIDENCE",
]
TOKEN = re.compile(r"'(E_\d+(?:_@_[\w.-]+)?)'")


def catalogue(root: Path):
    evidence = json.loads((root / "release_evidences.json").read_bytes())
    conditions = json.loads((root / "release_conditions.json").read_bytes())
    tokens = set()
    for key, item in evidence.items():
        if key != item["name"]:
            raise ValueError("Invalid evidence index")
        if item["data_type"] == "B":
            tokens.add(key)
        else:
            tokens.update(f"{key}_@_{v}" for v in item["possible-values"])
    return tokens, {c["cond-name-eng"] for c in conditions.values()}


def parse(row: dict, tokens: set[str], labels: set[str]):
    age = int(row["AGE"])
    sex = row["SEX"]
    label = row["PATHOLOGY"]
    raw = row["EVIDENCES"]
    items = TOKEN.findall(raw)
    if str(items) != raw or not items or not tokens.issuperset(items):
        raise ValueError("Invalid evidence list")
    if (
        row["INITIAL_EVIDENCE"] not in items
        or sex not in ("M", "F")
        or age < 0
        or label not in labels
    ):
        raise ValueError("Invalid demographic, label or initial evidence")
    return age, sex, tuple(sorted(set(items))), label


def rows(root: Path, split: str) -> Iterator:
    if split not in SPLITS:
        raise ValueError("Unknown partition")
    tokens, labels = catalogue(root)
    name = f"release_{split}_patients"
    with (
        zipfile.ZipFile(root / (name + ".zip")) as archive,
        archive.open(name) as source,
    ):
        reader = csv.DictReader(io.TextIOWrapper(source, encoding="utf-8"))
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected columns")
        for row in reader:
            yield parse(row, tokens, labels), row["DIFFERENTIAL_DIAGNOSIS"]


def signature(features: tuple) -> bytes:
    return hashlib.sha256(repr(features).encode()).digest()


def profile(root: Path):
    seen = set()
    report = {}
    for split in SPLITS:
        current = set()
        counts = Counter()
        total = duplicates = overlap = missing = 0
        for (age, sex, items, label), differential in rows(root, split):
            total += 1
            if age < 18:
                continue
            key = signature((age, sex, items))
            duplicates += key in current
            overlap += key in seen
            current.add(key)
            counts[label] += 1
            missing += not differential
        seen.update(current)
        report[split] = {
            "total": total,
            "adult": counts.total(),
            "within_duplicates": duplicates,
            "prior_overlap": overlap,
            "empty_differential": missing,
            "classes": len(counts),
            "distribution": counts,
        }
        print(
            split,
            {k: v for k, v in report[split].items() if k != "distribution"},
            flush=True,
        )
    return report


if __name__ == "__main__":
    result = profile(Path("dataset"))
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/profile.json").write_text(json.dumps(result, indent=2))
