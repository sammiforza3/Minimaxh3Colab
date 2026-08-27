from pathlib import Path
import os,re,secrets,socket,subprocess,sys,tarfile,time
import requests
from .errors import BootstrapError

def start_cloudflare(port: int, runtime_root: Path, progress=None):
    progress=progress or (lambda message:None); runtime_root=Path(runtime_root); binary=runtime_root/"cloudflared"; log_path=runtime_root/"logs"/"cloudflared.log"
    runtime_root.mkdir(parents=True,exist_ok=True); log_path.parent.mkdir(parents=True,exist_ok=True)
    if not binary.is_file():
        progress("[TUNNEL] Downloading Cloudflare tunnel client")
        response=requests.get("https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",timeout=120); response.raise_for_status(); binary.write_bytes(response.content); binary.chmod(0o755)
    else: progress(f"[TUNNEL] Reusing {binary}")
    log=log_path.open("w",encoding="utf-8"); process=subprocess.Popen([str(binary),"tunnel","--url",f"http://127.0.0.1:{port}","--no-autoupdate"],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    progress(f"[TUNNEL] PID {process.pid}; waiting for public URL")
    for second in range(45):
        time.sleep(1); text=log_path.read_text(errors="replace"); match=re.search(r"https://[a-z0-9-]+\.trycloudflare\.com",text)
        if match:
            url=match.group(0); progress(f"[TUNNEL] URL allocated: {url}; waiting for DNS and HTTPS readiness")
            last_error=None
            for readiness_second in range(60):
                try:
                    probe=requests.get(url,timeout=10,allow_redirects=False)
                    if getattr(probe,"status_code",503)<500:
                        progress(f"[TUNNEL] Public URL reachable after {readiness_second+1}s: {url}")
                        return process,url
                    last_error=f"HTTP {probe.status_code}"
                except requests.RequestException as error: last_error=f"{type(error).__name__}: {error}"
                if process.poll() is not None: break
                if readiness_second==0 or (readiness_second+1)%5==0: progress(f"[TUNNEL] DNS/HTTPS not ready yet... {readiness_second+1}/60 seconds ({last_error})")
                time.sleep(1)
            raise BootstrapError(f"Cloudflare allocated {url}, but DNS/HTTPS never became reachable ({last_error})")
        if process.poll() is not None: break
        if (second+1)%5==0: progress(f"[TUNNEL] Still waiting... {second+1}/45 seconds")
    for line in log_path.read_text(errors="replace").splitlines()[-30:]: progress("[TUNNEL LOG] "+line)
    raise BootstrapError("Cloudflare tunnel failed; ComfyUI remains alive locally")

def _port_open(port):
    with socket.socket() as sock: return sock.connect_ex(("127.0.0.1",port))==0

def _free_proxy_port(preferred):
    """Avoid silently attaching a new tunnel to a stale proxy after cell reruns."""
    with socket.socket() as sock:
        try: sock.bind(("127.0.0.1",preferred)); return preferred
        except OSError: pass
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0)); return sock.getsockname()[1]

def verify_public_comfy(url: str, username: str, password: str, progress=None, attempts=12):
    """Prove that the authenticated public route reaches ComfyUI, not just the proxy."""
    progress=progress or (lambda message:None); auth=(username,password); last_error=None
    for attempt in range(attempts):
        try:
            root=requests.get(url+"/",auth=auth,timeout=20,headers={"Cache-Control":"no-cache"})
            stats=requests.get(url+"/system_stats",auth=auth,timeout=20,headers={"Cache-Control":"no-cache"})
            objects=requests.get(url+"/object_info",auth=auth,timeout=45,headers={"Cache-Control":"no-cache"})
            if root.status_code!=200: raise BootstrapError(f"GUI root returned HTTP {root.status_code}")
            if stats.status_code!=200: raise BootstrapError(f"ComfyUI /system_stats returned HTTP {stats.status_code}")
            if objects.status_code!=200: raise BootstrapError(f"ComfyUI /object_info returned HTTP {objects.status_code}")
            stats.json(); objects.json()
            progress(f"[GUI CHECK] PASS: HTML, /system_stats and /object_info work through authenticated HTTPS ({len(objects.content)/1024**2:.1f} MB object metadata)")
            return
        except Exception as error:
            last_error=f"{type(error).__name__}: {error}"
            progress(f"[GUI CHECK] Attempt {attempt+1}/{attempts} failed: {last_error}")
            if attempt+1<attempts: time.sleep(3)
    raise BootstrapError(f"The tunnel is online but the ComfyUI GUI path failed validation: {last_error}")

def start_password_protected_cloudflare(comfy_port: int, runtime_root: Path, username: str, password: str, progress=None, proxy_port=8190,initial_workflow=None):
    progress=progress or (lambda message:None); runtime_root=Path(runtime_root); log_path=runtime_root/"logs"/"auth_proxy.log"; log_path.parent.mkdir(parents=True,exist_ok=True)
    if not username or not password: raise BootstrapError("Proxy username/password cannot be empty")
    selected_proxy_port=_free_proxy_port(proxy_port)
    if selected_proxy_port!=proxy_port: progress(f"[AUTH PROXY] Port {proxy_port} belongs to a previous process; using fresh port {selected_proxy_port}")
    proxy_port=selected_proxy_port
    env=os.environ.copy(); env.update(COMFY_AUTH_USERNAME=username,COMFY_AUTH_PASSWORD=password,COMFY_AUTH_SESSION_TOKEN=secrets.token_urlsafe(32),COMFY_UPSTREAM_PORT=str(comfy_port),COMFY_PROXY_PORT=str(proxy_port),COMFY_INITIAL_WORKFLOW=str(initial_workflow or ""))
    proxy_script=Path(__file__).with_name("auth_proxy.py"); log=log_path.open("w",encoding="utf-8")
    proxy_process=subprocess.Popen([sys.executable,str(proxy_script)],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    progress(f"[AUTH PROXY] PID {proxy_process.pid}; listening only on 127.0.0.1:{proxy_port}")
    for second in range(30):
        if proxy_process.poll() is not None: break
        if _port_open(proxy_port): break
        time.sleep(1)
    else: raise BootstrapError("Authenticated proxy did not become ready")
    if not _port_open(proxy_port):
        for line in log_path.read_text(errors="replace").splitlines()[-30:]: progress("[AUTH PROXY LOG] "+line)
        raise BootstrapError("Authenticated proxy failed to start")
    progress("[AUTH PROXY] Ready; browser login creates one secure HttpOnly session cookie for HTTP and WebSocket traffic")
    tunnel_process,url=start_cloudflare(proxy_port,runtime_root,progress)
    progress("[SECURITY] Cloudflare points to the password proxy, never directly to ComfyUI")
    verify_public_comfy(url,username,password,progress)
    return proxy_process,tunnel_process,url

def start_ngrok_google_oauth(port: int, runtime_root: Path, allowed_email: str, authtoken: str|None=None, progress=None):
    progress=progress or (lambda message:None); runtime_root=Path(runtime_root); log_path=runtime_root/"logs"/"ngrok.log"; policy_path=runtime_root/"ngrok_oauth_policy.yml"; binary=runtime_root/"ngrok"
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",allowed_email or ""): raise BootstrapError("A valid Google email is required for private ngrok OAuth access")
    token=(authtoken or os.environ.get("NGROK_AUTHTOKEN") or "").strip()
    if not token: raise BootstrapError("NGROK_AUTHTOKEN is missing; add it to Colab Secrets")
    log_path.parent.mkdir(parents=True,exist_ok=True)
    if not binary.is_file():
        progress("[TUNNEL] Downloading ngrok agent")
        archive=runtime_root/"ngrok.tgz"; response=requests.get("https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-amd64.tgz",timeout=120); response.raise_for_status(); archive.write_bytes(response.content)
        with tarfile.open(archive,"r:gz") as bundle: bundle.extract("ngrok",path=runtime_root)
        binary.chmod(0o755); archive.unlink(missing_ok=True)
    # Email is validated above. The token stays in the child environment, never in argv/policy/log.
    escaped_email=allowed_email.replace("'","''")
    policy_path.write_text("on_http_request:\n  - actions:\n      - type: oauth\n        config:\n          provider: google\n  - expressions:\n      - \"!(actions.ngrok.oauth.identity.email in ['"+escaped_email+"'])\"\n    actions:\n      - type: deny\n",encoding="utf-8")
    env=os.environ.copy(); env["NGROK_AUTHTOKEN"]=token; log=log_path.open("w",encoding="utf-8")
    process=subprocess.Popen([str(binary),"http",str(port),"--traffic-policy-file",str(policy_path),"--log","stdout"],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    progress(f"[TUNNEL] ngrok Google OAuth enabled; only {allowed_email} is authorized")
    for second in range(60):
        time.sleep(1); text=log_path.read_text(errors="replace"); match=re.search(r"https://[a-z0-9-]+\.ngrok(?:-free)?\.app",text)
        if match: progress(f"[TUNNEL] Authenticated private URL ready: {match.group(0)}"); return process,match.group(0)
        if process.poll() is not None: break
        if (second+1)%5==0: progress(f"[TUNNEL] Waiting for authenticated endpoint... {second+1}/60 seconds")
    for line in log_path.read_text(errors="replace").splitlines()[-30:]: progress("[NGROK LOG] "+line)
    raise BootstrapError("ngrok OAuth tunnel failed; ComfyUI remains alive locally")
