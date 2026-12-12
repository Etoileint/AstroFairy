from __future__ import annotations
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
project=Path.cwd()
w=project/".evaluation/kernel-process/afkg-disclosure-s2-next/verifier-r1"
e=project/"docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/verifier-r1"
label=sys.argv[1];argv=sys.argv[2:]
assert argv[:2]==[".evaluation/kernel-process/afkg-20261209/env/bin/python","-B"]
assert hashlib.sha256((project/argv[0]).read_bytes()).hexdigest()=="c80c9a46fe45ce2d59494029216bbb0e19935b2640e51978ffd7573137067194"
for row in json.loads((e/"source-image.json").read_text())["files"]:
    assert hashlib.sha256((project/row["image_path"]).read_bytes()).hexdigest()==row["sha256"]
env=os.environ.copy();removed={}
for name in ["ASTROFAIRY_TEST_E5"]:
    removed[name]=name in env
    env.pop(name,None)
env.update(TMPDIR=str(w.relative_to(project)/"tmp"),PYTHONDONTWRITEBYTECODE="1",ORT_DISABLE_TELEMETRY="1",ASTROFAIRY_MODEL_CACHE=str(w.relative_to(project)/"model-cache"),MYPYPATH=os.pathsep.join([str(w/"source-image/skills/fairy/scripts"),str(w/"source-image")]))
start=datetime.datetime.now(datetime.UTC).isoformat();clock=time.monotonic()
try:
    r=subprocess.run(argv,env=env,capture_output=True,timeout=600,check=False)
    code=r.returncode;out=r.stdout;err=r.stderr;timeout=False
except subprocess.TimeoutExpired as error:
    code=None;out=error.stdout or b"";err=error.stderr or b"";timeout=True
end=datetime.datetime.now(datetime.UTC).isoformat()
def project_text(raw):
    s=raw.decode(errors="replace").replace(str(project),"<PROJECT_ROOT>")
    s=re.sub(r"/home/[^\s\"'<>]+","<PROVIDER_PATH>",s)
    return re.sub(r'(File )"(/[^"<>]+)"',lambda m:m.group(1)+'"<STDLIB_OR_PROVIDER_PATH>"',s)
for name,b in [("stdout",out),("stderr",err)]:
    with(w/(label+"."+name)).open("xb")as f:f.write(b)
    with(e/(label+"."+name+".txt")).open("x")as f:f.write(project_text(b))
record={"label":label,"argv":argv,"host_cwd":"AstroFairy","input_manifest_sha256":"5ba282451db12b5a56bda025ae8f64af7651b677ebb4614fb0459bde779a3f81","source_image":str((e/"source-image.json").relative_to(project)),"source_image_sha256":hashlib.sha256((e/"source-image.json").read_bytes()).hexdigest(),"started_at_utc":start,"ended_at_utc":end,"elapsed_seconds":time.monotonic()-clock,"exit":code,"timeout":timeout,"timeout_seconds":600,"environment_overrides":{k:env[k].replace(str(project),"<PROJECT_ROOT>")for k in ["TMPDIR","PYTHONDONTWRITEBYTECODE","ORT_DISABLE_TELEMETRY","ASTROFAIRY_MODEL_CACHE","MYPYPATH"]},"removed_flag_presence":removed,"raw_private_prefix":str(w.relative_to(project)/label),"stdout_sha256":hashlib.sha256(out).hexdigest(),"stderr_sha256":hashlib.sha256(err).hexdigest(),"public_projection":"Project/provider/stdlib aliases; full raw saved before projection; no arbitrary full environment values captured"}
with(e/(label+"-run.json")).open("x")as f:f.write(json.dumps(record,indent=2)+"\n")
print("ACTUAL_RUN",json.dumps(record),flush=True)
print("ACTUAL_OUTPUT_SUMMARY",project_text(out)[-1800:],project_text(err)[-2200:],flush=True)
raise SystemExit(124 if timeout else code)
