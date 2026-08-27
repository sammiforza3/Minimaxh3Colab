from pathlib import Path
import os,re,subprocess,tarfile,time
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
        if match: progress(f"[TUNNEL] Public URL ready: {match.group(0)}"); return process,match.group(0)
        if process.poll() is not None: break
        if (second+1)%5==0: progress(f"[TUNNEL] Still waiting... {second+1}/45 seconds")
    for line in log_path.read_text(errors="replace").splitlines()[-30:]: progress("[TUNNEL LOG] "+line)
    raise BootstrapError("Cloudflare tunnel failed; ComfyUI remains alive locally")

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
