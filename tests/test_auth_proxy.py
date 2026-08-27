import base64,os
from bootstrap_core.auth_proxy import authorized

class Request:
    def __init__(self,value): self.headers={"Authorization":value}; self.cookies={}

def test_basic_auth_comparison(monkeypatch):
    monkeypatch.setenv("COMFY_AUTH_USERNAME","comfy"); monkeypatch.setenv("COMFY_AUTH_PASSWORD","secret-value"); monkeypatch.setenv("COMFY_AUTH_SESSION_TOKEN","session-value")
    good=base64.b64encode(b"comfy:secret-value").decode(); bad=base64.b64encode(b"comfy:wrong").decode()
    assert authorized(Request("Basic "+good)) is True
    assert authorized(Request("Basic "+bad)) is False
    assert authorized(Request("")) is False

def test_cookie_session(monkeypatch):
    monkeypatch.setenv("COMFY_AUTH_USERNAME","comfy"); monkeypatch.setenv("COMFY_AUTH_PASSWORD","secret-value"); monkeypatch.setenv("COMFY_AUTH_SESSION_TOKEN","session-value")
    request=Request(""); request.cookies={"comfy_session":"session-value"}; assert authorized(request) is True
    request.cookies={"comfy_session":"wrong"}; assert authorized(request) is False
