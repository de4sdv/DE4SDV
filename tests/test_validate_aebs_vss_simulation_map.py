"""Tests for the AEBS VSS-to-simulation realization map."""

import re
import unittest
from pathlib import Path

import yaml

from scripts import validate_aebs_vss_simulation_map as validator
from tests.sysml_shapes import braced_body, verification_code

ROOT = Path(__file__).resolve().parents[1]
PILOTS = ROOT / "methodologies/sysmod-sysmlv2/pilots"
REALIZATION = PILOTS / "aebs-simulation-deployment/vss-simulation-realization.yaml"
NATIVE = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad/aebs_physical_software_realization.sysml"


def _native_traces(source: str):
    """Project live dependencies into the validator's three-column input, preserving duplicates."""
    code = " ".join(verification_code(source).split())
    catalog = braced_body(code, "item def AEBSSignalCandidates ")
    signals = re.findall(r"\battribute (\w+) : [\w:]+::(Vehicle_\w+);", catalog)
    assert len(signals) == len(dict(signals)) == 17
    paths = {name: signal.replace("_", ".") for name, signal in signals}
    for candidate, item, field in re.findall(
        r"\bdependency \w+ from AEBSSignalCandidates::(\w+) "
        r"to DE4SDV_AEBSFunctionalArchitecture::(\w+)::(\w+);", code,
    ):
        yield {"item": item, "attribute": field, "vss_path": paths[candidate]}


def _signal(name: str, path: str) -> str:
    """One signal as the VSS libraries declare it."""
    return (
        f"  attribute def {name} :> Boolean;\n"
        f"  @VssSignalMetadata about {name} {{\n"
        f'    path = "{path}";\n'
        '    kind = "sensor";\n'
        "  }\n"
    )


class TestAebsVssSimulationMap(unittest.TestCase):
    def test_repository_map_matches_native_candidate_dependencies(self):
        realization = yaml.safe_load(REALIZATION.read_text(encoding="utf-8"))
        functional = {"signal_classification": _native_traces(NATIVE.read_text(encoding="utf-8"))}
        self.assertEqual(validator.validate_mapping(functional, realization), [])

    def test_map_rejects_lost_duplicated_or_redirected_native_traces(self):
        native = NATIVE.read_text(encoding="utf-8")
        realization = yaml.safe_load(REALIZATION.read_text(encoding="utf-8"))
        [trace] = re.findall(r"dependency \w+\s+from AEBSSignalCandidates::vehicleSpeed\s+to [\w:]+;", native)
        original = "VehicleMotionState.vehicleSpeed -> Vehicle.Speed"
        for change, errors in (
            ("", [f"extra mapping: {original}"]),
            (trace + "\n" + trace, [f"duplicate functional trace: {original} (2 occurrences)"]),
            (trace.replace("VehicleMotionState", "ForwardTargetState"),
             ["missing mapping: ForwardTargetState.vehicleSpeed -> Vehicle.Speed", f"extra mapping: {original}"]),
        ):
            with self.subTest(change=change):
                modified = native.replace(trace, f"/* {trace} */\n{change}")
                functional = {"signal_classification": _native_traces(modified)}
                self.assertEqual(validator.validate_mapping(functional, realization), errors)

    def test_map_rejects_swapping_two_valid_signal_candidates(self):
        native = NATIVE.read_text(encoding="utf-8")
        first = "AEBSSignalCandidates::vehicleSpeed"
        second = "AEBSSignalCandidates::longitudinalAcceleration"
        self.assertEqual((native.count(first), native.count(second)), (1, 1))
        swapped = native.replace(first, "__swap__").replace(second, first).replace("__swap__", second)
        realization = yaml.safe_load(REALIZATION.read_text(encoding="utf-8"))
        functional = {"signal_classification": _native_traces(swapped)}
        self.assertEqual(validator.validate_mapping(functional, realization), [
            "missing mapping: VehicleMotionState.longitudinalAcceleration -> Vehicle.Speed",
            "missing mapping: VehicleMotionState.vehicleSpeed -> Vehicle.Acceleration.Longitudinal",
            "extra mapping: VehicleMotionState.longitudinalAcceleration -> Vehicle.Acceleration.Longitudinal",
            "extra mapping: VehicleMotionState.vehicleSpeed -> Vehicle.Speed",
        ])

    def test_accepts_exact_functional_catalog_coverage(self):
        functional = {
            "signal_classification": [
                {
                    "item": "VehicleMotionState",
                    "attribute": "vehicleSpeed",
                    "vss_path": "Vehicle.Speed",
                }
            ]
        }
        realization = {
            "mapping_policy": {"mapping_kinds": {"unit_transform": "conversion"}},
            "mappings": [
                {
                    "id": "VSS-SIM-AEBS-001",
                    "functional_item": "VehicleMotionState",
                    "functional_attribute": "vehicleSpeed",
                    "vss_path": "Vehicle.Speed",
                    "mapping_kind": "unit_transform",
                }
            ],
        }

        self.assertEqual(validator.validate_mapping(functional, realization), [])

    def test_reports_missing_functional_trace(self):
        functional = {
            "signal_classification": [
                {
                    "item": "VehicleMotionState",
                    "attribute": "vehicleSpeed",
                    "vss_path": "Vehicle.Speed",
                }
            ]
        }
        realization = {
            "mapping_policy": {"mapping_kinds": {"unit_transform": "conversion"}},
            "mappings": [],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["missing mapping: VehicleMotionState.vehicleSpeed -> Vehicle.Speed"],
        )

    def test_reports_extra_realization_trace(self):
        functional = {"signal_classification": []}
        realization = {
            "mapping_policy": {"mapping_kinds": {"unit_transform": "conversion"}},
            "mappings": [
                {
                    "id": "VSS-SIM-AEBS-999",
                    "functional_item": "UnknownItem",
                    "functional_attribute": "unknownAttribute",
                    "vss_path": "Vehicle.Unknown",
                    "mapping_kind": "unit_transform",
                }
            ],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["extra mapping: UnknownItem.unknownAttribute -> Vehicle.Unknown"],
        )

    def test_reports_duplicate_mapping_id(self):
        functional = {
            "signal_classification": [
                {"item": "First", "attribute": "value", "vss_path": "Vehicle.First"},
                {"item": "Second", "attribute": "value", "vss_path": "Vehicle.Second"},
            ]
        }
        realization = {
            "mapping_policy": {"mapping_kinds": {"unrealized_gap": "gap"}},
            "mappings": [
                {"id": "DUPLICATE", "functional_item": "First", "functional_attribute": "value", "vss_path": "Vehicle.First", "mapping_kind": "unrealized_gap"},
                {"id": "DUPLICATE", "functional_item": "Second", "functional_attribute": "value", "vss_path": "Vehicle.Second", "mapping_kind": "unrealized_gap"},
            ],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["duplicate mapping id: DUPLICATE"],
        )

    def test_reports_duplicate_functional_trace_with_distinct_ids(self):
        functional = {
            "signal_classification": [
                {"item": "First", "attribute": "value", "vss_path": "Vehicle.First"}
            ]
        }
        realization = {
            "mapping_policy": {"mapping_kinds": {"unrealized_gap": "gap"}},
            "mappings": [
                {
                    "id": "ONE",
                    "functional_item": "First",
                    "functional_attribute": "value",
                    "vss_path": "Vehicle.First",
                    "mapping_kind": "unrealized_gap",
                },
                {
                    "id": "TWO",
                    "functional_item": "First",
                    "functional_attribute": "value",
                    "vss_path": "Vehicle.First",
                    "mapping_kind": "unrealized_gap",
                },
            ],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["duplicate mapping trace: First.value -> Vehicle.First (2 occurrences)"],
        )

    def test_reports_duplicate_functional_catalog_trace(self):
        duplicate = {"item": "First", "attribute": "value", "vss_path": "Vehicle.First"}
        functional = {"signal_classification": [duplicate, duplicate.copy()]}
        realization = {
            "mapping_policy": {"mapping_kinds": {"unrealized_gap": "gap"}},
            "mappings": [
                {
                    "id": "ONE",
                    "functional_item": "First",
                    "functional_attribute": "value",
                    "vss_path": "Vehicle.First",
                    "mapping_kind": "unrealized_gap",
                }
            ],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["duplicate functional trace: First.value -> Vehicle.First (2 occurrences)"],
        )

    def test_reports_undeclared_mapping_kind(self):
        functional = {
            "signal_classification": [
                {"item": "First", "attribute": "value", "vss_path": "Vehicle.First"}
            ]
        }
        realization = {
            "mapping_policy": {"mapping_kinds": {"unrealized_gap": "gap"}},
            "mappings": [
                {
                    "id": "VSS-SIM-AEBS-001",
                    "functional_item": "First",
                    "functional_attribute": "value",
                    "vss_path": "Vehicle.First",
                    "mapping_kind": "invented_kind",
                }
            ],
        }

        self.assertEqual(
            validator.validate_mapping(functional, realization),
            ["undeclared mapping kind: VSS-SIM-AEBS-001 -> invented_kind"],
        )


class TestAebsVssSimulationMapSources(unittest.TestCase):
    """The map against the two VSS libraries it names as its source baselines."""

    COMMIT = "a" * 40
    LIBRARY = (
        "/*\n"
        f" * Source: https://github.com/COVESA/vehicle_signal_specification/tree/{COMMIT}/spec\n"
        " */\n"
        "package COVESA_VSS {\n" + _signal("Vehicle_Speed", "Vehicle.Speed") + "}\n"
    )
    EXTENSIONS = "package DE4SDV_VSS_Extensions {\n" + _signal("Vehicle_Candidate", "Vehicle.Candidate") + "}\n"

    def _realization(self, commit=COMMIT, mappings=(("ONE", "covesa", "Vehicle.Speed"),)):
        return {
            "source_baselines": {"covesa_vss": {"commit": commit}},
            "mappings": [{"id": i, "vss_origin": origin, "vss_path": path} for i, origin, path in mappings],
        }

    def _repository(self):
        realization = yaml.safe_load(REALIZATION.read_text(encoding="utf-8"))
        baselines = realization["source_baselines"]
        library = (ROOT / baselines["covesa_vss"]["local_library"]).read_text(encoding="utf-8")
        extensions = (ROOT / baselines["de4sdv_vss_extensions"]["path"]).read_text(encoding="utf-8")
        return realization, library, extensions

    def test_repository_map_names_the_source_commit_of_its_library(self):
        realization, library, _ = self._repository()
        self.assertEqual(validator.validate_source_baseline(realization, library), [])

    def test_repository_map_uses_only_signals_its_libraries_declare(self):
        realization, library, extensions = self._repository()
        self.assertEqual(validator.validate_vss_paths(realization, library, extensions), [])

    def test_review_covers_only_extension_candidates_without_a_second_catalog(self):
        review = yaml.safe_load((PILOTS / "aebs-functional-interfaces.yaml").read_text(encoding="utf-8"))
        realization, _, _ = self._repository()
        extensions = {row["vss_path"] for row in realization["mappings"] if row["vss_origin"] == "de4sdv_candidate"}
        self.assertEqual(len(extensions), 7)
        proposals = review["upstreaming_proposals"]
        self.assertCountEqual([row["vss_path"] for row in proposals], extensions)
        for row in proposals:
            self.assertEqual(row["posture"], "extension_candidate_for_upstream")
            self.assertTrue(row["rationale"].strip())
            self.assertIn(row["review_priority"], {"high", "medium", "low"})
        retired = {"functional_boundary_ports", "internal_items_not_on_boundary", "signal_classification"}
        self.assertFalse(retired & review.keys())

    def test_accepts_the_source_commit_and_the_declared_signals(self):
        realization = self._realization(
            mappings=(("ONE", "covesa", "Vehicle.Speed"), ("TWO", "de4sdv_candidate", "Vehicle.Candidate"))
        )
        self.assertEqual(validator.validate_source_baseline(realization, self.LIBRARY), [])
        self.assertEqual(validator.validate_vss_paths(realization, self.LIBRARY, self.EXTENSIONS), [])

    def test_reports_a_commit_other_than_the_library_source_commit(self):
        other = "b" * 40
        self.assertEqual(
            validator.validate_source_baseline(self._realization(commit=other), self.LIBRARY),
            [f"covesa_vss commit {other} is not the library's source commit {self.COMMIT}"],
        )

    def test_reports_a_library_that_does_not_state_one_source_commit(self):
        source_line = f" * Source: https://github.com/COVESA/vehicle_signal_specification/tree/{self.COMMIT}/spec\n"
        libraries = {0: self.LIBRARY.replace(source_line, ""), 2: self.LIBRARY.replace(source_line, source_line * 2)}
        for count, library in libraries.items():
            with self.subTest(source_lines=count):
                self.assertEqual(library.count(source_line), count)
                self.assertEqual(
                    validator.validate_source_baseline(self._realization(), library),
                    [f"library states {count} source commits, expected 1"],
                )

    def test_reports_a_path_that_the_library_of_its_origin_does_not_declare(self):
        realization = self._realization(
            mappings=(
                ("GONE", "covesa", "Vehicle.Removed"),
                ("WRONG-ORIGIN", "covesa", "Vehicle.Candidate"),
                ("WRONG-ORIGIN-TOO", "de4sdv_candidate", "Vehicle.Speed"),
            )
        )
        self.assertEqual(
            validator.validate_vss_paths(realization, self.LIBRARY, self.EXTENSIONS),
            [
                "vss_path is not a signal of the covesa library: GONE -> Vehicle.Removed",
                "vss_path is not a signal of the covesa library: WRONG-ORIGIN -> Vehicle.Candidate",
                "vss_path is not a signal of the de4sdv_candidate library: WRONG-ORIGIN-TOO -> Vehicle.Speed",
            ],
        )

    def test_reports_an_origin_without_a_library(self):
        realization = self._realization(
            mappings=(("ONE", "elsewhere", "Vehicle.Speed"), ("TWO", None, "Vehicle.Speed"))
        )
        self.assertEqual(
            validator.validate_vss_paths(realization, self.LIBRARY, self.EXTENSIONS),
            ["unknown vss_origin: ONE -> elsewhere", "unknown vss_origin: TWO -> None"],
        )

    def test_a_signal_inside_a_comment_is_not_declared(self):
        library = self.LIBRARY.replace(
            _signal("Vehicle_Speed", "Vehicle.Speed"), "/*\n" + _signal("Vehicle_Speed", "Vehicle.Speed") + "*/\n"
        )
        self.assertNotEqual(library, self.LIBRARY)
        self.assertEqual(
            validator.validate_vss_paths(self._realization(), library, self.EXTENSIONS),
            ["vss_path is not a signal of the covesa library: ONE -> Vehicle.Speed"],
        )


if __name__ == "__main__":
    unittest.main()
