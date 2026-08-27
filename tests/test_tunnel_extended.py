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
    calls=[]; monkeypatch.setattr(tunnel,"_free_proxy_port",lambda p:p); monkeypatch.setattr(tunnel,"_port_open",lambda p:True)
    monkeypatch.setattr(tunnel.subprocess,"Popen",lambda args,**kwargs:(calls.append((args,kwargs)) or Process()))
    monkeypatch.setattr(tunnel,"start_cloudflare",lambda port,root,progress:(Process(),f"https://proxy-{port}.test"))
    verified=[]; monkeypatch.setattr(tunnel,"verify_public_comfy",lambda *a:verified.append(a))
    _,_,url=tunnel.start_password_protected_cloudflare(8188,tmp_path,"comfy","secret",proxy_port=9191,initial_workflow="video.json")
    assert url=="https://proxy-9191.test"
    env=calls[0][1]["env"]
    assert env["COMFY_UPSTREAM_PORT"]=="8188" and env["COMFY_PROXY_PORT"]=="9191"
    assert env["COMFY_INITIAL_WORKFLOW"]=="video.json"
    assert "secret" not in " ".join(calls[0][0])
    assert verified and verified[0][:3]==("https://proxy-9191.test","comfy","secret")


def test_stale_proxy_port_is_not_reused(monkeypatch):
    first=object()
    class Socket:
        def __init__(self): self.bound=None
        def __enter__(self): return self
        def __exit__(self,*a): pass
        def bind(self,address):
            if address[1]==8190: raise OSError("occupied")
            self.bound=(address[0],54321 if address[1]==0 else address[1])
        def getsockname(self): return self.bound
    monkeypatch.setattr(tunnel.socket,"socket",Socket)
    assert tunnel._free_proxy_port(8190)==54321


def test_public_comfy_verification_checks_real_api(monkeypatch):
    responses={"/":SimpleNamespace(status_code=200,content=b"html",json=lambda:{}),
               "/system_stats":SimpleNamespace(status_code=200,content=b"{}",json=lambda:{}),
               "/object_info":SimpleNamespace(status_code=200,content=b"{}",json=lambda:{})}
    monkeypatch.setattr(tunnel.requests,"get",lambda url,**kwargs:responses[next(path for path in responses if url.endswith(path))])
    events=[]; tunnel.verify_public_comfy("https://example.test","u","p",events.append,attempts=1)
    assert any("PASS" in event for event in events)


def test_public_comfy_verification_fails_loudly(monkeypatch):
    monkeypatch.setattr(tunnel.requests,"get",lambda *a,**k:SimpleNamespace(status_code=502,content=b"",json=lambda:{}))
    with pytest.raises(BootstrapError,match="GUI path failed"): tunnel.verify_public_comfy("https://example.test","u","p",attempts=1)


@pytest.mark.parametrize("email,token,message", [("bad","x","valid Google"),("a@b.com",None,"missing")])
def test_ngrok_validates_credentials_before_download(tmp_path,email,token,message):
    with pytest.raises(BootstrapError,match=message): tunnel.start_ngrok_google_oauth(1,tmp_path,email,token)
