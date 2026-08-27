import pytest
from bootstrap_core.secrets import load_hf_token,redact,token_from_environment
def test_secret_formats(tmp_path):
    token="hf_TEST_DO_NOT_LEAK_123456789"
    for raw in [token,"HF_TOKEN="+token,"HUGGINGFACE_TOKEN="+token]:
        p=tmp_path/"secret"; p.write_text(raw); assert load_hf_token(p)==token
    assert token not in redact("failure "+token,token)
def test_environment_token(monkeypatch):
    monkeypatch.setenv("HF_TOKEN","hf_TEST_ENVIRONMENT_TOKEN"); assert token_from_environment()=="hf_TEST_ENVIRONMENT_TOKEN"
