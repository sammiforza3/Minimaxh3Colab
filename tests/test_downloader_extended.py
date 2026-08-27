from types import SimpleNamespace
import sys
import pytest

from bootstrap_core.downloader import DownloadPolicy, ModelDownloader
from bootstrap_core.errors import AuthenticationError, DownloadError, LargeDownloadBlocked, NotFoundError


class HttpError(Exception):
    def __init__(self, status): self.response = SimpleNamespace(status_code=status)


def fake_hf(monkeypatch, metadata=None, download=None):
    module = SimpleNamespace(hf_hub_url=lambda r,p: f"{r}/{p}",
                             get_hf_file_metadata=metadata,
                             hf_hub_download=download)
    monkeypatch.setitem(sys.modules, "huggingface_hub", module)


@pytest.mark.parametrize("status,error", [(401,AuthenticationError),(403,AuthenticationError),(404,NotFoundError),(500,DownloadError)])
def test_metadata_error_mapping(tmp_path, monkeypatch, status, error):
    def fail(*a, **k): raise HttpError(status)
    fake_hf(monkeypatch, metadata=fail)
    with pytest.raises(error): ModelDownloader(tmp_path,tmp_path/"c",DownloadPolicy()).metadata("r","p")


def test_metadata_success_and_reuse(tmp_path, monkeypatch):
    events=[]
    fake_hf(monkeypatch, metadata=lambda *a,**k:SimpleNamespace(size=3,commit_hash="c",etag="e"))
    target=tmp_path/"models"/"x.bin"; target.parent.mkdir(); target.write_bytes(b"abc")
    result=ModelDownloader(tmp_path,tmp_path/"cache",DownloadPolicy(False,True),progress=events.append).download(
        {"filename":"x.bin","destination":"models","repo":"r","repo_path":"x.bin"})
    assert result[2] is True and result[0] == target
    assert any("Reusing" in x for x in events)


def test_production_permission_guard(tmp_path, monkeypatch):
    d=ModelDownloader(tmp_path,tmp_path/"c",DownloadPolicy(False,False,1))
    monkeypatch.setattr(d,"metadata",lambda *a:{"size_bytes":2*1024**2})
    with pytest.raises(LargeDownloadBlocked, match="permission"): d.download({"filename":"x","destination":"m","repo":"r","repo_path":"x"})


def test_download_moves_and_verifies_hash(tmp_path, monkeypatch):
    staged=tmp_path/"staged.bin"
    def download(**kwargs): staged.write_bytes(b"abc"); return str(staged)
    fake_hf(monkeypatch, download=download)
    d=ModelDownloader(tmp_path,tmp_path/"cache",DownloadPolicy(False,True))
    monkeypatch.setattr(d,"metadata",lambda *a:{"size_bytes":3})
    item={"filename":"x.bin","destination":"models","repo":"r","repo_path":"remote/x.bin",
          "sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}
    target,_,reused=d.download(item,verify_hash=True)
    assert target.read_bytes()==b"abc" and not reused
    target.unlink(); item["sha256"]="bad"
    with pytest.raises(DownloadError,match="SHA-256"): d.download(item,verify_hash=True)


@pytest.mark.parametrize("name,destination", [("../x","models"),("x","/absolute"),("x","../escape")])
def test_unsafe_paths_rejected(tmp_path,name,destination):
    from bootstrap_core.downloader import safe_destination
    with pytest.raises(ValueError): safe_destination(tmp_path,destination,name)
