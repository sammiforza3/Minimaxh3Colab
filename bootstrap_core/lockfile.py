from pathlib import Path
from dataclasses import asdict
from enum import Enum
import json

def _clean(value):
    if isinstance(value,Enum): return value.value
    if isinstance(value,Path): return str(value)
    if isinstance(value,dict): return {k:_clean(v) for k,v in value.items() if k.lower() not in {"token","authorization"}}
    if isinstance(value,list): return [_clean(v) for v in value]
    return value
def build_lockfile(analysis,comfy_commit=None):
    return _clean({"schema_version":1,"workflow":{"filename":analysis.workflow.filename,"sha256":analysis.workflow.sha256,"node_count":analysis.workflow.node_count},"comfyui":{"commit":comfy_commit},"custom_nodes":[asdict(x) for x in analysis.nodes if x.repo],"models":[asdict(x) for x in analysis.models],"storage_policy":{"models_on_drive":False,"hf_cache_on_drive":False,"outputs_persisted_by_default":False},"authentication":{"huggingface_secret_expected":False}})
def save_lockfile(data,path):
    text=json.dumps(_clean(data),indent=2); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text,encoding="utf-8"); return path
def load_lockfile(path):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version")!=1: raise ValueError("Unsupported lockfile schema")
    return data
def lock_status(lock,workflow_hash):
    if not lock: return "missing"
    return "matching" if lock.get("workflow",{}).get("sha256")==workflow_hash else "outdated"
