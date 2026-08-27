from pathlib import Path
import pytest
from bootstrap_core.config import Settings

@pytest.fixture
def h3_workflow(): return Path("workflows/video_minimax_h3_t2v.json")
@pytest.fixture
def settings(tmp_path,h3_workflow): return Settings(h3_workflow.parent,tmp_path/"persistent",tmp_path/"runtime")
