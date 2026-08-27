from types import SimpleNamespace
import pytest

from bootstrap_core import tunnel
from bootstrap_core.errors import BootstrapError


class Process:
    pid=321
    returncode=None
    def poll(self): return self.returncode


def test_cloudflare_download_start_and_url(tmp_path,monkeypatch):
    response=SimpleNamespace(content=b"binary",status_code=200,raise_for_status=lambda:None)
    monkeypatch.setattr(tunnel.requests,"get",lambda *a,**k:response)
    seen={}
    def popen(args,**kwargs):
        seen["args"]=args; kwargs["stdout"].write("https://unit-test.trycloudflare.com\n"); kwargs["stdout"].flush(); return Process()
    monkeypatch.setattr(tunnel.subprocess,"Popen",popen); monkeypatch.setattr(tunnel.time,"sleep",lambda _:None)
    process,url=tunnel.start_cloudflare(8188,tmp_path)
    assert process.pid==321 and url=="https://unit-test.trycloudflare.com"
    assert "http://127.0.0.1:8188" in seen["args"] and (tmp_path/"cloudflared").is_file()


def test_cloudflare_failure_reports(tmp_path,monkeypatch):
    (tmp_path/"cloudflared").write_bytes(b"x")
    p=Process(); p.returncode=1
    monkeypatch.setattr(tunnel.subprocess,"Popen",lambda *a,**k:p); monkeypatch.setattr(tunnel.time,"sleep",lambda _:None)
    with pytest.raises(BootstrapError,match="failed"): tunnel.start_cloudflare(1,tmp_path)


def test_password_proxy_validation_and_routes_tunnel_to_proxy(tmp_path,monkeypatch):
    with pytest.raises(BootstrapError): tunnel.start_password_protected_cloudflare(8188,tmp_path,"","")
    calls=[]; monkeypatch.setattr(tunnel,"_port_open",lambda p:True)
    monkeypatch.setattr(tunnel.subprocess,"Popen",lambda args,**kwargs:(calls.append((args,kwargs)) or Process()))
    monkeypatch.setattr(tunnel,"start_cloudflare",lambda port,root,progress:(Process(),f"https://proxy-{port}.test"))
    _,_,url=tunnel.start_password_protected_cloudflare(8188,tmp_path,"comfy","secret",proxy_port=9191)
    assert url=="https://proxy-9191.test"
    env=calls[0][1]["env"]
    assert env["COMFY_UPSTREAM_PORT"]=="8188" and env["COMFY_PROXY_PORT"]=="9191"
    assert "secret" not in " ".join(calls[0][0])


@pytest.mark.parametrize("email,token,message", [("bad","x","valid Google"),("a@b.com",None,"missing")])
def test_ngrok_validates_credentials_before_download(tmp_path,email,token,message):
    with pytest.raises(BootstrapError,match=message): tunnel.start_ngrok_google_oauth(1,tmp_path,email,token)
