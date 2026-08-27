#!/usr/bin/env python
import argparse,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bootstrap_core.config import Settings,is_colab
from bootstrap_core.service import BootstrapService
from bootstrap_core.downloader import DownloadPolicy,ModelDownloader

p=argparse.ArgumentParser(); p.add_argument("--workflow",required=True); modes=p.add_mutually_exclusive_group(required=True); modes.add_argument("--dry-run",action="store_true"); modes.add_argument("--tiny-download-test",action="store_true"); modes.add_argument("--all-safe-tests",action="store_true"); a=p.parse_args()
workflow=Path(a.workflow).resolve()
with tempfile.TemporaryDirectory(prefix="comfy_local_") as td:
    settings=Settings(workflow.parent,workflow.parent,Path(td)); service=BootstrapService(settings); analysis=service.analyze(workflow); plan=service.plan(analysis)
    print("SAFE LOCAL VALIDATION\n====================="); print("Environment:","colab" if is_colab() else "local"); print("Workflow:",analysis.workflow.filename); print("Resolved models:",len(analysis.models)); print("Unresolved:",len(analysis.unresolved)); print(f"Estimated payload: {plan.payload_bytes/1024**3:.1f} GB")
    if a.dry_run:
        for m in analysis.models:
            if m.repo: m.size_bytes=ModelDownloader(Path(td),Path(td)/"cache",DownloadPolicy()).metadata(m.repo,m.repo_path)["size_bytes"]
        print("Actual model payload downloaded: 0 bytes")
    elif a.tiny_download_test:
        d=ModelDownloader(Path(td),Path(td)/"cache",DownloadPolicy(),service.token()); path,_,_=d.download({"filename":"README.md","destination":"tiny","repo":"Comfy-Org/MiniMax-H3","repo_path":"README.md"}); print("Tiny download PASS:",path); print("H3 payload: 0 bytes")
    else:
        report,path=service.run_safe_tests(analysis,Path.cwd()/"test_report.json"); print(json.dumps(report,indent=2)); print("Report:",path)
        if report["ready_for_production"]: print("READY FOR COLAB INTEGRATION TEST")
        else: raise SystemExit("NOT READY FOR COLAB")
