"""Uniform, bounded CPU experiment on distinct adult feature sets."""

import json
import random
from pathlib import Path

from .dataset import SPLITS, catalogue, rows, signature


def sample(source, seen: set, limit: int, seed: int):
    rng = random.Random(seed)
    result = []
    count = 0
    for (age, sex, evidence, label), diff in source:
        key = signature((age, sex, evidence))
        if age < 18 or key in seen:
            continue
        seen.add(key)
        count += 1
        row = (age, sex, evidence, label, diff)
        if count <= limit:
            result.append(row)
        else:
            index = rng.randrange(count)
            if index < limit:
                result[index] = row
    rng.shuffle(result)
    return result


if __name__ == "__main__":
    root = Path("dataset")
    out = Path("artifacts")
    out.mkdir(exist_ok=True)
    seen = set()
    for i, split in enumerate(SPLITS):
        records = sample(rows(root, split), seen, [24000, 8000, 6000][i], 42 + i)
        (out / f"{split}.json").write_text(json.dumps(records))
        print(split, len(records), flush=True)
    (out / "tokens.json").write_text(json.dumps(sorted(catalogue(root)[0])))
