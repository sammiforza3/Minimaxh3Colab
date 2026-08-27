from pathlib import Path
import re,subprocess,time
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
