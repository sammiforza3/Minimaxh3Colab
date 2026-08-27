from pathlib import Path
import hashlib, json, re
from .errors import WorkflowError
from .requirements import WorkflowInfo, ModelRequirement, NodeRequirement

MODEL_EXTS=(".safetensors",".ckpt",".pt",".pth",".bin",".gguf")
NATIVE={"CheckpointLoaderSimple","UNETLoader","VAELoader","CLIPLoader","DualCLIPLoader","LoraLoader","LoraLoaderModelOnly","ControlNetLoader","UpscaleModelLoader","LoadImage","SaveImage","SaveVideo","KSampler","SamplerCustomAdvanced","RandomNoise","CFGGuider","BasicScheduler","ModelSamplingSD3","EmptyLatentImage","CLIPTextEncode","VAEDecode","VAEEncode","MiniMaxH3ImageToVideo","MiniMaxH3TextToVideo","MiniMaxH3VideoToVideo","CreateVideo","MarkdownNote","ResolutionSelector"}
HINTS={"checkpoint":"checkpoints","unet":"diffusion_models","diffusion":"diffusion_models","lora":"loras","vae":"vae","clip":"text_encoders","textencoder":"text_encoders","controlnet":"controlnet","upscale":"upscale_models"}

def _sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load_workflow(path: Path):
    path=Path(path)
    try: data=json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as e: raise WorkflowError(f"Invalid workflow JSON: {type(e).__name__}") from None
    if not isinstance(data,dict): raise WorkflowError("Workflow root must be an object")
    if isinstance(data.get("nodes"),list): fmt="frontend"; count=len(data["nodes"])
    elif data and all(isinstance(x,dict) and "class_type" in x for x in data.values()): fmt="api"; count=len(data)
    else: raise WorkflowError("Not a recognizable ComfyUI workflow")
    return WorkflowInfo(path.resolve(),path.name,_sha(path),count,fmt,data)

def discover_workflows(folder: Path):
    valid=[]; invalid=[]
    if not Path(folder).exists(): return valid,invalid
    for path in sorted(Path(folder).glob("*.json"),key=lambda p:p.name.lower()):
        try: valid.append(load_workflow(path))
        except WorkflowError as e: invalid.append((path.name,str(e)))
    return valid,invalid

def iter_nodes(data):
    seen=set()
    def walk(v,fallback="?"):
        if isinstance(v,dict):
            typ=v.get("type") or v.get("class_type")
            if typ and ("widgets_values" in v or "inputs" in v or "outputs" in v) and id(v) not in seen:
                seen.add(id(v)); yield str(v.get("id",fallback)),str(typ),v
            for k,x in v.items(): yield from walk(x,str(k))
        elif isinstance(v,list):
            for x in v: yield from walk(x,fallback)
    yield from walk(data)

def _category(typ):
    compact=re.sub("[^a-z]","",typ.lower())
    return next((v for k,v in HINTS.items() if k in compact),None)

def scan_workflow(info: WorkflowInfo):
    models=[]; nodes=[]
    for nid,typ,node in iter_nodes(info.data):
        props=node.get("properties") or {}; package=props.get("cnr_id") or props.get("aux_id") or props.get("packname")
        is_subgraph=bool(re.fullmatch(r"[0-9a-fA-F-]{36}",typ))
        is_core_package=package in {"comfy-core","ComfyUI"}
        if typ not in NATIVE and not is_subgraph and not is_core_package: nodes.append(NodeRequirement(typ,nid,str(package) if package else None))
        values=node.get("widgets_values",node.get("inputs",{}))
        def walk(v):
            if isinstance(v,str) and v.lower().endswith(MODEL_EXTS): models.append(ModelRequirement(Path(v.replace("\\","/")).name,_category(typ),nid,typ,v))
            elif isinstance(v,dict):
                for x in v.values(): walk(x)
            elif isinstance(v,list):
                for x in v: walk(x)
        walk(values)
    # Prefer loader-derived category over subgraph summary references.
    unique={}
    for m in models:
        old=unique.get(m.filename)
        if not old or (not old.category and m.category): unique[m.filename]=m
    return list(unique.values()),list({(n.node_type,n.node_id):n for n in nodes}.values())
