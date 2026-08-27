import pytest
from bootstrap_core.downloader import safe_destination,file_sha256,DownloadPolicy,ModelDownloader
from bootstrap_core.errors import LargeDownloadBlocked

def test_paths_and_hash(tmp_path):
    assert safe_destination(tmp_path,"models/vae","x.bin").is_relative_to(tmp_path.resolve())
    with pytest.raises(ValueError): safe_destination(tmp_path,"../escape","x")
    p=tmp_path/"x"; p.write_bytes(b"hello"); assert file_sha256(p)=="2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
def test_large_guard_before_transport(tmp_path,monkeypatch):
    d=ModelDownloader(tmp_path,tmp_path/"cache",DownloadPolicy(True,False,1)); monkeypatch.setattr(d,"metadata",lambda *a:{"size_bytes":2*1024**2})
    with pytest.raises(LargeDownloadBlocked): d.download({"filename":"big.bin","destination":"models","repo":"x/y","repo_path":"big.bin"})
