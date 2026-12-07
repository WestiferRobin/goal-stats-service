"""Pinned evidence loading and archive reconciliation; no services, database or eager I/O."""

import hashlib
import html
import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from engine.evaluation.recovery import (
    OVERLAY_SHA256,
    RECOVERY_ID,
    checked_json,
    load_overlay,
    merge_results,
)
from engine.evaluation.recovery import ROOT as RECOVERY_ROOT
from engine.ratings import base as team_ratings

EDITION_COUNTS = {
    1991: 26,
    1995: 26,
    1999: 32,
    2003: 32,
    2007: 32,
    2011: 32,
    2015: 52,
    2019: 52,
    2023: 64,
}
ALIASES = {"United States": "USA", "Republic of Ireland": "Ireland"}
MONTHS = dict(Jun=6, Jul=7, Aug=8, Sep=9, Oct=10, Nov=11)


def reconcile(raw: bytes, edition: int, catalog: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Require a unique date/team/orientation join and an exact final-score reconciliation."""
    text = html.unescape(re.sub("<[^>]+>", "", raw.decode("cp1252")))
    if "You are free to copy this document" not in text or "acknowledgement" not in text:
        raise ValueError("Archive reuse permission missing")
    stage = "group"
    output = {}
    for index, line in enumerate(text.splitlines(), 1):
        for heading, value in [
            ("Round of 16", "round_of_16"),
            ("Second Round", "round_of_16"),
            ("Quarterfinal", "quarterfinal"),
            ("Semifinal", "semifinal"),
            ("Third Place", "third_place"),
            ("Third place", "third_place"),
            ("Final", "final"),
        ]:
            if line.strip().startswith(heading) and not line.strip().startswith("Final Tournament"):
                stage = value
        match = re.match(
            r"\s*(\d{1,2}) (Jun|Jul|Aug|Sep|Oct|Nov)\s+(.+?)\s+(\d+)[–-](\d+)\s+(.+)", line
        )
        if not match:
            continue
        day, month, left, home, away, right = match.groups()
        match_date = f"{edition}-{MONTHS[month]:02d}-{int(day):02d}"
        identities = []
        for case in catalog:
            if case["match_date"] != match_date:
                continue
            for reverse in (False, True):
                h, a = (
                    (case["source_away_team"], case["source_home_team"])
                    if reverse
                    else (case["source_home_team"], case["source_away_team"])
                )
                if any(left.endswith(n) for n in (h, ALIASES.get(h, h))) and any(
                    right == n or right.startswith(n + " ") for n in (a, ALIASES.get(a, a))
                ):
                    identities.append((case, reverse))
        if len(identities) != 1:
            raise ValueError("Missing or ambiguous archive identity")
        case, reverse = identities[0]
        score = [int(away), int(home)] if reverse else [int(home), int(away)]
        if score != [case["home_score"], case["away_score"]]:
            raise ValueError("Archive/catalog score conflict")
        key = case["source_record_key"]
        if key in output:
            raise ValueError("Duplicate archive match")
        pen = re.search(r"(\d+)-(\d+) pen", right)
        shootout = (
            ([int(pen[2]), int(pen[1])] if reverse else [int(pen[1]), int(pen[2])]) if pen else None
        )
        output[key] = dict(
            stage=stage,
            archive_line=index,
            archive_fixture=line.strip(),
            archive_orientation_reversed=reverse,
            final_score=score,
            extra_time_played="aet" in right or "asdet" in right,
            golden_goal_rule="asdet" in right,
            shootout_score=shootout,
        )
    if len(output) != EDITION_COUNTS[edition]:
        raise ValueError("Incomplete edition archive")
    return output


def validate_inventory(records: list[dict[str, Any]]) -> None:
    if len(records) != 348 or len({r["match_key"] for r in records}) != 348:
        raise ValueError("Expected 348 unique matches")
    if Counter(r["edition"] for r in records) != EDITION_COUNTS:
        raise ValueError("Invalid edition inventory")


REVISION = "1855e313ae8bcd0330426e62c8e4cf15ce45077c"
FULL_DATASET = "womens-world-cup-full-v1"
FULL_ROOT = Path(__file__).resolve().parents[3] / "data/evaluation" / FULL_DATASET
FULL_MANIFEST_SHA256 = "47c947db3f117a14761930da3c0dcfa3b68b50e94b6e12904b9bf7ddc75a0a28"
RECOVERY_MANIFEST_SHA256 = "45593e9139180f48ec931846d6316f62dfc975386c28c58167c0e737f42ce31b"


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False
        ).encode()
    ).hexdigest()


def approved_source() -> list[team_ratings.Result]:
    root = Path(__file__).resolve().parents[3]
    locations = [
        root / "data/raw/martj42-womens-results" / REVISION / "results.csv",
        root / "data/bootstrap/results.csv",
    ]
    for path in locations:
        if path.is_file() and path.stat().st_size <= 5_000_000:
            return team_ratings.read_results(path.read_bytes())
    raise ValueError("Approved rating source unavailable")


def verified_json(path: Path, expected_hash: str) -> dict[str, Any]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError("Evaluation evidence checksum mismatch")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Expected an evidence object")
    return value


def load_full_assets(
    root: Path = FULL_ROOT,
    manifest_sha: str = FULL_MANIFEST_SHA256,
    read_json: Callable[[Path, str], dict[str, Any]] = verified_json,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    manifest = read_json(root / "manifest.json", manifest_sha)
    registry = read_json(root / "registry.json", manifest["registry_sha256"])
    ratings = read_json(root / "ratings.json", manifest["ratings_sha256"])
    rules = read_json(root / "rules.json", manifest["rules_sha256"])
    if (
        manifest["dataset_id"] != FULL_DATASET
        or manifest["expected_catalog_matches"] != 348
        or manifest["source_sha256"] != team_ratings.SOURCE_SHA
        or manifest["source_revision"] != REVISION
        or manifest["historical_availability_verified"] is not False
        or ratings["model"] != team_ratings.MODEL
        or ratings["source_sha256"] != team_ratings.SOURCE_SHA
        or manifest["rules"] != rules
    ):
        raise ValueError("Incompatible full evidence package")
    validate_inventory(registry["records"])
    for source in registry["sources"]:
        path = root / source["filename"]
        if (
            path.parent != root / "sources"
            or hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]
        ):
            raise ValueError("Archive checksum mismatch")
    for cutoff, population in ratings["populations"].items():
        if (
            population["cutoff"] != cutoff
            or population["latest_source_day"] > cutoff
            or digest(population["ratings"]) != population["population_hash"]
        ):
            raise ValueError("Historical population integrity mismatch")
    return manifest, registry, ratings


def load_recovery_assets(
    base: list[team_ratings.Result],
    expected_cutoffs: set[str],
    root: Path = RECOVERY_ROOT,
    manifest_sha: str = RECOVERY_MANIFEST_SHA256,
    read_json: Callable[[Path, str], dict[str, Any]] = checked_json,
) -> tuple[dict[str, Any], dict[str, Any], list[team_ratings.Result]]:
    manifest = read_json(root / "manifest.json", manifest_sha)
    ratings = read_json(root / "ratings.json", manifest["ratings_sha256"])
    rows = merge_results(base, load_overlay())
    if (
        manifest["package_id"] != RECOVERY_ID
        or manifest["original_manifest_sha256"] != FULL_MANIFEST_SHA256
        or manifest["overlay_sha256"] != OVERLAY_SHA256
        or manifest["original_source_sha256"] != team_ratings.SOURCE_SHA
        or manifest["historical_availability_verified"] is not False
        or manifest["model"] != team_ratings.MODEL
        or manifest["expected_cases"] != 348
        or manifest["expected_cutoffs"] != len(expected_cutoffs)
        or manifest["merged_source_hash"] != digest([r.__dict__ for r in rows])
        or ratings["model"] != team_ratings.MODEL
        or ratings["overlay_sha256"] != OVERLAY_SHA256
        or ratings["original_source_sha256"] != team_ratings.SOURCE_SHA
        or set(ratings["populations"]) != expected_cutoffs
    ):
        raise ValueError("Incompatible recovered evidence package")
    for key, population in ratings["populations"].items():
        earlier = [r for r in rows if r.day <= date.fromisoformat(key)]
        if (
            population["cutoff"] != key
            or population["latest_source_day"] != max(r.day for r in earlier).isoformat()
            or population["source_rows"] != len(earlier)
            or population["source_population_hash"] != digest([r.__dict__ for r in earlier])
            or population["population_hash"] != digest(population["ratings"])
            or population["recovery_package_id"] != RECOVERY_ID
            or population["overlay_sha256"] != OVERLAY_SHA256
        ):
            raise ValueError("Recovered reference population mismatch")
    return manifest, ratings, rows
