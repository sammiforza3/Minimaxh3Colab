from pathlib import Path
from urllib.parse import urlparse
import os,socket,subprocess,sys,time
from .errors import BootstrapError

def run(args,cwd=None,env=None):
    merged=os.environ.copy(); merged.update(env or {}); subprocess.run(args,cwd=cwd,env=merged,check=True)
def install_comfy(comfy_dir: Path,ref="master"):
    comfy_dir=Path(comfy_dir)
    if not (comfy_dir/".git").exists(): run(["git","clone","--filter=blob:none","https://github.com/Comfy-Org/ComfyUI.git",str(comfy_dir)])
    run(["git","fetch","origin",ref,"--depth=1"],comfy_dir); run(["git","checkout","--detach","FETCH_HEAD"],comfy_dir)
    run([sys.executable,"-m","pip","install","-r",str(comfy_dir/"requirements.txt")])
    return subprocess.check_output(["git","rev-parse","HEAD"],cwd=comfy_dir,text=True).strip()
def install_nodes(comfy_dir: Path,nodes):
    installed=[]
    for node in nodes:
        if not node.repo: continue
        if not node.repo.startswith("https://github.com/"): raise BootstrapError("Refusing non-trusted custom-node source")
        name=node.package_name or Path(urlparse(node.repo).path).stem; target=Path(comfy_dir,"custom_nodes",name)
        if not (target/".git").exists(): run(["git","clone","--filter=blob:none",node.repo,str(target)])
        if node.commit: run(["git","fetch","origin",node.commit,"--depth=1"],target); run(["git","checkout","--detach",node.commit],target)
        req=target/"requirements.txt"
        if req.is_file(): run([sys.executable,"-m","pip","install","-r",str(req)])
        installed.append(name)
    return installed
def port_open(port):
    with socket.socket() as sock: return sock.connect_ex(("127.0.0.1",port))==0
def start_comfy(comfy_dir: Path,port=8188,fast_disk=True,log_path=None):
    if port_open(port): return None
    log_path=Path(log_path or Path(comfy_dir,"comfyui.log")); log_path.parent.mkdir(parents=True,exist_ok=True); log=log_path.open("a",encoding="utf-8")
    args=[sys.executable,"main.py","--listen","0.0.0.0","--port",str(port)]+(["--fast-disk"] if fast_disk else [])
    process=subprocess.Popen(args,cwd=comfy_dir,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    for _ in range(90):
        if port_open(port): return process
        if process.poll() is not None: break
        time.sleep(1)
    raise BootstrapError("ComfyUI failed to start; inspect server log")
