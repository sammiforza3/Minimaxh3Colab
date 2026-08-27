from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any

class RunMode(str, Enum): TEST="test"; PRODUCTION="production"
class AppStage(str, Enum):
    START="start"; MODE_SELECTED="mode_selected"; WORKFLOW_SELECTED="workflow_selected"; ANALYZED="analyzed"
    TESTING="testing"; TEST_PASSED="test_passed"; TEST_FAILED="test_failed"; PRODUCTION_READY="production_ready"
    INSTALLING="installing"; COMFY_STARTING="comfy_starting"; READY="ready"; ERROR="error"
class Status(str, Enum): PRESENT="PRESENT"; RESOLVED_MISSING="RESOLVED_MISSING"; UNRESOLVED="UNRESOLVED"; OPTIONAL="OPTIONAL"; INCOMPATIBLE="INCOMPATIBLE"; FAILED="FAILED"; READY="READY"

@dataclass
class ModelRequirement:
    filename: str; category: str|None=None; source_node_id: str|None=None; source_node_type: str|None=None; raw_value: Any=None
@dataclass
class NodeRequirement:
    node_type: str; node_id: str|None=None; package_name: str|None=None
@dataclass
class ResolvedModel:
    filename: str; category: str; source_type: str; destination: str; status: Status
    repo: str|None=None; repo_path: str|None=None; url: str|None=None; size_bytes: int=0; sha256: str|None=None; trust: str="unknown"; commit_hash: str|None=None
@dataclass
class ResolvedNode:
    node_type: str; status: Status; package_name: str|None=None; repo: str|None=None; commit: str|None=None; trust: str="unknown"
@dataclass
class WorkflowInfo:
    path: Path; filename: str; sha256: str; node_count: int; format: str; data: dict=field(repr=False)
@dataclass
class Analysis:
    workflow: WorkflowInfo; models: list[ResolvedModel]; nodes: list[ResolvedNode]; unresolved: list[dict]; payload_bytes: int=0
    def serializable(self):
        return {"workflow":{k:v for k,v in asdict(self.workflow).items() if k not in {"data","path"}},"models":[asdict(x) for x in self.models],"nodes":[asdict(x) for x in self.nodes],"unresolved":self.unresolved,"payload_bytes":self.payload_bytes}
