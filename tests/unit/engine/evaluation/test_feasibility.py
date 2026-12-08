"""Reconstruction, inventory, immutable source, and isolation checks."""

import ast
import hashlib
import json

from engine.evaluation.feasibility import PACKAGE, ROOT, build
from engine.ratings.special import SPEC, digest


def test_full_inventory_and_deterministic_reconstruction():
    actual = build()
    assert actual == json.loads((PACKAGE / "coverage.json").read_text())
    assert actual["total_cases"] == 348
    assert {r["edition"]: r["matches"] for r in actual["editions"]} == {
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
    assert sum(c["original_odf_complete"] for c in actual["cases"]) == 320
    assert sum(c["recovered_odf_complete"] for c in actual["cases"]) == 340
    assert len({c["match_key"] for c in actual["cases"]}) == 348
    for case in actual["cases"]:
        assert case["cutoff"] < case["date"]
        assert len(case["participants"]) == 2
        for participant in case["participants"]:
            for field in ["star", "clutch"]:
                estimate = participant[field]
                assert estimate["value"] is None and estimate["kind"] == "missing_evidence"
                assert estimate["production_eligible"] is False
    assert actual["approved_recovery_additional_special_observations"] == 0


def test_frozen_artifacts_and_source_inventory():
    manifest = json.loads((PACKAGE / "manifest.json").read_text())
    assert manifest["method_hash"] == digest(SPEC)
    assert json.loads((PACKAGE / "specification.json").read_text()) == SPEC
    for name, expected in manifest["files"].items():
        assert hashlib.sha256((PACKAGE / name).read_bytes()).hexdigest() == expected
    sources = json.loads((PACKAGE / "sources.json").read_text())["sources"]
    assert all(s.get("url") and s["rights"] and s["publication_timing"] for s in sources)
    for source in sources:
        if source["id"].startswith("rsssf-"):
            assert source["available_years"] == [int(source["id"].split("-")[1])]
    assert {
        year
        for s in sources
        if isinstance(s["available_years"], list)
        for year in s["available_years"]
    } >= {1991, 1995, 1999, 2003, 2007, 2011, 2015, 2019, 2023}


EXPERIMENTAL_MODULES = {
    "engine.evaluation.duration_audit",
    "engine.evaluation.feasibility",
    "engine.evaluation.validation",
    "engine.models.three_input",
    "engine.ratings.special",
}


def import_graph():
    paths = {
        ".".join(path.relative_to(ROOT / "src").with_suffix("").parts).removesuffix(
            ".__init__"
        ): path
        for path in (ROOT / "src").rglob("*.py")
    }
    graph = {name: set() for name in paths}
    eager = {name: set() for name in paths}
    for name, path in paths.items():
        tree = ast.parse(path.read_text())

        def visit(node, deferred=False, owner=name):
            deferred = deferred or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports = [
                    alias.name if isinstance(node, ast.Import) else f"{node.module}.{alias.name}"
                    for alias in node.names
                ]
                for imported in imports:
                    assert imported != "research" and not imported.startswith("research.")
                    target = imported if imported in paths else imported.rsplit(".", 1)[0]
                    if target in paths:
                        graph[owner].add(target)
                        if not deferred:
                            eager[owner].add(target)
            for child in ast.iter_child_nodes(node):
                visit(child, deferred)

        visit(tree)
    return graph, eager


def reachable(graph, start):
    found = set()
    pending = list(graph[start])
    while pending:
        node = pending.pop()
        if node not in found:
            found.add(node)
            pending.extend(graph[node])
    return found


def test_no_production_research_imports():
    graph, _ = import_graph()
    assert EXPERIMENTAL_MODULES <= graph.keys()
    assert not (ROOT / "src/research").exists()
    for module in graph.keys() - EXPERIMENTAL_MODULES:
        assert not reachable(graph, module) & EXPERIMENTAL_MODULES, module


def test_engine_dependency_direction_and_import_cycles():
    graph, eager = import_graph()
    legacy_service_cycle = {
        "services.evaluation.base",
        "services.evaluation.full",
        "services.evaluation.pilot",
    }
    for module in graph:
        assert module not in reachable(eager, module), module
        if module.startswith("engine."):
            assert not any(
                target.startswith(("services.", "routers.", "infra.repositories."))
                for target in reachable(graph, module)
            ), module
        for target in reachable(graph, module):
            if module in reachable(graph, target):
                assert {module, target} <= legacy_service_cycle


def test_isolation_detects_transitive_experimental_dependencies():
    experimental = "engine.models.three_input"
    graph = {"runtime": {"adapter"}, "adapter": {experimental}, experimental: set()}
    assert reachable(graph, "runtime") & EXPERIMENTAL_MODULES == {experimental}
    graph["adapter"] = set()
    assert not reachable(graph, "runtime") & EXPERIMENTAL_MODULES
