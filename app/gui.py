from pathlib import Path
from queue import Empty,Queue
import html,json,threading,traceback
import gradio as gr
from bootstrap_core import BootstrapService
from bootstrap_core.requirements import RunMode
from bootstrap_core.download_plan import build_download_plan
from .state import SessionState

def _workflow_choices(service):
    valid,invalid=service.workflows(); return [(f"{x.filename} — {x.node_count} nodes",str(x.path)) for x in valid],invalid
def _analysis_md(a,plan):
    lines=["## Workflow analysis",f"**Workflow:** `{a.workflow.filename}`  ",f"**Nodes:** {a.workflow.node_count}  ",f"**SHA-256:** `{a.workflow.sha256}`",f"**Resolved models:** {len(a.models)}  ",f"**Custom/unknown nodes:** {len(a.nodes)}  ",f"**Unresolved:** {len(a.unresolved)}",f"**Estimated payload:** {plan.payload_bytes/1024**3:.1f} GB",f"**Local free disk:** {plan.disk_free/1024**3:.1f} GB",f"**Preflight:** {'PASS' if plan.preflight_pass else 'STOP'}","","### Models"]
    lines += [f"- `{m.status.value}` — `{m.filename}` — {m.trust} — {m.size_bytes/1024**3:.1f} GB" for m in a.models]
    if a.unresolved: lines += ["","### Blockers"]+[f"- {html.escape(str(x))}" for x in a.unresolved]
    return "\n".join(lines)

def build_app(workflow_dir=None,persistent_dir=None,runtime_root=None):
    settings=None
    if workflow_dir:
        from bootstrap_core.config import Settings
        settings=Settings(Path(workflow_dir),Path(persistent_dir or "persistent"),Path(runtime_root or ".runtime"))
    service=BootstrapService(settings); choices,invalid=_workflow_choices(service)
    with gr.Blocks(title="ComfyUI Workflow Bootstrapper") as demo:
        state=gr.State(SessionState())
        gr.Markdown("# ComfyUI Workflow Bootstrapper\nChoose a mode first. TEST blocks large weights; PRODUCTION may download them after a reviewed plan. If the list is empty, put a ComfyUI `.json` in the displayed folder and press **Refresh workflows**.")
        mode=gr.Radio([( "🧪 TEST","test"),("🚀 PRODUCTION","production")],label="Required run mode")
        folder=gr.Textbox(value=str(service.settings.workflow_dir),label="Workflow folder",interactive=False)
        workflow=gr.Dropdown(choices=choices,label=f"Workflow JSON ({len(choices)} valid found)")
        with gr.Row(): refresh=gr.Button("Refresh workflows"); analyze=gr.Button("Analyze workflow",variant="primary")
        analysis_out=gr.Markdown(); run_test=gr.Button("Run safety test",visible=False); production=gr.Button("Start production setup",variant="stop",visible=False)
        logs=gr.Textbox(label="Live activity log",lines=18,autoscroll=True); report_file=gr.File(label="Test report",visible=False); comfy_link=gr.Markdown()
        def refresh_fn():
            c,inv=_workflow_choices(service); suffix=f"; {len(inv)} invalid excluded" if inv else ""
            message=f"[WORKFLOW] Found {len(c)} valid workflow(s) in {service.settings.workflow_dir}{suffix}"
            if not c: message += "\nAdd a frontend ComfyUI JSON to this exact folder, then refresh."
            return gr.update(choices=c,value=None,label=f"Workflow JSON ({len(c)} valid found)"),message
        refresh.click(refresh_fn,outputs=[workflow,logs])
        def analyze_fn(mode_value,path,s):
            if not mode_value: raise gr.Error("Choose TEST or PRODUCTION first")
            if not path: raise gr.Error("Select a workflow")
            s.choose_mode(mode_value); s.select_workflow(path); a=service.analyze(path); s.analyzed(a); plan=service.plan(a)
            return s,_analysis_md(a,plan),gr.update(visible=True),gr.update(visible=mode_value=="production"),"[WORKFLOW] analysis complete"
        analyze.click(analyze_fn,[mode,workflow,state],[state,analysis_out,run_test,production,logs])
        def test_fn(s,progress=gr.Progress()):
            if not s.analysis: raise gr.Error("Analyze a workflow first")
            messages=[]; events=Queue(); result={}
            def update(stage): events.put("[TEST] "+stage)
            def worker():
                try: result["value"]=service.run_safe_tests(s.analysis,progress=update)
                except Exception as e:
                    token=None
                    try: token=service.token()
                    except Exception: pass
                    detail=traceback.format_exc(); result["error"]=(f"{type(e).__name__}: {e}\n--- technical traceback ---\n"+detail).replace(token,"[REDACTED]") if token else f"{type(e).__name__}: {e}\n--- technical traceback ---\n{detail}"
            thread=threading.Thread(target=worker,daemon=True); thread.start()
            while thread.is_alive() or not events.empty():
                try:
                    message=events.get(timeout=.5); messages.append(message); progress(None,desc=message)
                except Empty: pass
                yield s,"\n".join(messages),gr.update(visible=False)
            if "error" in result: messages.append("[ERROR] "+result["error"]); yield s,"\n".join(messages),gr.update(visible=False); return
            report,path=result["value"]; s.test_report=report; messages.append("[RESULT] "+("READY FOR PRODUCTION" if report["ready_for_production"] else "NOT READY"))
            yield s,"\n".join(messages),gr.update(value=str(path),visible=True)
        run_test.click(test_fn,[state],[state,logs,report_file])
        def production_fn(s):
            if not s.analysis: raise gr.Error("Analyze a workflow first")
            messages=[]; events=Queue(); outcome={}
            def worker():
                try: outcome["value"]=service.production(s.analysis,confirmed=True,progress=events.put)
                except Exception as e:
                    token=None
                    try: token=service.token()
                    except Exception: pass
                    detail=traceback.format_exc(); outcome["error"]=(f"{type(e).__name__}: {e}\n--- technical traceback ---\n"+detail).replace(token,"[REDACTED]") if token else f"{type(e).__name__}: {e}\n--- technical traceback ---\n{detail}"
            thread=threading.Thread(target=worker,daemon=True); thread.start()
            while thread.is_alive() or not events.empty():
                try: messages.append(events.get(timeout=.5))
                except Empty: pass
                yield "\n".join(messages),""
            if "error" in outcome: messages.append("[ERROR] "+outcome["error"]); yield "\n".join(messages),""; return
            result=outcome["value"]; messages.append(json.dumps({k:v for k,v in result.items() if k!='process'},indent=2))
            yield "\n".join(messages),f"## [OPEN COMFYUI]({result['url']})"
        production.click(production_fn,[state],[logs,comfy_link])
    return demo.queue(default_concurrency_limit=2,max_size=20)
def launch_app(workflow_dir=None,persistent_dir=None,runtime_root=None,share=None,**kwargs):
    return build_app(workflow_dir,persistent_dir,runtime_root).launch(share=share,**kwargs)
