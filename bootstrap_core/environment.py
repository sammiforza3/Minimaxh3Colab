from dataclasses import dataclass, asdict
from pathlib import Path
import platform, shutil, subprocess
from .config import is_colab

@dataclass
class Diagnostics:
    platform: str; colab: bool; gpu: str|None; vram_bytes: int; ram_available: int; disk_free: int; torch: str|None; cuda: str|None

def diagnostics(path: Path) -> Diagnostics:
    import psutil
    gpu=None; vram=0; tv=None; cuda=None
    try:
        import torch
        tv=torch.__version__; cuda=torch.version.cuda
        if torch.cuda.is_available(): gpu=torch.cuda.get_device_name(0); vram=torch.cuda.get_device_properties(0).total_memory
    except Exception: pass
    path.mkdir(parents=True,exist_ok=True)
    return Diagnostics(platform.platform(),is_colab(),gpu,vram,psutil.virtual_memory().available,shutil.disk_usage(path).free,tv,cuda)
