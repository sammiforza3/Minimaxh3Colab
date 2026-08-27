from pathlib import Path
import json
from .model_registry import H3, CUSTOM_NODES
from .requirements import Analysis, ResolvedModel, ResolvedNode, Status

def load_overrides(path: Path|None):
    if not path or not Path(path).is_file(): return {}
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data,dict): raise ValueError("Overrides must be an object")
    return data

def resolve(info, model_reqs, node_reqs, comfy_dir: Path, overrides=None, lock=None):
    overrides=overrides or {}; lock_models={m["filename"]:m for m in (lock or {}).get("models",[])}
    models=[]; unresolved=[]
    for req in model_reqs:
        source=H3.get(req.filename) or lock_models.get(req.filename) or overrides.get(req.filename)
        if not source:
            unresolved.append({"kind":"model","filename":req.filename,"node":req.source_node_type,"node_id":req.source_node_id,"reason":"source repository not known"}); continue
        src=dict(source); category=src.get("category") or req.category or "other"; destination=src.get("destination",f"models/{category}")
        target=Path(comfy_dir,destination,req.filename); status=Status.PRESENT if target.is_file() else Status.RESOLVED_MISSING
        models.append(ResolvedModel(req.filename,category,src.get("source_type","huggingface"),destination,status,src.get("repo"),src.get("repo_path"),src.get("url"),int(src.get("size_bytes") or 0),src.get("sha256"),"user_override" if req.filename in overrides else src.get("trust","unknown"),src.get("commit_hash")))
    nodes=[]
    for req in node_reqs:
        if req.node_type in CUSTOM_NODES: src=CUSTOM_NODES[req.node_type]
        elif req.package_name and req.package_name in CUSTOM_NODES: src=CUSTOM_NODES[req.package_name]
        else:
            nodes.append(ResolvedNode(req.node_type,Status.UNRESOLVED,req.package_name)); unresolved.append({"kind":"node","node_type":req.node_type,"node_id":req.node_id,"reason":"trusted package mapping not known"}); continue
        nodes.append(ResolvedNode(req.node_type,Status.RESOLVED_MISSING,src["package_name"],src["repo"],trust=src["trust"]))
    unique={m.filename:m for m in models}; payload=sum(m.size_bytes for m in unique.values() if m.status==Status.RESOLVED_MISSING)
    return Analysis(info,list(unique.values()),nodes,unresolved,payload)
