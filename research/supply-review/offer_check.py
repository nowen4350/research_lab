"""Keep the FY2026 outcomes out of estimation and prediction locking."""

from chain_views import activity, contexts, file_for, links, procure, single
from ledger_inputs import HERE, file_digest, read, sources
from offer_models import predict, score

LOCK = HERE / "offer-lock.json"


def training(db, root):
    contexts(db, root / "raw", root / "cache", ["202312", "202412"])
    rows = []
    coverage = []
    paths = []
    for y in (2024, 2025):
        path = file_for(db, root, y)
        paths.append(path)
        procure(db, path)
        rows.append(activity(db, y))
        coverage.append(
            single(
                db,
                """SELECT count(*) AS pairs,
              countif(mentioned) AS named,countif(materials>0) AS mapped,
              countif(majority) AS majority,
              countif(known>0) AS bidding_history
            FROM features""",
            )
        )
    funnel, outcomes = links(db, paths[-1], paths[0])
    forecasts, receipt = predict(rows[0], outcomes, rows[1])
    train_keys = [
        "contracts24.zip",
        "contracts.zip",
        "enduses.zip",
        "minerals.zip",
        "IMDB2312.ZIP",
        "IMDB2412.ZIP",
    ]
    return forecasts, {
        "protocol": file_digest(HERE / "protocol.md"),
        "forms": file_digest(HERE / "forms.json"),
        "input_digests": {k: sources()[k]["sha256"] for k in train_keys},
        "prior": coverage,
        "training_funnel": funnel,
        **receipt,
    }


def evaluate(db, root, forecasts, receipt):
    if receipt != read(LOCK):
        raise ValueError("Forecasts differ from lock")
    funnel, observed = links(db, file_for(db, root, 2026), file_for(db, root, 2025))
    return {"funnel": funnel, **score(forecasts, observed)}
