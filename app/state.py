from dataclasses import dataclass
from bootstrap_core.requirements import AppStage,RunMode
from bootstrap_core.errors import StateError

@dataclass
class SessionState:
    stage: AppStage=AppStage.START; mode: RunMode|None=None; workflow_path: str|None=None; analysis: object=None; test_report: dict|None=None
    def choose_mode(self,mode): self.mode=RunMode(mode); self.stage=AppStage.MODE_SELECTED
    def select_workflow(self,path):
        if not self.mode: raise StateError("Choose TEST or PRODUCTION first")
        self.workflow_path=path; self.stage=AppStage.WORKFLOW_SELECTED
    def analyzed(self,analysis): self.analysis=analysis; self.stage=AppStage.ANALYZED
