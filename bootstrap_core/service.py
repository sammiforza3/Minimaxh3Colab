from pathlib import Path
import contextlib, io, json, shutil, tempfile
from .comfy import install_comfy,install_nodes,start_comfy
from .config import Settings
from .download_plan import build_download_plan,require_preflight
from .downloader import DownloadPolicy,ModelDownloader,LargeDownloadBlocked,file_sha256,safe_destination
from .environment import diagnostics
from .lockfile import build_lockfile,load_lockfile,save_lockfile
from .model_registry import H3
from .requirements import RunMode,Status
from .resolver import load_overrides,resolve
from .secrets import discover_secret,load_hf_token,token_from_environment
from .workflow import discover_workflows,load_workflow,scan_workflow

class BootstrapService:
    def __init__(self,settings=None): self.settings=settings or Settings.defaults(); self.tested_hashes=set()
    def workflows(self): return discover_workflows(self.settings.workflow_dir)
    def token(self):
        environment_token=token_from_environment()
        if environment_token: return environment_token
        path=discover_secret(self.settings.workflow_dir,self.settings.persistent_dir); return load_hf_token(path) if path else None
    def analyze(self,path):
        info=load_workflow(Path(path)); model_reqs,node_reqs=scan_workflow(info)
        override=load_overrides(self.settings.persistent_dir/"resolver_overrides"/"model_registry_overrides.json")
        lock_path=self.settings.persistent_dir/"environments"/(info.path.stem+".resolved_environment.json")
        lock=load_lockfile(lock_path) if lock_path.is_file() else None
        return resolve(info,model_reqs,node_reqs,self.settings.comfy_dir,override,lock)
    def plan(self,analysis): return build_download_plan(analysis,self.settings.runtime_root,self.settings.disk_margin_gb)
    def run_safe_tests(self,analysis,report_path=None,progress=None):
        checks={}; token=self.token(); progress=progress or (lambda stage:None)
        with tempfile.TemporaryDirectory(prefix="comfy_bootstrap_safe_") as td:
            root=Path(td); runtime=root/"runtime"; cache=root/"cache"; fake="hf_TEST_DO_NOT_LEAK_123456789"; capture=io.StringIO()
            def run_check(name,fn):
                progress("[START] "+name)
                try: fn(); checks[name]=True; progress("[PASS] "+name)
                except Exception as e: checks[name]=False; progress(f"[FAIL] {name}: {type(e).__name__}: {e}"); raise
            with contextlib.redirect_stdout(capture),contextlib.redirect_stderr(capture):
                run_check("workflow parser",lambda: load_workflow(analysis.workflow.path))
                run_check("resolver",lambda: (_ for _ in ()).throw(AssertionError("unresolved requirements")) if analysis.unresolved else None)
                def offline():
                    p=root/"fixture"; p.write_bytes(b"hello comfy bootstrap"); assert len(file_sha256(p))==64
                    safe_destination(runtime,"models/vae","x.safetensors")
                    try: safe_destination(runtime,"../escape","x"); assert False
                    except ValueError: pass
                    secret=root/"secret"; secret.write_text("HF_TOKEN="+fake); assert load_hf_token(secret)==fake
                    candidate=build_lockfile(analysis); text=json.dumps(candidate); assert fake not in text and "token" not in text.lower()
                run_check("offline/security/lockfile",offline)
                downloader=ModelDownloader(runtime,cache,DownloadPolicy(True,False,self.settings.test_max_mb),token,progress)
                metadata_count=0
                def metadata_test():
                    nonlocal metadata_count
                    for model in analysis.models:
                        if model.source_type=="huggingface":
                            meta=downloader.metadata(model.repo,model.repo_path); assert meta["size_bytes"]>0; metadata_count+=1
                run_check("real Hugging Face metadata",metadata_test)
                tiny={"filename":"README.md","destination":"tiny","repo":"Comfy-Org/MiniMax-H3","repo_path":"README.md"}
                def tiny_test():
                    p,_,reused=downloader.download(tiny); assert p.is_file() and not reused
                    _,_,reused=downloader.download(tiny); assert reused
                run_check("real tiny download",tiny_test)
                def guard():
                    large=next((m for m in analysis.models if m.filename.endswith(".safetensors") and m.size_bytes>self.settings.test_max_mb*1024**2),None)
                    if not large: raise AssertionError("No large resolved model available to test guard")
                    try: downloader.download(large); assert False
                    except LargeDownloadBlocked: pass
                    assert downloader.large_model_bytes_downloaded==0
                run_check("large-download blocker",guard)
                assert fake not in capture.getvalue(); checks["token leakage"]=True
            report={"workflow_sha256":analysis.workflow.sha256,"passed":all(checks.values()),"ready_for_production":all(checks.values()) and not analysis.unresolved,
                    "checks":checks,"resolved_models":len(analysis.models),"unresolved_models":sum(x["kind"]=="model" for x in analysis.unresolved),
                    "resolved_custom_nodes":sum(x.status!=Status.UNRESOLVED for x in analysis.nodes),"unresolved_custom_nodes":sum(x["kind"]=="node" for x in analysis.unresolved),
                    "hf_metadata_checks":metadata_count,"tiny_real_download_passed":checks.get("real tiny download",False),"large_model_bytes_downloaded":downloader.large_model_bytes_downloaded,"token_leak_detected":False}
        report_path=Path(report_path or self.settings.persistent_dir/"test_reports"/(analysis.workflow.path.stem+".test_report.json")); save_lockfile(report,report_path)
        if report["passed"]: self.tested_hashes.add(analysis.workflow.sha256)
        return report,report_path
    def production(self,analysis,confirmed=False,progress=None,start_server=True):
        progress=progress or (lambda message:None)
        if not confirmed: raise ValueError("Production requires explicit confirmation")
        if self.settings.require_test_pass_before_production and analysis.workflow.sha256 not in self.tested_hashes: raise ValueError("Run the safety test successfully first")
        progress("[PLAN] Rebuilding and validating production plan")
        plan=self.plan(analysis); require_preflight(plan); progress(f"[DISK] Free {plan.disk_free/1024**3:.1f} GB; required {plan.required_bytes/1024**3:.1f} GB")
        progress("[RUNTIME] Checking GPU, RAM, CUDA and local storage"); diag=diagnostics(self.settings.runtime_root)
        if not diag.gpu: raise ValueError("Production H3 setup requires a visible GPU")
        progress(f"[RUNTIME] GPU: {diag.gpu}; VRAM: {diag.vram_bytes/1024**3:.1f} GB; CUDA: {diag.cuda}")
        progress("[COMFYUI] Cloning/updating ComfyUI and installing requirements"); commit=install_comfy(self.settings.comfy_dir,self.settings.comfy_ref,progress); progress(f"[COMFYUI] Ready at commit {commit}")
        progress(f"[NODES] Installing {len(analysis.nodes)} resolved custom-node package(s)"); install_nodes(self.settings.comfy_dir,analysis.nodes,progress)
        progress("[AUTH] Loading Hugging Face credential in memory (token will not be displayed)")
        downloader=ModelDownloader(self.settings.comfy_dir,self.settings.hf_cache,DownloadPolicy(False,True,self.settings.test_max_mb),self.token(),progress)
        for model in analysis.models:
            if model.status==Status.RESOLVED_MISSING: downloader.download(model)
        progress("[VERIFY] All planned model transfers finished")
        lock=build_lockfile(analysis,commit); lock_path=self.settings.persistent_dir/"environments"/(analysis.workflow.path.stem+".resolved_environment.json"); save_lockfile(lock,lock_path); progress(f"[LOCKFILE] Saved {lock_path}")
        workflow_target=self.settings.comfy_dir/"user"/"default"/"workflows"/analysis.workflow.filename
        workflow_target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(analysis.workflow.path,workflow_target)
        progress(f"[WORKFLOW] Registered {workflow_target}")
        process=None
        if start_server:
            progress("[SERVER] Starting ComfyUI and waiting for health check"); process=start_comfy(self.settings.comfy_dir,self.settings.comfy_port,True,self.settings.runtime_root/"logs"/"comfyui.log",progress); progress("[RESULT] COMFYUI READY")
        else: progress("[RESULT] SETUP COMPLETE; ComfyUI has not been started yet")
        return {"commit":commit,"lockfile":str(lock_path),"registered_workflow":str(workflow_target),"url":f"http://127.0.0.1:{self.settings.comfy_port}","process":process}

    def prepare_test_ui(self,analysis,progress=None):
        """Prepare a model-free ComfyUI UI smoke test; never download model weights."""
        progress=progress or (lambda message:None)
        if analysis.workflow.sha256 not in self.tested_hashes: raise ValueError("Run the safety test successfully before the UI smoke test")
        progress("[TEST UI] Preparing ComfyUI code only; model downloads remain disabled")
        progress("[TEST UI] Cloning/updating ComfyUI and installing its Python requirements")
        commit=install_comfy(self.settings.comfy_dir,self.settings.comfy_ref,progress)
        workflow_target=self.settings.comfy_dir/"user"/"default"/"workflows"/analysis.workflow.filename
        workflow_target.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(analysis.workflow.path,workflow_target)
        progress(f"[TEST UI] Workflow registered at {workflow_target}")
        progress("[TEST UI] No model weights and no Hugging Face model payload were downloaded")
        progress("[TEST UI] Setup complete; run the final notebook cell to start the interface")
        return {"commit":commit,"lockfile":None,"registered_workflow":str(workflow_target),"url":f"http://127.0.0.1:{self.settings.comfy_port}","process":None,"test_ui":True}
