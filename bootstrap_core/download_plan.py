from dataclasses import dataclass,asdict
from pathlib import Path
import shutil
from .errors import DiskPreflightError
from .requirements import Status

@dataclass
class DownloadPlan:
    models: list; payload_bytes: int; required_bytes: int; disk_free: int; unresolved: list; preflight_pass: bool
    def as_dict(self): return {**asdict(self),"models":[asdict(m) for m in self.models]}

def build_download_plan(analysis,runtime_root: Path,margin_gb=15):
    Path(runtime_root).mkdir(parents=True,exist_ok=True); free=shutil.disk_usage(runtime_root).free
    payload=sum(m.size_bytes for m in analysis.models if m.status==Status.RESOLVED_MISSING); required=payload+margin_gb*1024**3
    return DownloadPlan(analysis.models,payload,required,free,analysis.unresolved,not analysis.unresolved and free>=required)

def require_preflight(plan):
    if plan.unresolved: raise DiskPreflightError("Required dependencies remain unresolved")
    if plan.disk_free<plan.required_bytes: raise DiskPreflightError(f"Insufficient local disk: {plan.disk_free} free, {plan.required_bytes} required")
