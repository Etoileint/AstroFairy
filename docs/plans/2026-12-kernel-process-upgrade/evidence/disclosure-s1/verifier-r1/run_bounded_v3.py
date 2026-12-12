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
e=project/"docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/verifier-r1"
w=project/".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1"
label=sys.argv[1]
argv=sys.argv[2:]
assert argv[:2]==[".evaluation/kernel-process/afkg-20261209/env/bin/python","-B"]
assert hashlib.sha256((project/argv[0]).read_bytes()).hexdigest()=="c80c9a46fe45ce2d59494029216bbb0e19935b2640e51978ffd7573137067194"
image=w/"source-image-v3"
for row in json.loads((e/"source-image-v3.json").read_text())["files"]:
    assert hashlib.sha256((project/row["image_path"]).read_bytes()).hexdigest()==row["sha256"]
env=os.environ.copy()
env.update(TMPDIR=str(w.relative_to(project)/"tmp"),ORT_DISABLE_TELEMETRY="1",ASTROFAIRY_MODEL_CACHE=str(w.relative_to(project)/"model-cache"),MYPYPATH=os.pathsep.join([str(image/"skills/fairy/scripts"),str(image)]))
stdin_path=env.pop("VERIFIER_STDIN_SOURCE",None)
stdin=None if stdin_path is None else Path(stdin_path).read_bytes()
start=datetime.datetime.now(datetime.UTC).isoformat();clock=time.monotonic()
try:
    result=subprocess.run(argv,env=env,input=stdin,capture_output=True,timeout=600,check=False)
    code=result.returncode;stdout=result.stdout;stderr=result.stderr;timed_out=False
except subprocess.TimeoutExpired as error:
    code=None;stdout=error.stdout or b"";stderr=error.stderr or b"";timed_out=True
end=datetime.datetime.now(datetime.UTC).isoformat()
def render(raw):
    text=raw.decode(errors="replace").replace(str(project),"<PROJECT_ROOT>")
    text=re.sub(r"/home/[^\s\"'<>]+","<PROVIDER_PATH>",text)
    return re.sub(r'(File )"(/[^"<>]+)"',lambda m:m.group(1)+'"<STDLIB_OR_PROVIDER_PATH>"',text)
for stream,raw in [("stdout",stdout),("stderr",stderr)]:
    with(w/(label+"."+stream)).open("xb")as f:f.write(raw)
    with(e/(label+"."+stream+".txt")).open("x")as f:f.write(render(raw))
record={"artifact_type":"actual independent bounded tool receipt","label":label,"argv":argv,"cwd":"AstroFairy","input_manifest_sha256":"c28f8c14df0a185b5a36fd28150c3f51c6a0194a63c41ff33cc18a8c950c5cb5","source_image_manifest":"source-image-v3.json","source_image_sha256":hashlib.sha256((e/"source-image-v3.json").read_bytes()).hexdigest(),"started_at_utc":start,"ended_at_utc":end,"elapsed_seconds":time.monotonic()-clock,"exit":code,"timeout":timed_out,"environment_overrides":{k:env[k].replace(str(project),"<PROJECT_ROOT>")for k in ["TMPDIR","ORT_DISABLE_TELEMETRY","ASTROFAIRY_MODEL_CACHE","MYPYPATH"]},"stdin_source":stdin_path,"stdin_sha256":None if stdin is None else hashlib.sha256(stdin).hexdigest(),"stdout_sha256":hashlib.sha256(stdout).hexdigest(),"stderr_sha256":hashlib.sha256(stderr).hexdigest(),"raw_private_prefix":str(w.relative_to(project)/label),"public_projection":"Project/provider/stdlib aliases; exact raw streams saved before projection; not a native-I/O absence proof"}
with(e/(label+"-run.json")).open("x")as f:f.write(json.dumps(record,indent=2)+"\n")
print("ACTUAL_RUN",json.dumps(record),flush=True)
print("ACTUAL_SUMMARY",render(stdout)[-2200:],render(stderr)[-1800:],flush=True)
raise SystemExit(124 if timed_out else code)
