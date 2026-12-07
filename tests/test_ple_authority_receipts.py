"""The committed receipts of the PLEML feature models (ADR 0022).

The receipts and their compressed elements are written by the entry point of
the S2 evaluator from the bundle of a licensed authority run; the owner said
yes to committing them on 2026-10-19. These checks read the committed files
only: the layout, the digests of the elements and of every source the
receipts bind, the recorded serialization, and the reviewed verdicts of the
member configurations, the invalid fixture and the probes. The offline replay
re-runs the evaluator on the committed elements, after the pinned PLEML
package is synced and byte-checked. Nothing here is serializer output, a
licensed run or a qualification.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from de4sdv.semantic import pleml_receipts
from scripts import run_ple_authority as runner

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = ROOT / runner.RECEIPTS_DIR
ELEMENTS = f"{runner.RECEIPTS_NAME}.elements.json.xz"
#: One receipt per connected feature-model family, named by its top-level feature model's file stem.
FEATURE_MODELS = {Path(path).stem + ".receipt.json": path for path in runner.RECEIPT_FEATURE_MODELS}
DERIVATION = "D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER"
#: The reviewed outcome, per configuration: valid, admitted alternative (None: not admitted),
#: derived adapter and violated constraints.
VERDICTS = {
    "sdv_product_line.receipt.json": {
        "aebsAutowareLinuxLidarCamera": (True, "standalone", "none", []),
        "middlewareAutowareAAOSSDVReference": (True, "aaosIntegrated", "autowareToAAOSSDV", []),
        # Admitted since the scope revision of ADR 0023 (decision 8): the S-CORE-integrated member.
        "middlewareAutowareSCOREReference": (True, "scoreIntegrated", "autowareToSCORE", []),
        "closedLoopDrivingAutoE2ESCOREReference": (True, None, "autoE2EToSCORE", []),
        "driverAssistanceVisionPilotSCOREReference": (True, None, "visionPilotToSCORE", []),
        "apolloQNXQVMVariant": (True, None, "apolloToSCORE", []),
        "invalidSCOREAndroidVariant": (False, None, None, ["C001", "C011"]),
    },
    "engineering_execution_environments.receipt.json": {
        "incAEBS009AJetsonExecutionEnvironment": (True, None, None, []),
        "appleSiliconMacOSCandidate": (True, None, None, []),
    },
    "vehicle_execution_environments.receipt.json": {
        "nxpZephyrVehicleTargetCandidate": (True, None, None, []),
    },
}
#: The reviewed outcome of each probe of step S4: valid, admitted alternative (None: not admitted),
#: derived adapter and the classes of its reasons. Until S7 the parity check compared each with the
#: configurator's verdict on the same selection; these are the verdicts it confirmed. INC-MW-011 phase 9
#: changed three of them after S7, so no parity check saw the new ones; its licensed receipt records them:
#: the guest groups add bound reasons to bothIntegrationModesProbe and noIntegrationModeProbe, C011 rejects
#: Autoware without Linux in noIntegrationModeProbe, and mixedDerivedSetProbe mixes no middleware with an
#: AAOS SDV guest, so it derives no adapter. Since ADR 0026 vehicleTargetAEBSOffProbe selects the HMI display,
#: common content of every member, and stays admitted.
PROBE_VERDICTS = {
    "adaptiveCruiseControlProbe": (True, None, "none", []),
    "apolloAndroidSDVPairProbe": (False, None, None, ["pair-exclusion"]),
    "apolloAUTOSARAdaptivePairProbe": (False, None, None, ["pair-exclusion"]),
    "apolloNoMiddlewarePairProbe": (True, None, "none", []),
    "autosarAdaptiveACRNProbe": (True, None, "autowareToAUTOSAR", []),
    "bothIntegrationModesProbe": (False, None, None, ["upper-bound"] * 5),
    "cameraOnlySensingProbe": (True, None, "none", []),
    "handPickedAdapterProbe": (False, None, None, ["derived-variant-not-selectable"]),
    "lidarOnlySensingProbe": (True, None, "none", []),
    "mixedDerivedSetProbe": (True, None, "none", []),
    "noIntegrationModeProbe": (False, None, None, ["constraint", *["lower-bound"] * 5]),
    "openpilotAndroidSDVPairProbe": (False, None, None, ["pair-exclusion"]),
    "openpilotAUTOSARAdaptivePairProbe": (False, None, None, ["pair-exclusion"]),
    "openpilotEclipseSCOREPairProbe": (True, None, "openpilotToSCORE", []),
    "openpilotNoMiddlewareProbe": (True, None, "none", []),
    "radarOnlySensingProbe": (True, None, "none", []),
    "vehicleTargetAEBSOffProbe": (True, "standalone", "none", []),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _receipts() -> dict[str, dict]:
    return {path.name: json.loads(path.read_text(encoding="utf-8")) for path in sorted(RECEIPTS.glob("*.receipt.json"))}


def test_the_receipts_directory_holds_one_receipt_per_feature_model_and_the_elements() -> None:
    assert sorted(path.name for path in RECEIPTS.iterdir()) == sorted([*FEATURE_MODELS, ELEMENTS])
    for name, receipt in _receipts().items():
        assert receipt["schema"] == "de4sdv.pleml-configuration-receipt/v2"
        assert "shadow" not in receipt, "the YAML shadow retired at S7"
        assert receipt["qualified"] is False and receipt["native_expression_executed"] is False
        assert receipt["elements"]["path"] == ELEMENTS
        assert receipt["elements"]["sha256"] == _sha256(RECEIPTS / ELEMENTS), name
        # Each receipt covers its own feature model, composed sub-trees, and configurations of its tree.
        assert FEATURE_MODELS[name] in receipt["model_sources"], name
        assert set(receipt["model_sources"]) <= set(runner.AUTHORITY_SOURCES) | set(runner.FIXTURES)
    sdv = _receipts()["sdv_product_line.receipt.json"]
    assert set(runner.SUB_TREE_MODELS) <= set(sdv["model_sources"])
    assert sorted(sdv["evaluation"]["feature_models"][0]["sub_tree_sources"]) == sorted(runner.SUB_TREE_MODELS)


def test_the_receipts_together_cover_every_pleml_file_once() -> None:
    covered = [source for receipt in _receipts().values() for source in receipt["model_sources"]]
    assert sorted(covered) == sorted([*runner.AUTHORITY_SOURCES, *runner.FIXTURES])


def test_the_receipts_bind_the_documents_of_this_tree_by_digest() -> None:
    """A receipt names every document of its bundle by digest; each is this tree's file.

    The library is the installed pinned package, which the public CI syncs
    before the suite; elsewhere it may be absent.
    """
    required_paths = [
        runner.LIBRARY["label"],
        *runner.AUTHORITY_SOURCES,
        *runner.FIXTURES,
        *runner.REFERENCED_SOURCES,
    ]
    available_shared = set(runner.shared_asset_sources())
    payload = pleml_receipts.read_elements(RECEIPTS / ELEMENTS)
    committed_docs: dict[str, list[dict]] = {}
    for elem in payload["elements"]:
        source_path = payload["element_sources"][elem["@id"]]
        committed_docs.setdefault(source_path, []).append(elem)
    expected_shared = list(runner.referenced_shared_asset_sources(committed_docs))
    for name, receipt in _receipts().items():
        paths = [source["path"] for source in receipt["sources"]]
        assert len(paths) == len(set(paths)), name
        assert set(required_paths) <= set(paths), name
        extra_paths = set(paths) - set(required_paths)
        assert extra_paths <= available_shared, (name, sorted(extra_paths - available_shared))
        assert sorted(extra_paths) == expected_shared, name
        var_digests = receipt.get("variability_digests") or {}
        scope_path = (receipt.get("evaluation") or {}).get("admission_authority")
        for source in receipt["sources"]:
            path = ROOT / source["path"]
            if source["path"] == runner.LIBRARY["label"]:
                assert source["sha256"] == runner.LIBRARY["sha256"], name
                if not path.is_file():
                    continue
            if source["path"] in var_digests and pleml_receipts.is_variability_digested_source(
                source, library_source=runner.LIBRARY["label"],
                kernel_source="textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml",
                scope_source=scope_path,
            ):
                assert pleml_receipts.variability_sha256(path.read_bytes()) == var_digests[source["path"]], (
                    f"{source['path']} variability structure changed after the receipt {name}"
                )
            else:
                assert _sha256(path) == source["sha256"], f"{source['path']} changed after the receipt {name}"


def test_the_receipts_record_one_licensed_serialization_and_its_provenance_apart() -> None:
    """The serializer travels with the elements; the run's provenance sits beside them, in the receipt,
    so the same serialization on another commit gives the same elements file."""
    receipts = list(_receipts().values())
    assert all(receipt["serializer"] == {"name": "syside", "version": runner.SERIALIZER_VERSION,
                                         "options": "production export"} for receipt in receipts)
    provenance = [receipt["provenance"] for receipt in receipts]
    assert all(item == provenance[0] for item in provenance)
    assert set(provenance[0]) == {"executor_revision", "bundle_git_commit"}
    assert re.fullmatch(r"[0-9a-f]{40}", provenance[0]["executor_revision"])
    assert provenance[0]["bundle_git_commit"] == provenance[0]["executor_revision"]


def test_the_receipts_bind_the_pinned_pleml_release() -> None:
    """Every receipt binds the release the production lock pins; a re-pin makes them stale."""
    from de4sdv.semantic import pleml_package

    pinned = {"package": pleml_package.PACKAGE, "version": pleml_package.RELEASE.version,
              "tag_commit": pleml_package.RELEASE.tag_commit, "path": pleml_package.LIBRARY_PATH.as_posix(),
              "sha256": pleml_package.RELEASE.library.sha256}
    assert all(receipt["library"] == pinned for receipt in _receipts().values())
    assert pinned["path"] == runner.LIBRARY["label"] and pinned["sha256"] == runner.LIBRARY["sha256"]


def _outcome(configuration: dict) -> tuple:
    admission = configuration["admission"]
    adapters = [item["variant"] for item in configuration["derived_variants"]
                if item.get("derivation") == DERIVATION]
    return (configuration["valid"], admission["alternative"] if admission["admitted"] else None,
            adapters[0] if adapters else None)


def test_the_receipts_hold_the_reviewed_verdicts() -> None:
    """The member configurations, the invalid fixture and every probe of step S4 keep their verdicts."""
    receipts = _receipts()
    assert set(receipts) == set(VERDICTS)
    probes = set(runner.PARITY_PROBES)
    found_probes = {}
    for name, expected in VERDICTS.items():
        [model] = receipts[name]["evaluation"]["feature_models"]
        assert model["integrity_errors"] == [], name
        found = {}
        for configuration in model["configurations"]:
            if configuration["source"] in probes:
                probes.discard(configuration["source"])
                found_probes[configuration["configuration"]] = (
                    *_outcome(configuration), sorted(reason["class"] for reason in configuration["reasons"]))
                continue
            constraints = sorted(reason["constraint"] for reason in configuration["reasons"]
                                 if reason["class"] == "constraint")
            found[configuration["configuration"]] = (*_outcome(configuration), constraints)
        assert found == expected, name
    assert probes == set(), f"probes without a receipt entry: {sorted(probes)}"
    assert found_probes == PROBE_VERDICTS


def test_the_committed_receipts_replay_offline() -> None:
    """The unlicensed check: the evaluator reproduces the evaluation of every receipt from the committed
    elements byte for byte, against this tree's sources and the pinned library.

    The pinned package is synced and byte-checked first: the replay reads the installed library.
    """
    from de4sdv.semantic import pleml_package, pleml_receipts

    try:
        pleml_package.verify_installed(ROOT)
    except pleml_package.PackageError as exc:
        pytest.fail(f"sync the pinned PLEML package before the replay "
                    f"(sysand sync in {pleml_package.PROJECT.as_posix()}): {exc}")
    assert len(list(RECEIPTS.glob("*.receipt.json"))) == len(FEATURE_MODELS)
    assert pleml_receipts.replay_committed(RECEIPTS, ROOT) == []


def test_the_public_ci_replays_the_committed_receipts_after_the_byte_check() -> None:
    """The required ``checks`` gate runs the repository-gates job, which replays every committed
    receipt, unlicensed, after the pinned package is byte-checked: the replay reads the installed
    library."""
    import yaml

    jobs = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]
    assert "repo-gates" in jobs["checks"]["needs"]
    steps = jobs["repo-gates"]["steps"]
    runs = [step.get("run", "") for step in steps]
    [replay] = [index for index, run in enumerate(runs) if "run_pleml_configuration_evaluation.py replay" in run]
    [package] = [index for index, run in enumerate(runs) if "scripts/check_pleml_package.py" in run]
    assert package < replay
    assert runs[replay].split() == ["python", "scripts/run_pleml_configuration_evaluation.py", "replay",
                                    f"{runner.RECEIPTS_DIR}/*.receipt.json"]
    assert "env" not in steps[replay], "the replay needs no licence and no secret"
    assert not any("check_pleml_parity" in run for run in runs), "the parity check retired at S7"
