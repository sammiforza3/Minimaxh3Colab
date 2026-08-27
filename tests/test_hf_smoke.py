import os,pytest
from bootstrap_core.downloader import DownloadPolicy,ModelDownloader
@pytest.mark.network
def test_real_tiny_download(tmp_path):
    if os.getenv("RUN_NETWORK_TESTS")!="1": pytest.skip("set RUN_NETWORK_TESTS=1")
    d=ModelDownloader(tmp_path,tmp_path/"cache",DownloadPolicy(True,False,20)); p,_,_=d.download({"filename":"README.md","destination":"tiny","repo":"Comfy-Org/MiniMax-H3","repo_path":"README.md"}); assert p.stat().st_size>0
