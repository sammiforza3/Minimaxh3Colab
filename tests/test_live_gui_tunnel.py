"""Opt-in, real Internet E2E test for the exact browser-to-GUI tunnel chain."""
import asyncio, gzip, os, platform, re, socket, subprocess, sys, time
from pathlib import Path

import pytest
import requests
from aiohttp import ClientSession


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_port(port, timeout=20):
    deadline=time.time()+timeout
    while time.time()<deadline:
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1",port))==0: return
        time.sleep(.1)
    raise AssertionError(f"port {port} did not open")


def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try: process.wait(timeout=8)
        except subprocess.TimeoutExpired: process.kill()


async def websocket_check(url, cookie):
    async with ClientSession(headers={"Cookie":cookie}) as client:
        async with client.ws_connect(url.replace("https://","wss://")+"/ws",timeout=20) as ws:
            await ws.send_str("gui-live-check")
            message=await ws.receive(timeout=20)
            assert message.data=="echo:gui-live-check"


@pytest.mark.network
def test_real_cloudflare_login_assets_and_websocket(tmp_path):
    if os.getenv("RUN_TUNNEL_TESTS")!="1": pytest.skip("set RUN_TUNNEL_TESTS=1")
    upstream_port,proxy_port=free_port(),free_port()
    upstream_code=r'''
import gzip,os
from aiohttp import web
async def root(r): return web.Response(text="<html><body><div id='splash'>COMFY LOADING</div><script src='/app.js'></script></body></html>",content_type="text/html")
async def asset(r):
    js=b"(async()=>{let s=await fetch('/system_stats');if(!s.ok)throw Error('stats');let w=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/ws');w.onopen=()=>w.send('browser');w.onmessage=e=>{if(e.data==='echo:browser')document.querySelector('#splash').textContent='COMFY GUI READY'}})()"
    return web.Response(body=gzip.compress(js),headers={"Content-Encoding":"gzip","Content-Type":"application/javascript"})
async def stats(r): return web.json_response({"system":{"os":"test"}})
async def objects(r): return web.json_response({"TestNode":{"input":{}}})
async def ws(r):
    out=web.WebSocketResponse(); await out.prepare(r)
    async for msg in out: await out.send_str("echo:"+msg.data)
    return out
app=web.Application(); app.router.add_get('/',root); app.router.add_get('/app.js',asset); app.router.add_get('/system_stats',stats); app.router.add_get('/object_info',objects); app.router.add_get('/ws',ws)
web.run_app(app,host='127.0.0.1',port=int(os.environ['UPSTREAM_PORT']),print=None,access_log=None)
'''
    env=os.environ.copy(); env["UPSTREAM_PORT"]=str(upstream_port)
    upstream=subprocess.Popen([sys.executable,"-c",upstream_code],env=env)
    proxy=None; cloudflare=None
    try:
        wait_port(upstream_port)
        env.update(COMFY_AUTH_USERNAME="comfy",COMFY_AUTH_PASSWORD="live-secret",
                   COMFY_AUTH_SESSION_TOKEN="live-session",COMFY_UPSTREAM_PORT=str(upstream_port),COMFY_PROXY_PORT=str(proxy_port))
        proxy_log=(tmp_path/"proxy.log").open("w")
        proxy=subprocess.Popen([sys.executable,str(Path("bootstrap_core/auth_proxy.py").resolve())],env=env,stdout=proxy_log,stderr=subprocess.STDOUT)
        wait_port(proxy_port)
        suffix=".exe" if platform.system()=="Windows" else ""
        binary=tmp_path/f"cloudflared{suffix}"
        arch="windows-amd64.exe" if platform.system()=="Windows" else "linux-amd64"
        response=requests.get(f"https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-{arch}",timeout=120)
        response.raise_for_status(); binary.write_bytes(response.content)
        if not suffix: binary.chmod(0o755)
        tunnel_log_path=tmp_path/"cloudflare.log"; tunnel_log=tunnel_log_path.open("w")
        cloudflare=subprocess.Popen([str(binary),"tunnel","--url",f"http://127.0.0.1:{proxy_port}","--no-autoupdate"],stdout=tunnel_log,stderr=subprocess.STDOUT)
        url=None
        for _ in range(90):
            time.sleep(1); match=re.search(r"https://[a-z0-9-]+\.trycloudflare\.com",tunnel_log_path.read_text(errors="replace"))
            if match: url=match.group(0); break
            if cloudflare.poll() is not None: break
        assert url, tunnel_log_path.read_text(errors="replace")[-4000:]
        session=requests.Session(); login=None; last_error=None
        for _ in range(60):
            try:
                login=session.get(url+"/",timeout=10)
                if login.status_code==200: break
            except requests.RequestException as error: last_error=error
            time.sleep(1)
        assert login is not None and login.status_code==200, f"public URL never became reachable: {last_error}"
        assert "Private ComfyUI" in login.text
        signed=session.post(url+"/__auth_login",data={"username":"comfy","password":"live-secret"},timeout=30)
        assert signed.status_code==200 and "COMFY LOADING" in signed.text
        asset=session.get(url+"/app.js",timeout=30); assert asset.status_code==200 and b"WebSocket" in asset.content
        cookie="comfy_session="+session.cookies["comfy_session"]
        asyncio.run(websocket_check(url,cookie))
        from playwright.sync_api import sync_playwright
        browser_path=next((p for p in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"] if Path(p).is_file()),None)
        assert browser_path,"Chrome or Edge is required for the rendered-GUI test"
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(executable_path=browser_path,headless=True)
            page=browser.new_page(); page.goto(url,wait_until="domcontentloaded",timeout=60_000)
            page.get_by_label("Username").fill("comfy"); page.get_by_label("Password").fill("live-secret"); page.get_by_role("button",name="SIGN IN").click()
            page.get_by_text("COMFY GUI READY").wait_for(timeout=60_000)
            assert page.locator("#splash").inner_text()=="COMFY GUI READY"
            browser.close()
    finally:
        stop(cloudflare); stop(proxy); stop(upstream)
