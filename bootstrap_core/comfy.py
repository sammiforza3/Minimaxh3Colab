from pathlib import Path
from urllib.parse import urlparse
import os,socket,subprocess,sys,time
from .errors import BootstrapError

def run(args,cwd=None,env=None,progress=None):
    progress=progress or (lambda message:None); merged=os.environ.copy(); merged.update(env or {})
    progress("[COMMAND] " + " ".join(map(str,args)) + (f"  (cwd={cwd})" if cwd else ""))
    process=subprocess.Popen(args,cwd=cwd,env=merged,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
    assert process.stdout
    for line in process.stdout:
        line=line.rstrip()
        if line: progress("[SUBPROCESS] "+line)
    code=process.wait()
    if code: progress(f"[COMMAND] FAILED with exit code {code}"); raise subprocess.CalledProcessError(code,args)
    progress("[COMMAND] Completed successfully")
def install_comfy(comfy_dir: Path,ref="master",progress=None):
    progress=progress or (lambda message:None)
    comfy_dir=Path(comfy_dir)
    if not (comfy_dir/".git").exists():
        progress(f"[COMFYUI] Repository missing; cloning into {comfy_dir}"); run(["git","clone","--filter=blob:none","https://github.com/Comfy-Org/ComfyUI.git",str(comfy_dir)],progress=progress)
    else: progress(f"[COMFYUI] Existing repository found at {comfy_dir}; updating safely")
    run(["git","fetch","origin",ref,"--depth=1"],comfy_dir,progress=progress); run(["git","checkout","--detach","FETCH_HEAD"],comfy_dir,progress=progress)
    progress("[COMFYUI] Installing Python requirements; this can take several minutes")
    run([sys.executable,"-m","pip","install","-r",str(comfy_dir/"requirements.txt")],progress=progress)
    return subprocess.check_output(["git","rev-parse","HEAD"],cwd=comfy_dir,text=True).strip()
def install_nodes(comfy_dir: Path,nodes,progress=None):
    progress=progress or (lambda message:None)
    installed=[]
    for node in nodes:
        if not node.repo: continue
        if not node.repo.startswith("https://github.com/"): raise BootstrapError("Refusing non-trusted custom-node source")
        name=node.package_name or Path(urlparse(node.repo).path).stem; target=Path(comfy_dir,"custom_nodes",name)
        progress(f"[NODES] Processing {name} from {node.repo}")
        if not (target/".git").exists(): run(["git","clone","--filter=blob:none",node.repo,str(target)],progress=progress)
        else: progress(f"[NODES] Repository already present: {target}")
        if node.commit: run(["git","fetch","origin",node.commit,"--depth=1"],target,progress=progress); run(["git","checkout","--detach",node.commit],target,progress=progress)
        req=target/"requirements.txt"
        if req.is_file(): progress(f"[NODES] Installing requirements for {name}"); run([sys.executable,"-m","pip","install","-r",str(req)],progress=progress)
        else: progress(f"[NODES] No requirements.txt for {name}")
        installed.append(name)
    return installed
def port_open(port):
    with socket.socket() as sock: return sock.connect_ex(("127.0.0.1",port))==0
def start_comfy(comfy_dir: Path,port=8188,fast_disk=True,log_path=None,progress=None):
    progress=progress or (lambda message:None)
    if port_open(port): progress(f"[SERVER] Port {port} already healthy; reusing running ComfyUI"); return None
    log_path=Path(log_path or Path(comfy_dir,"comfyui.log")); log_path.parent.mkdir(parents=True,exist_ok=True); log=log_path.open("a",encoding="utf-8")
    args=[sys.executable,"main.py","--listen","0.0.0.0","--port",str(port)]+(["--fast-disk"] if fast_disk else [])
    process=subprocess.Popen(args,cwd=comfy_dir,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    progress(f"[SERVER] PID {process.pid}; command: {' '.join(args)}; log: {log_path}")
    for second in range(90):
        if port_open(port): progress(f"[SERVER] Health check PASS after {second+1}s"); return process
        if process.poll() is not None:
            progress(f"[SERVER] Process exited early with code {process.returncode}"); break
        if second==0 or (second+1)%5==0: progress(f"[SERVER] Waiting for port {port}... {second+1}/90 seconds")
        time.sleep(1)
    if log_path.is_file():
        for line in log_path.read_text(errors="replace").splitlines()[-40:]: progress("[SERVER LOG] "+line)
    raise BootstrapError("ComfyUI failed to start; inspect server log")
