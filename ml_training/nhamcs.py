"""Offline annual NHAMCS public-use integration. Never emit individual visits."""

import argparse
import hashlib
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, log_loss, precision_recall_fscore_support
from threadpoolctl import threadpool_limits

from ml_service.nhamcs import (
    FEATURES,
    HISTORY,
    LABELS,
    SCHEMA,
    SYMPTOMS,
    VITALS,
    SurveyModel,
    design,
)

ROOT = Path("data/nhamcs")
URL = (
    "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Dataset_Documentation/NHAMCS/stata/"
)
HASHES = [
    "537832e04aaad5949f38bbb0492e45041ba5fbdc716b4a416cb55e79f327f655",
    "1c2ef8fb29e24d6e7ce2c455c830e9fa994e335dba139df30ff11bbfdb6162a4",
    "78cbde244c3ec6e1f9d41853b027df12a40ccac75a7fdb5ed3c45a865750f132",
    "1c62f4f240390b9f73bf32bce2b65ec662e98db13d81bfe5aaa5192a148aae9f",
    "1c9de2ddd3e3ada0fa1b9faafeac6471f5f27b4e614908636d4eaff511d93a1b",
    "d1e33d8189077b6ad3271068f9765dd96c3affbfe628f2079611326968623e47",
    "aa32e635ef9564b1c8e03cea16c87ec2ed02e9a928d22a257df18100a38ad683",
]
RFV = [f"RFV{i}" for i in range(1, 6)]


def load(year, download):
    file = ROOT / f"ed{year}-stata.zip"
    if download and not file.exists():
        import httpx

        response = httpx.get(URL + file.name, timeout=90, follow_redirects=True)
        response.raise_for_status()
        payload = response.content
    else:
        payload = file.read_bytes()
    if hashlib.sha256(payload).hexdigest() != HASHES[year - 2016]:
        raise ValueError(f"Check CDC release for {year}")
    if not file.exists():
        ROOT.mkdir(exist_ok=True, parents=True)
        file.write_bytes(payload)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        (name,) = [n for n in archive.namelist() if n.lower().endswith(".dta")]
        stream = io.BytesIO(archive.read(name))
    fields = [
        "AGE",
        "DIAG1",
        "PRDIAG1",
        *RFV,
        *[v[0] for v in VITALS.values()],
        *[s for cols in HISTORY.values() for s in cols],
    ]
    with pd.read_stata(stream, iterator=True, convert_categoricals=False) as reader:
        names = {n.upper(): n for n in reader.variable_labels()}
        return reader.read(columns=[names[k] for k in fields]).rename(columns=str.upper)


def prepare(df):
    x = pd.DataFrame({"age": df.AGE})
    reasons = df[RFV] // 10
    for key, codes in SYMPTOMS.items():
        x[key] = reasons.isin(codes).any(axis=1).astype(float)
    for key, cols in HISTORY.items():
        x[key] = df[list(cols)].eq(1).any(axis=1).astype(float)
    for key, (source, lo, hi) in VITALS.items():
        values = df[source].astype(float)
        if source == "TEMPF":
            values = (values / 10 - 32) * 5 / 9
        x[key] = values.where(values.between(lo, hi))
    x.loc[x.diastolic >= x.systolic, ["diastolic", "systolic"]] = np.nan
    code = df.DIAG1.str.strip()
    mask = (
        df.AGE.between(18, 94)
        & df.PRDIAG1.eq(0)
        & code.str.match(r"^[A-Z][0-9][0-9A-Z]")
        & x[list(SYMPTOMS)].any(axis=1)
        & x[list(VITALS)].count(axis=1).ge(2)
    )
    group = code.str[0].replace({"A": "ABU07", "B": "ABU07", "S": "ST", "T": "ST"})
    group = group.mask(code.str.startswith("U07"), "ABU07")
    group = group.where(group.isin(LABELS), "other")
    return x.loc[mask, FEATURES].to_numpy(float), group[mask].map(
        {k: i for i, k in enumerate(LABELS)}
    ).to_numpy(int)


def metrics(y, p):
    pred = p.argmax(axis=1)
    correct = pred == y
    confidence = p.max(axis=1)
    bins = np.minimum((confidence * 10).astype(int), 9)
    ece = abs(np.bincount(bins, weights=correct - confidence)).sum() / len(y)
    return [
        correct.mean(),
        (np.argsort(-p, axis=1)[:, :3] == y[:, None]).any(axis=1).mean(),
        f1_score(y, pred, average="macro"),
        log_loss(y, p),
        ((p - np.eye(len(LABELS))[y]) ** 2).sum(axis=1).mean(),
        ece,
    ]


def train(download):
    rows = []
    parts = []
    for year in range(2016, 2023):
        df = load(year, download)
        x, y = prepare(df)
        rows.append(
            f"|{year}|{len(df)}|{len(y)}|{np.isfinite(x[:, -6:]).all(axis=1).sum()}|"
        )
        parts.append((x, y))
    train_x, train_y = map(np.concatenate, zip(*parts[:5]))
    (valid, vy), (test, ty) = parts[5:]
    median = np.nanmedian(train_x, axis=0)
    spread = np.nanstd(train_x, axis=0)
    spread[1:-6] = 1
    a, b, c = [design(v, median, spread) for v in (train_x, valid, test)]
    results = []
    forecasts = {}
    prior = np.bincount(train_y) / len(train_y)

    def record(name, prob, param):
        forecasts[name] = prob
        results.append(
            f"|{name}|{param}|" + "|".join(f"{n:.4f}" for n in metrics(ty, prob)) + "|"
        )

    record("Training prior", np.tile(prior, (len(ty), 1)), "-")
    s = 1 + len(SYMPTOMS)
    h = s + len(HISTORY)
    for name, cols in [
        ("Symptoms", slice(0, s)),
        ("Symptoms + history", slice(0, h)),
        ("Symptoms + vitals", np.r_[0:s, h : a.shape[1]]),
        ("Full", slice(None)),
    ]:
        trials = []
        for strength in (0.01, 0.1, 1.0, 10.0):
            model = LogisticRegression(alpha=1 / strength, max_iter=1000).fit(
                a[:, cols], train_y
            )
            if model.n_iter_.max() >= 1000:
                raise RuntimeError("No convergence")
            trials.append(
                (log_loss(vy, model.predict_proba(b[:, cols])), strength, model)
            )
        _, best, model = min(trials)
        record(name, model.predict_proba(c[:, cols]), best)
    dest = Path("artifacts/serving/nhamcs.npz")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.npz")
    version = hashlib.sha256(
        b"".join(v.tobytes() for v in (median, spread, model.coef_, model.intercept_))
        + SCHEMA.encode()
    ).hexdigest()[:16]
    np.savez(
        tmp,
        schema=SCHEMA,
        features=FEATURES,
        labels=list(LABELS),
        version=version,
        median=median,
        spread=spread,
        weights=model.coef_,
        bias=model.intercept_,
    )
    p = SurveyModel(tmp).probabilities(test)
    np.testing.assert_allclose(p, forecasts["Full"], atol=1e-10)
    tmp.replace(dest)
    stats = precision_recall_fscore_support(
        ty, p.argmax(axis=1), labels=range(len(LABELS)), zero_division=0
    )
    details = [
        f"|{label}|{n}|{pr:.3f}|{r:.3f}|{f:.3f}|"
        for label, (pr, r, f, n) in zip(LABELS.values(), zip(*stats))
    ]
    diff = np.log(p[np.arange(len(ty)), ty]) - np.log(
        forecasts["Symptoms + history"][np.arange(len(ty)), ty]
    )
    rng = np.random.default_rng(42)
    lo, hi = np.quantile(
        [rng.choice(diff, len(diff)).mean() for _ in range(2000)], [0.025, 0.975]
    )
    report = [
        "# NHAMCS ED research evaluation",
        "",
        f"Bundle {version}. Adult visits with a mapped complaint, at least two supported measurements and a usable primary code without a probable or rule-out flag. Complete means all six measurements. Counts are unweighted.",
        "",
        "|Year|Source visits|Eligible|Complete vitals|",
        "|---|---:|---:|---:|",
        *rows,
        "",
        f"Fit on {len(train_y)} visits from 2016–2020. Selected C per variant by 2021 log loss on {len(vy)} visits. Evaluated on {len(ty)} visits in 2022. Age is included in all fitted variants. Lower loss, Brier and ten-bin calibration error are better.",
        "",
        "|Features|C|Top 1|Top 3|Macro F1|Log loss|Brier|ECE|",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        *results,
        "",
        f"Adding vitals reduced mean log loss by {diff.mean():.4f} (exploratory paired visit bootstrap 95% interval {lo:.4f} to {hi:.4f}, ignoring survey clustering).",
        "",
        "|Primary code group|Support|Precision|Recall|F1|",
        "|---|---:|---:|---:|---:|",
        *details,
        "",
        "These are ED coding outcomes, not validated disease probabilities. See [methods and limitations](NHAMCS.md).",
    ]
    Path("docs/NHAMCS_EVALUATION.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )
    print("\n".join(report[:25]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    with threadpool_limits(limits=1):
        train(parser.parse_args().download)
