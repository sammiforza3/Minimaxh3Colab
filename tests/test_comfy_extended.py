from types import SimpleNamespace
import subprocess
import pytest

from bootstrap_core import comfy
from bootstrap_core.errors import BootstrapError


class FakeProcess:
    def __init__(self, lines=(), code=0): self.stdout=iter(lines); self.code=code; self.pid=123; self.returncode=code
    def wait(self): return self.code
    def poll(self): return self.code


def test_run_streams_and_failure(monkeypatch):
    events=[]; monkeypatch.setattr(comfy.subprocess,"Popen",lambda *a,**k:FakeProcess(["one\n"],0))
    comfy.run(["tool","arg"],progress=events.append)
    assert any("one" in x for x in events)
    monkeypatch.setattr(comfy.subprocess,"Popen",lambda *a,**k:FakeProcess([],7))
    with pytest.raises(subprocess.CalledProcessError): comfy.run(["bad"],progress=events.append)


def test_install_comfy_clone_and_revision(tmp_path,monkeypatch):
    calls=[]; monkeypatch.setattr(comfy,"run",lambda args,cwd=None,env=None,progress=None:calls.append((args,cwd)))
    monkeypatch.setattr(comfy.subprocess,"check_output",lambda *a,**k:"deadbeef\n")
    assert comfy.install_comfy(tmp_path/"Comfy",ref="v1") == "deadbeef"
    assert calls[0][0][:2]==["git","clone"] and any("fetch" in c[0] for c in calls)


def test_install_nodes_rejects_untrusted_and_installs_requirements(tmp_path,monkeypatch):
    bad=SimpleNamespace(repo="https://evil.test/x",package_name="x",commit=None)
    with pytest.raises(BootstrapError,match="non-trusted"): comfy.install_nodes(tmp_path,[bad])
    target=tmp_path/"custom_nodes"/"pkg"; (target/".git").mkdir(parents=True); (target/"requirements.txt").write_text("x")
    calls=[]; monkeypatch.setattr(comfy,"run",lambda *a,**k:calls.append(a[0]))
    node=SimpleNamespace(repo="https://github.com/a/b",package_name="pkg",commit="abc")
    assert comfy.install_nodes(tmp_path,[node])==["pkg"]
    assert any("fetch" in c for c in calls) and any("pip" in c for c in calls)


def test_start_comfy_reuses_port(tmp_path,monkeypatch):
    monkeypatch.setattr(comfy,"port_open",lambda p:True)
    assert comfy.start_comfy(tmp_path,progress=lambda x:None) is None


def test_start_comfy_early_failure_includes_log(tmp_path,monkeypatch):
    monkeypatch.setattr(comfy,"port_open",lambda p:False)
    monkeypatch.setattr(comfy.subprocess,"Popen",lambda *a,**k:FakeProcess([],2))
    log=tmp_path/"server.log"
    with pytest.raises(BootstrapError): comfy.start_comfy(tmp_path,log_path=log,progress=lambda x:None)
