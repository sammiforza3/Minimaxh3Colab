from bootstrap_core.service import BootstrapService

def test_prepare_test_ui_never_downloads_models(settings,h3_workflow,monkeypatch):
    service=BootstrapService(settings); analysis=service.analyze(h3_workflow); service.tested_hashes.add(analysis.workflow.sha256)
    monkeypatch.setattr("bootstrap_core.service.install_comfy",lambda *args,**kwargs:"test-commit")
    result=service.prepare_test_ui(analysis)
    assert result["test_ui"] is True
    assert result["commit"]=="test-commit"
    assert result["lockfile"] is None
    assert (settings.comfy_dir/"user"/"default"/"workflows"/analysis.workflow.filename).is_file()
    assert not settings.hf_cache.exists()
