"""Generate the sequential, console-first Colab notebook."""
import json
from pathlib import Path
from textwrap import dedent

def md(s): return {"cell_type":"markdown","metadata":{},"source":dedent(s).strip().splitlines(True)}
def code(s): return {"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":dedent(s).strip().splitlines(True)}

cells=[
md('''
# ComfyUI Workflow Bootstrapper — console-first Colab

This notebook deliberately does **not** run Gradio during setup. Each operation prints to the cell output and to `/content/workflow_bootstrap.log`. The flow is: choose mode → confirm workflow → safe test → production setup → start ComfyUI only when everything is ready.
'''),
code('''
#@title 1 — Configuration
PROJECT_GIT_URL = "https://github.com/sammiforza3/Minimaxh3Colab.git"
PROJECT_GIT_REF = "main"
PROJECT_DIR = "/content/comfy-workflow-bootstrapper"
USE_GOOGLE_DRIVE = True
DRIVE_PROJECT_DIR = "/content/drive/MyDrive/ComfyUI-Colab"
WORKFLOW_DIR = f"{DRIVE_PROJECT_DIR}/workflows" if USE_GOOGLE_DRIVE else f"{PROJECT_DIR}/workflows"
PERSISTENT_DIR = DRIVE_PROJECT_DIR if USE_GOOGLE_DRIVE else "/content/bootstrap-persistent"
RUNTIME_ROOT = "/content"
COPY_BUNDLED_WORKFLOWS = True
START_PUBLIC_TUNNEL = False  # Keep False for private, Colab-authenticated access
USE_PASSWORD_PROTECTED_CLOUDFLARE = True
PASSWORD_PROTECTED_ACCESS_MODES = {"TEST", "PRODUCTION"}
EMBED_COMFYUI_IN_NOTEBOOK = True
AUTO_OPEN_PRIVATE_COMFYUI = True
PRIVATE_NEW_TAB_WITH_NGROK_OAUTH = False  # Requires NGROK_AUTHTOKEN; enable only for authenticated new-tab access
NGROK_ALLOWED_EMAIL = ""  # Optional: leave empty to be asked in the final cell
LOG_FILE = "/content/workflow_bootstrap.log"
'''),
code('''
#@title 2 — Mount Drive and load Hugging Face authentication
from pathlib import Path
import os
if USE_GOOGLE_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
for name in ["workflows","environments","resolver_overrides","outputs","test_reports"]:
    Path(PERSISTENT_DIR,name).mkdir(parents=True,exist_ok=True)
try:
    from google.colab import userdata
    secure_token=userdata.get("HF_TOKEN")
except Exception:
    secure_token=None
if secure_token:
    os.environ["HF_TOKEN"]=secure_token
    print("[AUTH] Hugging Face token loaded securely from Colab Secrets")
else:
    print("[AUTH] Colab Secret HF_TOKEN not configured; the application will check the Drive secret file")
print("[PATH] Workflow folder:",WORKFLOW_DIR)
print("[PATH] Persistent metadata:",PERSISTENT_DIR)
print("[PATH] Runtime and models: /content (ephemeral)")
'''),
code('''
#@title 3 — Clone/update application and seed bundled workflows
import subprocess
from pathlib import Path
root=Path(PROJECT_DIR)
if not (root/".git").exists():
    print("[GIT] Cloning",PROJECT_GIT_URL)
    subprocess.run(["git","clone","--filter=blob:none",PROJECT_GIT_URL,PROJECT_DIR],check=True)
else: print("[GIT] Existing checkout found; updating")
subprocess.run(["git","fetch","origin",PROJECT_GIT_REF,"--depth=1"],cwd=PROJECT_DIR,check=True)
subprocess.run(["git","checkout","--detach","FETCH_HEAD"],cwd=PROJECT_DIR,check=True)
commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=PROJECT_DIR,text=True).strip()
print("[GIT] Ref:",PROJECT_GIT_REF,"commit:",commit)
if COPY_BUNDLED_WORKFLOWS:
    import shutil
    target=Path(WORKFLOW_DIR); target.mkdir(parents=True,exist_ok=True); copied=[]
    for source in Path(PROJECT_DIR,"workflows").glob("*.json"):
        destination=target/source.name
        if not destination.exists(): shutil.copy2(source,destination); copied.append(destination.name)
    print("[WORKFLOW] Bundled workflows copied:",copied or "none; already present")
'''),
code('''
#@title 4 — Install application dependencies
import subprocess,sys
print("[PIP] Installing project requirements")
subprocess.run([sys.executable,"-m","pip","install","-r",f"{PROJECT_DIR}/requirements.txt"],check=True)
print("[PIP] Complete. The existing Colab PyTorch installation was not replaced intentionally.")
'''),
code('''
#@title 5 — Choose mode and confirm workflow
import sys
import importlib,inspect
from pathlib import Path
sys.path.insert(0,PROJECT_DIR)
# A Colab kernel keeps imported modules in memory even after git checkout. Force the
# application package to be loaded again from the commit printed in cell 3.
for module_name in list(sys.modules):
    if module_name=="bootstrap_core" or module_name.startswith("bootstrap_core.") or module_name=="app" or module_name.startswith("app."):
        del sys.modules[module_name]
importlib.invalidate_caches()
from bootstrap_core.config import Settings
from bootstrap_core.service import BootstrapService
production_signature=inspect.signature(BootstrapService.production)
required_parameters={"progress","start_server"}
missing_parameters=required_parameters-set(production_signature.parameters)
print("[CODE] BootstrapService.production signature:",production_signature)
missing_methods=[name for name in ["prepare_test_ui"] if not hasattr(BootstrapService,name)]
if missing_parameters or missing_methods:
    raise RuntimeError(
        "The GitHub repository checkout is older than this notebook. Missing API parameters: "
        + (", ".join(sorted(missing_parameters)) or "none")
        + "; missing methods: " + (", ".join(missing_methods) or "none")
        + ". Commit and push ALL project files, then restart the Colab runtime and rerun from cell 1."
    )
print("[CODE] Required service methods present: production, prepare_test_ui")

settings=Settings(Path(WORKFLOW_DIR),Path(PERSISTENT_DIR),Path(RUNTIME_ROOT),Path("/content/ComfyUI"),Path("/content/hf_cache"))
service=BootstrapService(settings)
valid_workflows,invalid_workflows=service.workflows()
if invalid_workflows:
    print("[WORKFLOW] Invalid JSON files excluded:")
    for name,error in invalid_workflows: print("  -",name,":",error)
if not valid_workflows: raise RuntimeError(f"No valid ComfyUI workflow found in {WORKFLOW_DIR}")
print("\\nAvailable workflows:")
for index,item in enumerate(valid_workflows,1): print(f"  {index}. {item.filename} ({item.node_count} nodes, {item.format})")
mode=input("\\nChoose mode [TEST/PRODUCTION]: ").strip().upper()
if mode not in {"TEST","PRODUCTION"}: raise ValueError("Mode must be TEST or PRODUCTION")
choice=int(input(f"Choose workflow number [1-{len(valid_workflows)}]: "))
if not 1<=choice<=len(valid_workflows): raise ValueError("Workflow selection out of range")
selected_workflow=valid_workflows[choice-1]
print("\\nCONFIRMATION")
print("  mode:",mode)
print("  workflow:",selected_workflow.path)
print("  SHA-256:",selected_workflow.sha256)
confirmation=input("Type CONFIRM to continue: ").strip()
if confirmation!="CONFIRM": raise RuntimeError("Cancelled by user")
print("[CONFIRMED]",mode,selected_workflow.filename)
'''),
code('''
#@title 6 — Analyze and show the complete plan
analysis=service.analyze(selected_workflow.path)
plan=service.plan(analysis)
print("WORKFLOW ANALYSIS\\n=================")
print("Workflow:",analysis.workflow.filename)
print("Nodes:",analysis.workflow.node_count)
print("Resolved models:",len(analysis.models))
for model in analysis.models:
    print(f"  [{model.status.value}] {model.filename} | {model.repo}/{model.repo_path} | expected {model.size_bytes/1024**3:.2f} GB | destination {model.destination}")
print("Custom nodes:",len(analysis.nodes))
for node in analysis.nodes: print(f"  [{node.status.value}] {node.node_type} | {node.repo or 'UNRESOLVED'}")
print("Unresolved requirements:",len(analysis.unresolved))
for item in analysis.unresolved: print("  [UNRESOLVED]",item)
print(f"Payload: {plan.payload_bytes/1024**3:.2f} GB")
print(f"Free local disk: {plan.disk_free/1024**3:.2f} GB")
print(f"Required with margin: {plan.required_bytes/1024**3:.2f} GB")
print("Preflight:","PASS" if plan.preflight_pass else "STOP")
'''),
code('''
#@title 7 — Mandatory safety test (native persistent console log)
from datetime import datetime
Path(LOG_FILE).write_text("",encoding="utf-8")
def live_log(message):
    line=f"{datetime.now().strftime('%H:%M:%S')} {message}"
    print(line,flush=True)
    with Path(LOG_FILE).open("a",encoding="utf-8") as handle: handle.write(line+"\\n")
print("[LOG] Persistent setup log:",LOG_FILE)
test_report,test_report_path=service.run_safe_tests(analysis,progress=live_log)
print("\\nSAFE TEST RESULT\\n================")
for name,passed in test_report["checks"].items(): print(f"[{'PASS' if passed else 'FAIL'}] {name}")
print("Large H3 payload downloaded:",test_report["large_model_bytes_downloaded"],"bytes")
print("Ready for production:",test_report["ready_for_production"])
print("Report:",test_report_path)
if not test_report["ready_for_production"]: raise RuntimeError("Safety test failed; production is blocked")
'''),
code('''
#@title 8 — Prepare ComfyUI: model-free in TEST, full download in PRODUCTION
production_result=None
if mode=="TEST":
    print("[TEST MODE] Safe validation complete. Preparing a model-free ComfyUI interface smoke test.")
    production_result=service.prepare_test_ui(analysis,progress=live_log)
    print("\\n[TEST UI READY TO START] No large model weights were downloaded.")
    print("Run the final cell to open ComfyUI. The workflow may report missing models if executed; this is expected in TEST mode.")
else:
    expensive=input(f"This will download approximately {plan.payload_bytes/1024**3:.1f} GB to /content. Type DOWNLOAD to proceed: ").strip()
    if expensive!="DOWNLOAD": raise RuntimeError("Production download cancelled")
    production_result=service.production(analysis,confirmed=True,progress=live_log,start_server=False)
    print("\\n[SETUP COMPLETE] Models, custom nodes, workflow and lockfile are ready.")
    print("ComfyUI has deliberately NOT been started yet. Run the final cell.")
'''),
code('''
#@title 9 — Final step: start the real ComfyUI interface (TEST or PRODUCTION)
if production_result is None: raise RuntimeError("Complete TEST UI preparation or PRODUCTION setup first")
from bootstrap_core.comfy import start_comfy
process=start_comfy(settings.comfy_dir,settings.comfy_port,True,settings.runtime_root/"logs"/"comfyui.log",live_log)
public_url=None
use_password_protected_access = USE_PASSWORD_PROTECTED_CLOUDFLARE and mode in PASSWORD_PROTECTED_ACCESS_MODES
if use_password_protected_access:
    import secrets as _secrets
    from bootstrap_core.tunnel import start_password_protected_cloudflare
    comfy_username="comfy"
    comfy_password=_secrets.token_urlsafe(24)
    initial_workflow=Path(production_result["registered_workflow"]).name
    live_log(f"[GUI] Initial workflow requested: {initial_workflow}")
    auth_proxy_process,tunnel_process,public_url=start_password_protected_cloudflare(settings.comfy_port,settings.runtime_root,comfy_username,comfy_password,live_log,initial_workflow=initial_workflow)
elif START_PUBLIC_TUNNEL:
    from bootstrap_core.tunnel import start_cloudflare
    tunnel_process,public_url=start_cloudflare(settings.comfy_port,settings.runtime_root,live_log)
print("\\nCOMFYUI READY\\n=============")
print("Workflow registered:",production_result["registered_workflow"])
print("Mode:",mode)
if mode=="TEST": print("[TEST UI] Models were intentionally not downloaded; execution errors for missing model files are expected.")
if use_password_protected_access:
    from IPython.display import HTML,display
    print("[SECURITY] PASSWORD-PROTECTED Cloudflare access enabled")
    print("[SECURITY] Active mode:",mode)
    print("[SECURITY] Credentials are temporary and expire with this Colab runtime")
    print("USERNAME:",comfy_username)
    print("PASSWORD:",comfy_password)
    cache_busted_url=public_url+f"/?session={_secrets.token_hex(8)}"
    credential_box=f"""<div style='border:4px solid #f59e0b;background:#111827;color:white;padding:22px;border-radius:12px;font-family:monospace;font-size:18px;margin:18px 0'><div style='font-size:24px;font-weight:800;color:#fbbf24;margin-bottom:14px'>PRIVATE COMFYUI LOGIN</div><div style='color:#86efac;font-weight:800;margin-bottom:12px'>CONNECTION TEST PASSED: GUI + API REACHABLE</div><div>USERNAME: <strong style='color:#86efac'>{comfy_username}</strong></div><div>PASSWORD: <strong style='color:#86efac'>{comfy_password}</strong></div><div style='margin-top:12px;font-size:14px;color:#d1d5db'>Save these now. They remain valid only while this runtime and tunnel are alive.</div><a href='{cache_busted_url}' target='_blank' style='display:inline-block;margin-top:18px;padding:13px 22px;background:#16a34a;color:white;text-decoration:none;border-radius:8px;font-family:sans-serif;font-weight:800'>OPEN VERIFIED COMFYUI IN A NEW TAB</a></div>"""
    display(HTML(credential_box))
    if AUTO_OPEN_PRIVATE_COMFYUI:
        from google.colab import output
        import json as _json
        popup_result=output.eval_js(f"window.open({_json.dumps(cache_busted_url)}, '_blank') !== null")
        if not popup_result: print("[UI] Popup blocked; click the green button above")
elif START_PUBLIC_TUNNEL:
    print("[SECURITY] PUBLIC Cloudflare tunnel enabled explicitly")
    print("Open:",public_url)
    print("Warning: anyone with this URL may access the instance.")
    from IPython.display import HTML,IFrame,display
    display(HTML(f"<div style='padding:14px 0'><a href='{public_url}' target='_blank' style='display:inline-block;padding:12px 20px;background:#dc2626;color:white;text-decoration:none;border-radius:8px;font-weight:700'>OPEN PUBLIC COMFYUI</a></div>"))
    if EMBED_COMFYUI_IN_NOTEBOOK: display(IFrame(src=public_url,width="100%",height=900))
else:
    from google.colab import output
    from IPython.display import HTML,IFrame,display
    use_ngrok_oauth = PRIVATE_NEW_TAB_WITH_NGROK_OAUTH and mode=="PRODUCTION"
    if use_ngrok_oauth:
        allowed_email=NGROK_ALLOWED_EMAIL.strip() or input("Google email allowed to access ComfyUI: ").strip()
        try:
            from google.colab import userdata
            ngrok_token=userdata.get("NGROK_AUTHTOKEN")
        except Exception:
            ngrok_token=None
        if not ngrok_token: raise RuntimeError("Add NGROK_AUTHTOKEN to Colab Secrets and allow notebook access")
        from bootstrap_core.tunnel import start_ngrok_google_oauth
        ngrok_process,private_url=start_ngrok_google_oauth(settings.comfy_port,settings.runtime_root,allowed_email,ngrok_token,live_log)
        print("[SECURITY] New-window endpoint protected by Google OAuth")
        print("[SECURITY] Authorized account:",allowed_email)
        display(HTML(f"<div style='padding:14px 0'><a href='{private_url}' target='_blank' style='display:inline-block;padding:12px 20px;background:#16a34a;color:white;text-decoration:none;border-radius:8px;font-weight:700'>OPEN PRIVATE COMFYUI — GOOGLE LOGIN REQUIRED</a></div>"))
        if AUTO_OPEN_PRIVATE_COMFYUI:
            import json as _json
            popup_result=output.eval_js(f"window.open({_json.dumps(private_url)}, '_blank') !== null")
            if not popup_result: print("[UI] Browser blocked the popup; click the green button")
    else:
        print("[SECURITY] Private inline mode: no external tunnel was created")
        if mode=="TEST": print("[SECURITY] TEST always defaults to the private Colab iframe; no ngrok account/token is required")
        print("[SECURITY] A separate private tab is unsupported by Colab browser authentication; rendering authenticated iframe")
        output.serve_kernel_port_as_iframe(settings.comfy_port,path="/",width="100%",height=900,cache_in_notebook=False)
''')]

nb={"cells":cells,"metadata":{"accelerator":"GPU","colab":{"name":"Comfy Workflow Bootstrapper","provenance":[]},"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.x"}},"nbformat":4,"nbformat_minor":5}
Path("Comfy_Workflow_Bootstrapper_Colab.ipynb").write_text(json.dumps(nb,ensure_ascii=False,indent=1),encoding="utf-8")
print("Generated sequential Colab notebook with",len(cells),"cells")
