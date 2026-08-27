from types import SimpleNamespace
import pytest

from bootstrap_core.download_plan import build_download_plan, require_preflight
from bootstrap_core.errors import DiskPreflightError
from bootstrap_core.requirements import ResolvedModel, Status


def test_plan_counts_only_missing_and_checks_disk(tmp_path, monkeypatch):
    models = [ResolvedModel("a","x","huggingface","m",Status.RESOLVED_MISSING,size_bytes=10),
              ResolvedModel("b","x","huggingface","m",Status.PRESENT,size_bytes=99)]
    analysis = SimpleNamespace(models=models, unresolved=[])
    monkeypatch.setattr("bootstrap_core.download_plan.shutil.disk_usage", lambda _: SimpleNamespace(free=20))
    plan = build_download_plan(analysis, tmp_path, margin_gb=0)
    assert (plan.payload_bytes, plan.required_bytes, plan.preflight_pass) == (10, 10, True)
    assert plan.as_dict()["payload_bytes"] == 10
    require_preflight(plan)


@pytest.mark.parametrize("unresolved,free,match", [([{"kind":"model"}], 100, "unresolved"), ([], 1, "Insufficient")])
def test_preflight_failures(tmp_path, monkeypatch, unresolved, free, match):
    analysis = SimpleNamespace(models=[SimpleNamespace(size_bytes=2, status=Status.RESOLVED_MISSING)], unresolved=unresolved)
    monkeypatch.setattr("bootstrap_core.download_plan.shutil.disk_usage", lambda _: SimpleNamespace(free=free))
    with pytest.raises(DiskPreflightError, match=match):
        require_preflight(build_download_plan(analysis, tmp_path, margin_gb=0))
