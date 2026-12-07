"""Offline source, generated-artifact, evidence, dataset and publication gates."""
from __future__ import annotations

import json
from pathlib import Path

import benchmark_api
import benchmark_data
import check_publication
import check_third_party
import evaluation
import research_registry


def validate(root: Path, *, sources: dict[str, bytes] | None = None,
             include_history: bool = True, private_literals: tuple[str, ...] = ()) -> dict:
    # Local import keeps release.prepare -> gates -> release free of import-time work.
    import release

    files = dict(sources if sources is not None else release.collect_project(root))
    release.verify_build(root, files)
    # The release collector filters unsupported extensions and private/cache
    # directories. Check the physical reference inventory before that filtered
    # view can hide an unlisted or executable third-party file.
    physical_third_party = check_third_party.validate(root)
    if not physical_third_party["ok"]:
        raise ValueError("Third-party physical source gate failed: " + "; ".join(physical_third_party["errors"]))
    third_party = check_third_party.validate(root, sources=files)
    if not third_party["ok"]:
        raise ValueError("Third-party source gate failed: " + "; ".join(third_party["errors"]))
    registry = research_registry.validate(root, check_generated=True)
    if not registry["ok"]:
        raise ValueError("Research gate failed: " + "; ".join(registry["errors"]))
    evaluation_kit = evaluation.validate_kit(root)
    store = root / "benchmarks"
    benchmark_data.check_inventory(store)
    benchmark_data.check_inventory(store / "fixtures")
    contract = benchmark_api.validate_openapi(store, root / "api/openapi.yaml")
    fixtures = benchmark_api.validate_openapi(store / "fixtures", root / "api/openapi.yaml")
    policy = json.loads((root / "tools/publication-policy.json").read_text(encoding="utf-8"))
    if set(policy) != {"schemaVersion", "reviewedOn", "reviewedSyntheticTests"} or policy["schemaVersion"] != 1:
        raise ValueError("Unsupported publication policy")
    scan = check_publication.scan_project(root, sources=files, include_history=include_history,
                                         private_literals=private_literals,
                                         exceptions=tuple(policy["reviewedSyntheticTests"]))
    if not scan["ok"]:
        raise ValueError("Publication gate failed: " + "; ".join(
            f"{finding['path']}: {finding['code']}" for finding in scan["findings"]))
    return {"ok": True, "generatedArtifacts": "exact", "research": registry,
            "thirdPartyReferences": third_party,
            "evaluationKit": evaluation_kit,
            "publicDataset": {"snapshots": len(benchmark_data.snapshots(store)), "contract": contract},
            "syntheticDataset": {"snapshots": len(benchmark_data.snapshots(store / 'fixtures')), "contract": fixtures},
            "verifiedPriorVersions": scan.get("verifiedReleaseVersions", []), "publication": scan}
