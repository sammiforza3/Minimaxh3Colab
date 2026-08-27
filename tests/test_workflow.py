import json,pytest
from bootstrap_core.workflow import load_workflow,scan_workflow,discover_workflows
from bootstrap_core.errors import WorkflowError

def test_h3_scan(h3_workflow):
    info=load_workflow(h3_workflow); models,nodes=scan_workflow(info)
    assert info.node_count>0; assert len({m.filename for m in models})==5; assert not nodes
def test_invalid(tmp_path):
    p=tmp_path/"bad.json"; p.write_text("{")
    with pytest.raises(WorkflowError): load_workflow(p)
def test_api_format(tmp_path):
    p=tmp_path/"api.json"; p.write_text(json.dumps({"1":{"class_type":"VAELoader","inputs":{"vae_name":"x.safetensors"}}}))
    info=load_workflow(p); assert info.format=="api"
