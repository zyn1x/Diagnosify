"""Audit the actual array exporter and report per-class masked holdout performance."""

import json
import random
from collections import Counter
from pathlib import Path

from backend.patients.vocabulary import ALERT, CATALOGUE, CHEST
from ml_service.partial import Observation, PartialModel

from .partial import mask
from .train import OUT, read


def main():
    model = PartialModel(OUT / "serving" / "partial.npz")
    info = json.loads((OUT / model.version / "evaluation.json").read_bytes())
    code = {v["feature"]: k for k, v in CATALOGUE.items()}
    schema = {
        key + "_@_" + v for key, c in code.items() for v in CATALOGUE[c]["options"]
    } | {key for key, c in code.items() if not CATALOGUE[c]["options"]}
    assert schema == set(model.index)
    assert model.labels == info["labels"]
    counts = Counter()
    returned = Counter()
    rng = random.Random(123)
    for row in read("test"):
        age, sex, tokens = mask(row, model.history, rng)
        p = model.predict(
            Observation(schema_id="partial-v1", age=age, sex=sex, tokens=tokens)
        )
        counts["total"] += 1
        if p.candidates:
            counts["predicted"] += 1
            counts["correct"] += int(p.candidates[0].condition == row[3])
        if any(
            code[t.split("_@_")[0]] in ALERT
            or (t.startswith(("E_55_@_", "E_57_@_")) and t.split("_@_")[1] in CHEST)
            for t in tokens
        ):
            counts["warning"] += 1
        elif p.candidates:
            counts["display"] += 1
            returned[row[3]] += 1
            counts["display_correct"] += int(p.candidates[0].condition == row[3])
    metrics = info["metrics"]
    assert abs(counts["predicted"] / counts["total"] - metrics["coverage"]) < 1e-6
    assert (
        abs(counts["correct"] / counts["predicted"] - metrics["selective_accuracy"])
        < 1e-6
    )
    lines = [
        "# Partial report evaluation",
        f"Run {model.version} on {counts['total']} masked synthetic adult records. Each row represents a different complete feature signature before masking. Identical partial inputs are possible. Scores below are pre-abstention. The last column counts rows receiving a ranking after the model and direct-entry warning filters. It does not measure clinical safety.",
        f"Model returned {counts['predicted']} rankings before the warning screen. The screen flagged {counts['warning']} records including some already withheld. {counts['display']} rankings would be shown ({counts['display_correct']} correct top labels).",
        "|Label|Test rows|Precision|Recall|F1|Specificity|Shown|\n|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label in model.labels:
        r = info["classes"][label]
        lines[-1] += (
            f"\n|{label}|{int(r['support'])}|{r['precision']:.3f}|{r['recall']:.3f}|{r['f1-score']:.3f}|{r['specificity']:.3f}|{returned[label]}|"
        )
    Path("docs/PARTIAL_EVALUATION.md").write_text(
        "\n\n".join(lines) + "\n", encoding="utf8"
    )
    print(counts)


if __name__ == "__main__":
    main()
