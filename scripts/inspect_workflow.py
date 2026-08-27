#!/usr/bin/env python
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from bootstrap_core.config import Settings
from bootstrap_core.service import BootstrapService

p=argparse.ArgumentParser(); p.add_argument("workflow"); a=p.parse_args(); path=Path(a.workflow).resolve(); s=BootstrapService(Settings(path.parent,Path("persistent"),Path(".runtime"))); analysis=s.analyze(path); print(json.dumps(analysis.serializable(),indent=2,default=str))
