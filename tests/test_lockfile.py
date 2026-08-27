import json
from bootstrap_core.service import BootstrapService
from bootstrap_core.lockfile import build_lockfile,save_lockfile,load_lockfile
def test_lockfile_no_secret(settings,h3_workflow,tmp_path):
    a=BootstrapService(settings).analyze(h3_workflow); data=build_lockfile(a); p=save_lockfile(data,tmp_path/"lock.json"); text=p.read_text(); assert "hf_TEST_DO_NOT_LEAK" not in text; assert load_lockfile(p)["schema_version"]==1
