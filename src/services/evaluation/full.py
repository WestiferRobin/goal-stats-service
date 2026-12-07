"""Content-pinned full evidence package and offline calculator outputs; no network or DB writes."""

from datetime import date
from typing import Any

from engine.evaluation.evidence import (
    FULL_MANIFEST_SHA256 as MANIFEST_SHA256,
)
from engine.evaluation.evidence import (
    FULL_ROOT as ROOT,
)
from engine.evaluation.evidence import (
    load_full_assets,
)
from schemas.evaluation.request import FULL_DATASET
from services.evaluation.base import EvaluationPackage, RegulationEvidence
from services.evaluation.pilot import load_pilot, verified_json


def assets() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    return load_full_assets(ROOT, MANIFEST_SHA256, verified_json)


def load_full() -> EvaluationPackage:
    manifest, registry, _ = assets()
    labels = {}
    for record in registry["records"]:
        if record["verification_status"] != "verified_attributed_archive":
            continue
        if record["completion_status"] != "completed" or record["regulation_minutes"] != (
            80 if record["edition"] == 1991 else 90
        ):
            raise ValueError("Incompatible outcome evidence")
        home, away = record["regulation_score"]
        if record["extra_time_played"] and home != away:
            raise ValueError("Extra time requires a tied regulation score")
        labels[record["match_key"]] = RegulationEvidence(
            day=date.fromisoformat(record["date"]),
            home=record["home"],
            away=record["away"],
            home_score=home,
            away_score=away,
            source=record["source_url"],
            source_hash=record["source_sha256"],
            regulation_minutes=record["regulation_minutes"],
            completion_status=record["completion_status"],
            provenance=record,
        )
    # Preserve priority of the two already-reviewed official report labels.
    for key, label in load_pilot().labels.items():
        if (labels[key].home_score, labels[key].away_score) != (label.home_score, label.away_score):
            raise ValueError("Official/archive outcome conflict")
        labels[key] = label
    return EvaluationPackage(
        dataset_id=FULL_DATASET,
        labels=labels,
        match_keys=tuple(r["match_key"] for r in registry["records"]),
        provenance={"manifest_sha256": MANIFEST_SHA256, **manifest},
    )
