#!/usr/bin/env python
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.gui import launch_app

p=argparse.ArgumentParser(); p.add_argument("--workflow-dir",default="workflows"); p.add_argument("--persistent-dir",default="persistent"); p.add_argument("--runtime-root",default=".runtime"); p.add_argument("--share",action="store_true"); p.add_argument("--port",type=int,default=7860)
a=p.parse_args(); launch_app(a.workflow_dir,a.persistent_dir,a.runtime_root,share=a.share,server_port=a.port)
