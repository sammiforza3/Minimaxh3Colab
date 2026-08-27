import base64,os
from bootstrap_core.auth_proxy import authorized

class Request:
    def __init__(self,value): self.headers={"Authorization":value}

def test_basic_auth_comparison(monkeypatch):
    monkeypatch.setenv("COMFY_AUTH_USERNAME","comfy"); monkeypatch.setenv("COMFY_AUTH_PASSWORD","secret-value")
    good=base64.b64encode(b"comfy:secret-value").decode(); bad=base64.b64encode(b"comfy:wrong").decode()
    assert authorized(Request("Basic "+good)) is True
    assert authorized(Request("Basic "+bad)) is False
    assert authorized(Request("")) is False
