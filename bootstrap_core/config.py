from dataclasses import dataclass
from pathlib import Path
import os, sys

def is_colab(): return "google.colab" in sys.modules and bool(os.environ.get("COLAB_RELEASE_TAG") or Path("/content").exists())

@dataclass
class Settings:
    workflow_dir: Path=Path("workflows")
    persistent_dir: Path=Path("persistent")
    runtime_root: Path=Path(".runtime")
    comfy_dir: Path|None=None
    hf_cache: Path|None=None
    test_max_mb: int=20
    disk_margin_gb: int=15
    require_test_pass_before_production: bool=True
    comfy_ref: str="master"
    comfy_port: int=8188
    tunnel_provider: str="cloudflare"
    def __post_init__(self):
        self.workflow_dir=Path(self.workflow_dir); self.persistent_dir=Path(self.persistent_dir); self.runtime_root=Path(self.runtime_root)
        self.comfy_dir=Path(self.comfy_dir or self.runtime_root/"ComfyUI"); self.hf_cache=Path(self.hf_cache or self.runtime_root/"hf_cache")
    @classmethod
    def defaults(cls):
        if is_colab(): return cls(Path("/content/drive/MyDrive/ComfyUI-Colab/workflows"),Path("/content/drive/MyDrive/ComfyUI-Colab"),Path("/content"),Path("/content/ComfyUI"),Path("/content/hf_cache"))
        return cls()
