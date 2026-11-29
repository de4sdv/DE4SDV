from configparser import ConfigParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".github" / "workflows" / "ci.yml"
PYTEST_CONFIG = ROOT / "pytest.ini"


def test_required_ci_runs_complete_repository_test_suite() -> None:
    workflow = CI.read_text(encoding="utf-8")
    assert "python -m pytest tests -q" in workflow
    assert "python -m unittest discover -s tests" not in workflow
    assert "pytest tests/test_semantic_mcp.py" not in workflow


def _ci() -> dict:
    import yaml

    return yaml.safe_load(CI.read_text(encoding="utf-8"))


def test_ci_runs_for_pull_requests_and_pushes_to_main() -> None:
    triggers = _ci()[True]  # YAML 1.1: on -> True
    assert set(triggers) == {"pull_request", "push"}
    assert triggers["push"] == {"branches": ["main"]}


def test_a_newer_push_cancels_the_superseded_pull_request_run() -> None:
    """One pull request piled up four full runs of about 16 minutes (#353)."""
    concurrency = _ci()["concurrency"]
    # A pull request's runs share one group; a newer run cancels the older one.
    assert concurrency["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"
    assert concurrency["group"].startswith("ci-${{ github.event_name }}-")


def test_a_push_to_main_is_never_cancelled() -> None:
    # cancel-in-progress is false for a push, and a group that two pushes
    # shared would still cancel a queued run, so every push run has its own
    # group: its run id (a pull request has a number, a push has none).
    concurrency = _ci()["concurrency"]
    assert concurrency["group"] == (
        "ci-${{ github.event_name }}-${{ github.event.pull_request.number || github.run_id }}"
    )
    for name, job in _ci()["jobs"].items():
        assert "concurrency" not in job, name


def test_ci_runs_bench_unit_contract_suites() -> None:
    """Implementation benches are not in the root suite; CI must run them.

    The benches use same-named bare imports, so they run through the
    isolated per-bench runner instead of a single pytest invocation.
    """
    workflow = CI.read_text(encoding="utf-8")
    assert "python tools/run_bench_unit_tests.py" in workflow


def test_root_pytest_collection_is_scoped_to_project_tests() -> None:
    parser = ConfigParser()
    assert parser.read(PYTEST_CONFIG, encoding="utf-8") == [str(PYTEST_CONFIG)]
    pytest = parser["pytest"]
    assert pytest.get("testpaths", "").split() == ["tests"]
    assert "implementation" in pytest.get("norecursedirs", "").split()
    assert ".sysand" in pytest.get("norecursedirs", "").split()


def test_bench_runner_fails_closed_on_git_inventory_failure(tmp_path) -> None:
    """A failed git inventory must fail the bench runner, not pass vacuously."""
    import importlib.util
    import subprocess
    import sys
    from unittest import mock

    tool = ROOT / "tools" / "run_bench_unit_tests.py"
    spec = importlib.util.spec_from_file_location("run_bench_unit_tests", tool)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    failing = subprocess.CompletedProcess(
        ["git"], 128, "", "fatal: inventory failed"
    )
    with mock.patch.object(
        module.subprocess, "run", return_value=failing
    ), mock.patch.object(sys, "argv", ["run_bench_unit_tests.py"]):
        assert module.main() == 1


def test_checks_gate_requires_all_ci_jobs() -> None:
    """The required ``checks`` status context must fail closed on every parallel CI job."""
    jobs = _ci()["jobs"]
    gate = jobs["checks"]
    expected_needs = sorted(name for name in jobs if name != "checks")
    assert sorted(gate["needs"]) == expected_needs
    assert gate["if"] == "always()"
    verify_step = gate["steps"][0]
    for job_name in expected_needs:
        assert f"needs.{job_name}.result" in str(verify_step.get("env", {}))
    assert '!= "success"' in verify_step["run"]


def test_ci_bench_jobs_cover_every_suite_and_every_shard() -> None:
    """Splitting bench suites across parallel CI jobs must cover 100% of SUITES and shards."""
    import importlib.util
    import shlex

    tool = ROOT / "tools" / "run_bench_unit_tests.py"
    spec = importlib.util.spec_from_file_location("run_bench_unit_tests", tool)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    jobs = _ci()["jobs"]
    fast_cmd = next(
        step["run"]
        for step in jobs["benches-fast"]["steps"]
        if "run_bench_unit_tests.py" in step.get("run", "")
    )
    da_job = jobs["bench-driver-assistance"]
    da_cmd = next(
        step["run"]
        for step in da_job["steps"]
        if "run_bench_unit_tests.py" in step.get("run", "")
    )

    fast_tokens = shlex.split(fast_cmd)
    da_tokens = shlex.split(da_cmd)
    fast_excludes = [
        fast_tokens[i + 1]
        for i, tok in enumerate(fast_tokens)
        if tok == "--exclude"
    ]
    da_suites = [
        da_tokens[i + 1]
        for i, tok in enumerate(da_tokens)
        if tok == "--suite"
    ]
    fast_selected = {
        str(s["name"]) for s in module._select_suites(None, fast_excludes)
    }
    da_selected = {str(s["name"]) for s in module._select_suites(da_suites, None)}
    all_suites = {str(s["name"]) for s in module.SUITES}
    assert fast_selected | da_selected == all_suites
    assert fast_selected & da_selected == set()

    total_idx = da_tokens.index("--total-shards")
    total_shards = int(da_tokens[total_idx + 1])
    assert da_job["strategy"]["matrix"]["shard"] == list(range(1, total_shards + 1))


def test_bench_runner_rejects_unknown_suite_and_invalid_shards() -> None:
    import importlib.util
    import sys
    from unittest import mock

    import pytest

    tool = ROOT / "tools" / "run_bench_unit_tests.py"
    spec = importlib.util.spec_from_file_location("run_bench_unit_tests", tool)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    with pytest.raises(ValueError, match="Unknown bench suite"):
        module._select_suites(["nonexistent-bench"], None)
    with pytest.raises(ValueError, match="Unknown bench suite"):
        module._select_suites(None, ["nonexistent-bench"])

    for bad_args in (
        ["run_bench_unit_tests.py", "--shard", "1"],
        ["run_bench_unit_tests.py", "--shard", "0", "--total-shards", "4"],
        ["run_bench_unit_tests.py", "--shard", "5", "--total-shards", "4"],
        ["run_bench_unit_tests.py", "--jobs", "0"],
    ):
        with mock.patch.object(sys, "argv", bad_args), pytest.raises(SystemExit) as exc:
            module.main()
        assert exc.value.code == 2


def test_pytest_shard_partitions_items_without_overlap_or_omission() -> None:
    import pytest

    from tools._pytest_shard import select_shard

    items = [f"test_{i}" for i in range(37)]
    seen: list[str] = []
    for shard in range(1, 7):
        selected, deselected = select_shard(items, shard, 6)
        assert len(selected) + len(deselected) == len(items)
        assert set(selected) & set(deselected) == set()
        seen.extend(selected)
    assert sorted(seen) == sorted(items)
    assert len(seen) == len(items)

    with pytest.raises(ValueError):
        select_shard(items, 0, 6)
    with pytest.raises(ValueError):
        select_shard(items, 7, 6)


def test_privileged_syside_validation_cancels_superseded_pr_runs_not_main() -> None:
    import yaml

    wf = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "privileged-syside-validation.yml").read_text(
            encoding="utf-8"
        )
    )
    concurrency = wf["concurrency"]
    assert concurrency["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"
    assert concurrency["group"] == (
        "privileged-syside-validation-${{ github.event_name }}-${{ github.event.pull_request.number || github.run_id }}"
    )
    for name, job in wf["jobs"].items():
        assert "concurrency" not in job, name
