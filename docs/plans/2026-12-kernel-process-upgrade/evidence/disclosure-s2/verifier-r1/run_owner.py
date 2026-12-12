from __future__ import annotations
import hashlib
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path
project=Path.cwd()
w=project/".evaluation/kernel-process/afkg-disclosure-s2-next/verifier-r1"
e=project/"docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/verifier-r1"
image=w/"source-image"
targets={name:("skills/fairy/scripts/astrofairy/tests","skills/fairy/scripts","test_"+name+".py")for name in ["process_plan","process_interaction","process_work","admission","reconciliation","receipt_golden","cli","process_library","process_contracts","process_disclosure"]}
targets["workflow"]=("dev/tests",".","test_process_workflow.py")
name=sys.argv[1]
for row in json.loads((e/"source-image.json").read_text())["files"]:
    assert hashlib.sha256((project/row["image_path"]).read_bytes()).hexdigest()==row["sha256"]
assert not list(image.rglob("__pycache__"))
assert Path(tempfile.gettempdir()).is_relative_to(w)
assert os.environ["ORT_DISABLE_TELEMETRY"]=="1"and os.environ["PYTHONDONTWRITEBYTECODE"]=="1"
sys.path[:0]=[str(image),str(image/"skills/fairy/scripts")]
os.environ["PYTHONPATH"]=os.pathsep.join([str(image),str(image/"skills/fairy/scripts")])
args=[str(image/p)for p in targets[name][:2]]+[targets[name][2]]
sys.argv=["dev.run_tests",*args]
status=0
try:
    runpy.run_module("dev.run_tests",run_name="__main__")
except SystemExit as error:
    status=error.code if isinstance(error.code,int)else 1
except BaseException:
    status=1
    raise
finally:
    imports=[]
    for key,module in sorted(sys.modules.items()):
        if key=="dev"or key.startswith(("dev.","astrofairy")):
            source=getattr(module,"__file__",None)
            if source:
                p=Path(source)
                assert p.is_relative_to(image),(key,"module outside exact image")
                imports.append({"module":key,"path":str(p.relative_to(project)),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    from astrofairy._graph import model_identity
    record={"target":name,"native_entry":"dev.run_tests","native_args":[str(Path(p).relative_to(project))if Path(p).is_absolute()else p for p in args],"exit":status,"actual_imports":imports,"host_cwd":"AstroFairy","native_CLI_cwd_if_used":"Original helper ROOT inside this owned source-image, not the live repository cwd","temp_root":str(Path(tempfile.gettempdir()).relative_to(project)),"model_identity_actual":model_identity(),"ORT_DISABLE_TELEMETRY":os.environ["ORT_DISABLE_TELEMETRY"],"PYTHONDONTWRITEBYTECODE":os.environ["PYTHONDONTWRITEBYTECODE"],"limits":"Coordinator import origin+native argv/source observations, not per-child syscall or all third-party/native effects proof"}
    with(e/(name+"-origins.json")).open("x")as f:f.write(json.dumps(record,indent=2)+"\n")
raise SystemExit(status)
