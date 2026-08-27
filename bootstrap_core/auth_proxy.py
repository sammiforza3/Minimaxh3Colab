"""Small Basic-Auth reverse proxy for ComfyUI HTTP and WebSocket traffic."""
import asyncio,base64,hmac,html,json,os
from aiohttp import ClientSession,ClientTimeout,WSMsgType,web

HOP={"connection","keep-alive","proxy-authenticate","proxy-authorization","te","trailers","transfer-encoding","upgrade"}

def authorized(request):
    session=request.cookies.get("comfy_session","")
    expected_session=os.environ.get("COMFY_AUTH_SESSION_TOKEN","")
    if session and expected_session and hmac.compare_digest(session,expected_session): return True
    # Retain Basic parsing only for API clients; browsers use the cookie login.
    header=request.headers.get("Authorization","")
    if not header.startswith("Basic "): return False
    try: decoded=base64.b64decode(header[6:],validate=True).decode("utf-8")
    except Exception: return False
    expected=os.environ["COMFY_AUTH_USERNAME"]+":"+os.environ["COMFY_AUTH_PASSWORD"]
    return hmac.compare_digest(decoded,expected)

def login_page(error=""):
    error_html=f"<p style='color:#fca5a5;font-weight:700'>{html.escape(error)}</p>" if error else ""
    body=f"""<!doctype html><html><head><meta charset='utf-8'><title>Private ComfyUI Login</title></head><body style='margin:0;background:#111827;color:white;font-family:system-ui;display:grid;place-items:center;min-height:100vh'><form method='post' action='/__auth_login' style='width:min(420px,90vw);background:#1f2937;padding:32px;border:3px solid #f59e0b;border-radius:16px'><h1 style='color:#fbbf24'>Private ComfyUI</h1>{error_html}<label>Username<input name='username' autocomplete='username' autofocus style='box-sizing:border-box;width:100%;padding:12px;margin:8px 0 18px'></label><label>Password<input name='password' type='password' autocomplete='current-password' style='box-sizing:border-box;width:100%;padding:12px;margin:8px 0 22px'></label><button type='submit' style='width:100%;padding:13px;background:#16a34a;color:white;border:0;border-radius:8px;font-weight:800'>SIGN IN</button></form></body></html>"""
    return web.Response(text=body,content_type="text/html",headers={"Cache-Control":"no-store"})

async def login(request):
    data=await request.post(); username=str(data.get("username","")); password=str(data.get("password",""))
    if not (hmac.compare_digest(username,os.environ["COMFY_AUTH_USERNAME"]) and hmac.compare_digest(password,os.environ["COMFY_AUTH_PASSWORD"])):
        print("[AUTH] Failed login",flush=True); return login_page("Invalid username or password")
    print("[AUTH] Successful login; secure session cookie issued",flush=True)
    response=web.HTTPFound("/"); response.set_cookie("comfy_session",os.environ["COMFY_AUTH_SESSION_TOKEN"],httponly=True,secure=True,samesite="Lax",path="/"); raise response

async def pump(source,target):
    async for message in source:
        if message.type==WSMsgType.TEXT: await target.send_str(message.data)
        elif message.type==WSMsgType.BINARY: await target.send_bytes(message.data)
        elif message.type==WSMsgType.PING: await target.ping(message.data)
        elif message.type==WSMsgType.PONG: await target.pong(message.data)
        elif message.type in {WSMsgType.CLOSE,WSMsgType.CLOSED,WSMsgType.ERROR}: break

async def proxy(request):
    if not authorized(request):
        print(f"[PROXY] UNAUTHORIZED {request.method} {request.path}",flush=True); return login_page()
    upstream_port=os.environ.get('COMFY_UPSTREAM_PORT','8188'); upstream_origin=f"http://127.0.0.1:{upstream_port}"
    upstream=f"{upstream_origin}{request.rel_url}"
    headers={k:v for k,v in request.headers.items() if k.lower() not in HOP|{"host","authorization","content-length"}}
    # ComfyUI intentionally rejects browser requests when Origin/Host differ
    # (DNS-rebinding protection). A reverse proxy must present its local origin
    # upstream; otherwise the HTML loads but JS modules and WebSockets get 403.
    for key in list(headers):
        lower=key.lower()
        if lower=="origin": headers[key]=upstream_origin
        elif lower=="referer": headers[key]=upstream_origin+"/"
    initial_workflow=os.environ.get("COMFY_INITIAL_WORKFLOW","").strip()
    if request.path=="/" and initial_workflow: headers.pop("Accept-Encoding",None); headers.pop("accept-encoding",None)
    timeout=ClientTimeout(total=None,sock_connect=30,sock_read=None)
    # Preserve compressed response bytes exactly. With auto_decompress=True,
    # aiohttp expands gzip/br but leaves Content-Encoding in response.headers,
    # which makes browsers reject ComfyUI's JS/CSS payloads.
    async with ClientSession(timeout=timeout,auto_decompress=False) as session:
        if request.headers.get("Upgrade","").lower()=="websocket":
            print(f"[PROXY] WEBSOCKET {request.path_qs}",flush=True)
            downstream=web.WebSocketResponse(heartbeat=30); await downstream.prepare(request)
            async with session.ws_connect(upstream,headers=headers,heartbeat=30,max_msg_size=0) as upstream_ws:
                tasks=[asyncio.create_task(pump(downstream,upstream_ws)),asyncio.create_task(pump(upstream_ws,downstream))]
                done,pending=await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
                for task in pending: task.cancel()
            await downstream.close(); print(f"[PROXY] WEBSOCKET CLOSED {request.path}",flush=True); return downstream
        body=await request.read()
        async with session.request(request.method,upstream,headers=headers,data=body,allow_redirects=False) as response:
            print(f"[PROXY] {request.method} {request.path_qs} -> {response.status}",flush=True)
            response_headers={k:v for k,v in response.headers.items() if k.lower() not in HOP|{"content-length"}}
            if request.method=="GET" and request.path=="/" and initial_workflow and response.status==200:
                page=await response.read(); marker=b"</body>"
                workflow_path="workflows%2F"+initial_workflow.replace("%","%25").replace("/","%2F")
                script=("<script>(async()=>{try{window.__COMFY_INITIAL_WORKFLOW_STATUS__='Waiting for ComfyUI frontend';"
                        "for(let i=0;i<9000&&!(window.app&&window.graph&&typeof window.app.loadGraphData==='function');i++){if(i%50===0)console.info('[BOOTSTRAP] Waiting for slow ComfyUI frontend',i/10+'s');await new Promise(r=>setTimeout(r,100));}"
                        "if(!(window.app&&window.graph))throw Error('ComfyUI app did not initialize');"
                        "window.__COMFY_INITIAL_WORKFLOW_STATUS__='Loading registered workflow';"
                        f"let response=await fetch('/userdata/{workflow_path}',{{cache:'no-store'}});if(!response.ok)throw Error('workflow HTTP '+response.status);"
                        "let data=await response.json();await window.app.loadGraphData(data);await new Promise(r=>setTimeout(r,500));"
                        f"window.__COMFY_INITIAL_WORKFLOW_LOADED__={{name:{json.dumps(initial_workflow)},nodeCount:window.graph._nodes.length}};"
                        "window.__COMFY_INITIAL_WORKFLOW_STATUS__='Loaded';"
                        f"document.title={json.dumps(initial_workflow)}+' - ComfyUI';console.info('[BOOTSTRAP] Initial workflow loaded',window.__COMFY_INITIAL_WORKFLOW_LOADED__);"
                        "}catch(error){window.__COMFY_INITIAL_WORKFLOW_STATUS__='Failed';window.__COMFY_INITIAL_WORKFLOW_ERROR__=String(error);console.error('[BOOTSTRAP] Initial workflow failed',error)}})()</script>").encode()
                page=page.replace(marker,script+marker,1) if marker in page else page+script
                response_headers["Cache-Control"]="no-store"
                return web.Response(body=page,status=response.status,headers=response_headers)
            downstream=web.StreamResponse(status=response.status,reason=response.reason,headers=response_headers); await downstream.prepare(request)
            async for chunk in response.content.iter_chunked(1024*1024): await downstream.write(chunk)
            await downstream.write_eof(); return downstream

def create_app():
    for key in ["COMFY_AUTH_USERNAME","COMFY_AUTH_PASSWORD","COMFY_AUTH_SESSION_TOKEN"]:
        if not os.environ.get(key): raise RuntimeError(f"Missing {key}")
    app=web.Application(client_max_size=1024**3); app.router.add_post("/__auth_login",login); app.router.add_route("*","/{path:.*}",proxy)
    return app

def main():
    app=create_app()
    web.run_app(app,host="127.0.0.1",port=int(os.environ.get("COMFY_PROXY_PORT","8190")),print=None,access_log=None)

if __name__=="__main__": main()
