from types import SimpleNamespace
from pathlib import Path
import pytest

from bootstrap_core.service import BootstrapService
from bootstrap_core.requirements import Analysis, WorkflowInfo, ResolvedModel, Status


def analysis(tmp_path,status=Status.RESOLVED_MISSING):
    wf=tmp_path/"workflow.json"; wf.write_text("{}")
    info=WorkflowInfo(wf,wf.name,"hash",0,"api",{})
    model=ResolvedModel("m.bin","other","huggingface","models/other",status,repo="r",repo_path="m.bin",size_bytes=3)
    return Analysis(info,[model],[],[],3)


def test_production_guards(settings,tmp_path):
    service=BootstrapService(settings); a=analysis(tmp_path)
    with pytest.raises(ValueError,match="confirmation"): service.production(a)
    with pytest.raises(ValueError,match="safety test"): service.production(a,confirmed=True)


def test_production_simulated_full_flow(settings,tmp_path,monkeypatch):
    service=BootstrapService(settings); a=analysis(tmp_path); service.tested_hashes.add("hash")
    monkeypatch.setattr(service,"plan",lambda _:SimpleNamespace(disk_free=10,required_bytes=3,unresolved=[]))
    monkeypatch.setattr("bootstrap_core.service.require_preflight",lambda p:None)
    monkeypatch.setattr("bootstrap_core.service.diagnostics",lambda p:SimpleNamespace(gpu="GPU",vram_bytes=8*1024**3,cuda="12"))
    monkeypatch.setattr("bootstrap_core.service.install_comfy",lambda *a:"commit")
    monkeypatch.setattr("bootstrap_core.service.install_nodes",lambda *a:[])
    downloads=[]
    class Downloader:
        def __init__(self,*a,**k): pass
        def download(self,item): downloads.append(item.filename)
    monkeypatch.setattr("bootstrap_core.service.ModelDownloader",Downloader)
    monkeypatch.setattr("bootstrap_core.service.start_comfy",lambda *a:"process")
    result=service.production(a,confirmed=True,start_server=True)
    assert downloads==["m.bin"] and result["commit"]=="commit" and result["process"]=="process"
    assert Path(result["registered_workflow"]).read_text()=="{}"
    assert Path(result["lockfile"]).is_file()


def test_production_requires_gpu(settings,tmp_path,monkeypatch):
    service=BootstrapService(settings); a=analysis(tmp_path); service.tested_hashes.add("hash")
    monkeypatch.setattr(service,"plan",lambda _:SimpleNamespace(disk_free=10,required_bytes=3,unresolved=[]))
    monkeypatch.setattr("bootstrap_core.service.require_preflight",lambda p:None)
    monkeypatch.setattr("bootstrap_core.service.diagnostics",lambda p:SimpleNamespace(gpu=None,vram_bytes=0,cuda=None))
    with pytest.raises(ValueError,match="visible GPU"): service.production(a,confirmed=True)


def test_prepare_test_ui_guard_and_copy(settings,tmp_path,monkeypatch):
    service=BootstrapService(settings); a=analysis(tmp_path)
    with pytest.raises(ValueError,match="safety test"): service.prepare_test_ui(a)
    service.tested_hashes.add("hash"); monkeypatch.setattr("bootstrap_core.service.install_comfy",lambda *a:"c")
    result=service.prepare_test_ui(a)
    assert result["test_ui"] and Path(result["registered_workflow"]).is_file()
