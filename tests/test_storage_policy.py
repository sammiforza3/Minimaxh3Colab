from bootstrap_core.service import BootstrapService
from bootstrap_core.lockfile import build_lockfile
def test_drive_policy(settings,h3_workflow):
    lock=build_lockfile(BootstrapService(settings).analyze(h3_workflow)); assert lock["storage_policy"]["models_on_drive"] is False; assert lock["storage_policy"]["hf_cache_on_drive"] is False
