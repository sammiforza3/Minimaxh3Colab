from pathlib import Path
import os
from .errors import AuthenticationError

KEYS={"HF_TOKEN","HUGGINGFACE_TOKEN"}
def load_hf_token(path: Path|None):
    if not path: return None
    raw=Path(path).read_text(encoding="utf-8").strip()
    if "=" in raw:
        key,raw=raw.split("=",1)
        if key.strip() not in KEYS: raise AuthenticationError("Unsupported secret key")
        raw=raw.strip().strip('"').strip("'")
    if not raw: raise AuthenticationError("Secret file is empty")
    if not raw.startswith("hf_"): raise AuthenticationError("Secret is not a Hugging Face token")
    return raw
def discover_secret(workflow_dir: Path, persistent_dir: Path, manual: Path|None=None):
    for p in [workflow_dir/"secret",workflow_dir/"Secret",persistent_dir/"secret",persistent_dir/"Secret",manual]:
        if p and Path(p).is_file(): return Path(p)
    return None
def redact(text: str, token: str|None): return text.replace(token,"[REDACTED]") if token else text
def token_from_environment():
    token=(os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN") or "").strip()
    if not token: return None
    if not token.startswith("hf_"): raise AuthenticationError("Environment Hugging Face token has an invalid format")
    return token
