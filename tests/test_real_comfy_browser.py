"""Opt-in rendered-browser assertion against a running real ComfyUI proxy."""
import base64, os
from pathlib import Path
import pytest


@pytest.mark.network
def test_real_comfy_renders_registered_workflow(tmp_path):
    url=os.getenv("REAL_COMFY_PROXY_URL")
    if not url: pytest.skip("set REAL_COMFY_PROXY_URL to a running authenticated ComfyUI proxy")
    try: from playwright.sync_api import sync_playwright
    except ImportError: pytest.skip("install playwright")
    username=os.getenv("REAL_COMFY_USERNAME","comfy"); password=os.environ["REAL_COMFY_PASSWORD"]
    workflow=os.getenv("REAL_COMFY_WORKFLOW","video_minimax_h3_t2v.json"); expected_nodes=int(os.getenv("REAL_COMFY_EXPECTED_NODES","6"))
    candidates=[os.getenv("BROWSER_EXECUTABLE"),r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    browser_path=next((path for path in candidates if path and Path(path).is_file()),None); assert browser_path,"Chrome/Edge not found"
    auth="Basic "+base64.b64encode(f"{username}:{password}".encode()).decode()
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(executable_path=browser_path,headless=True)
        context=browser.new_context(extra_http_headers={"Authorization":auth},viewport={"width":1600,"height":1000})
        page=context.new_page(); page_errors=[]; script_failures=[]
        page.on("pageerror",lambda error:page_errors.append(str(error)))
        page.on("response",lambda response:script_failures.append((response.status,response.url)) if response.status>=400 and "/assets/" in response.url else None)
        page.goto(url+"/?browser-workflow-test=1",wait_until="domcontentloaded",timeout=120_000)
        page.wait_for_function("window.__COMFY_INITIAL_WORKFLOW_LOADED__ || window.__COMFY_INITIAL_WORKFLOW_ERROR__",timeout=120_000)
        result=page.evaluate("({loaded:window.__COMFY_INITIAL_WORKFLOW_LOADED__,error:window.__COMFY_INITIAL_WORKFLOW_ERROR__,nodes:window.graph?window.graph._nodes.map(n=>({type:n.type,title:n.title})):[],title:document.title,canvas:document.querySelectorAll('canvas').length})")
        page.screenshot(path=str(tmp_path/"real-comfy-workflow.png"),full_page=True); browser.close()
    assert not result["error"] and not page_errors and not script_failures
    assert result["loaded"]=={"name":workflow,"nodeCount":expected_nodes}
    assert result["canvas"]>=1 and "Image to Video (MiniMax H3)" in {node["title"] for node in result["nodes"]}
