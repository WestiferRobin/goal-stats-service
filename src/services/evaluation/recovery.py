"""Service adapter for shared, content-pinned recovered evidence; no database writes."""

from typing import Any

from engine.evaluation.evidence import (
    RECOVERY_MANIFEST_SHA256 as MANIFEST_SHA256,
)
from engine.evaluation.evidence import (
    load_recovery_assets,
)
from engine.evaluation.recovery import ROOT as ROOT
from engine.evaluation.recovery import checked_json as checked_json
from engine.ratings import base as team_ratings


def assets(
    base: list[team_ratings.Result], expected_cutoffs: set[str]
) -> tuple[dict[str, Any], dict[str, Any], list[team_ratings.Result]]:
    return load_recovery_assets(base, expected_cutoffs, ROOT, MANIFEST_SHA256, checked_json)
