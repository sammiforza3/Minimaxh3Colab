import pytest
from app.state import SessionState
from bootstrap_core.errors import StateError
def test_mode_first():
    s=SessionState()
    with pytest.raises(StateError): s.select_workflow("x")
    s.choose_mode("test"); s.select_workflow("x"); assert s.workflow_path=="x"
