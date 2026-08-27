"""Generate the intentionally thin Colab bootstrap notebook."""
import json
from pathlib import Path
from textwrap import dedent

def md(s): return {"cell_type":"markdown","metadata":{},"source":dedent(s).strip().splitlines(True)}
def code(s): return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":dedent(s).strip().splitlines(True)}

cells=[
md('''
# ComfyUI Workflow Bootstrapper

This thin notebook mounts optional persistent storage, clones the Git project, installs its dependencies and launches the same Gradio application used locally. Scanner, resolver, downloader and safety policy live in the imported project—not in notebook cells.
'''),
code('''
#@title 1 — Configuration
PROJECT_GIT_URL = "https://github.com/YOUR_ACCOUNT/comfy-workflow-bootstrapper.git"
PROJECT_GIT_REF = "main"
PROJECT_DIR = "/content/comfy-workflow-bootstrapper"
USE_GOOGLE_DRIVE = True
DRIVE_PROJECT_DIR = "/content/drive/MyDrive/ComfyUI-Colab"
WORKFLOW_DIR = f"{DRIVE_PROJECT_DIR}/workflows" if USE_GOOGLE_DRIVE else f"{PROJECT_DIR}/workflows"
PERSISTENT_DIR = DRIVE_PROJECT_DIR if USE_GOOGLE_DRIVE else "/content/bootstrap-persistent"
RUNTIME_ROOT = "/content"
GRADIO_SHARE = True
'''),
code('''
#@title 2 — Mount Google Drive (optional)
from pathlib import Path
if USE_GOOGLE_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
for name in ["workflows","environments","resolver_overrides","outputs","test_reports"]:
    Path(PERSISTENT_DIR,name).mkdir(parents=True,exist_ok=True)
print("Workflow folder:",WORKFLOW_DIR)
'''),
code('''
#@title 3 — Clone or update the project idempotently
import subprocess
from pathlib import Path
root=Path(PROJECT_DIR)
if not (root/".git").exists():
    if "YOUR_ACCOUNT" in PROJECT_GIT_URL: raise ValueError("Set PROJECT_GIT_URL to this repository before running Colab")
    subprocess.run(["git","clone","--filter=blob:none",PROJECT_GIT_URL,PROJECT_DIR],check=True)
subprocess.run(["git","fetch","origin",PROJECT_GIT_REF,"--depth=1"],cwd=PROJECT_DIR,check=True)
subprocess.run(["git","checkout","--detach","FETCH_HEAD"],cwd=PROJECT_DIR,check=True)
commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=PROJECT_DIR,text=True).strip()
print("Repository:",PROJECT_GIT_URL,"\\nRef:",PROJECT_GIT_REF,"\\nCommit:",commit)
'''),
code('''
#@title 4 — Install project dependencies
import subprocess,sys
subprocess.run([sys.executable,"-m","pip","install","-q","-r",f"{PROJECT_DIR}/requirements.txt"],check=True)
print("Project dependencies installed. PyTorch was not replaced.")
'''),
code('''
#@title 5 — Launch the shared Gradio application
import sys
sys.path.insert(0,PROJECT_DIR)
from app.gui import launch_app
launch_app(workflow_dir=WORKFLOW_DIR,persistent_dir=PERSISTENT_DIR,runtime_root=RUNTIME_ROOT,share=GRADIO_SHARE,debug=True)
''')]
nb={"cells":cells,"metadata":{"accelerator":"GPU","colab":{"name":"Comfy Workflow Bootstrapper","provenance":[]},"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.x"}},"nbformat":4,"nbformat_minor":5}
for name in ["Comfy_Workflow_Bootstrapper_Colab.ipynb","MiniMax_H3_ComfyUI_Workflow_Bootstrapper_Colab.ipynb"]:
    Path(name).write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding="utf-8")
print("Generated thin Colab notebook with",len(cells),"cells")
