# Public evidence source projection; not the executed bytes.
# Executed original: .evaluation/kernel-process/afkg-disclosure-s3-next/verifier-r1/raw/executed-run_checks_v2.py
from __future__ import annotations
import hashlib,json,os,re,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
P=Path.cwd();E=P/'docs/plans/2026-12-kernel-process-upgrade/evidence/disclosure-s3/verifier-r1'
W=P/'.evaluation/kernel-process/afkg-disclosure-s3-next/verifier-r1';I=W/'source-image'
PY='.evaluation/kernel-process/afkg-20261209/env/bin/python'
assert P.name=='AstroFairy' and 'ASTROFAIRY_TEST_E5' not in os.environ
idx=json.loads((E/'source-image-v2.json').read_bytes())
def guard():
 for f in idx['files']:
  b=(I/f['path']).read_bytes();assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256'],f['path']
def pub(s):
 s=s.replace(str(P),'@PROJECT@')
 return re.sub(r'@USER_ROOT@/[^\s"\x27:)\]]+','@PROVIDER@',s)
BOOT=r'''
import sys,os,runpy,json,hashlib,sysconfig
from pathlib import Path
image=Path(sys.argv[1]);origin=Path(sys.argv[2]);args=sys.argv[3:]
os.chdir(image);sys.path[:0]=[str(image/'skills/fairy/scripts'),str(image)];sys.argv=args
try:
 runpy.run_module(args[0],run_name='__main__')
finally:
 modules={}
 for name,mod in list(sys.modules.items()):
  if name=='astrofairy' or name.startswith(('astrofairy.','dev.')):
   f=getattr(mod,'__file__',None)
   if f:
    p=Path(f);assert p.is_relative_to(image),(name,str(p));modules[name]={'path':str(p.relative_to(image)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
 graph=sys.modules.get('astrofairy._graph')
 value={'cwd':'own source-image','modules':modules,'model_identity':None if graph is None else graph.model_identity(),'python_version':sys.version,'provider_binary_sha256':hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),'native_child_environment':{'ORT_DISABLE_TELEMETRY':os.environ.get('ORT_DISABLE_TELEMETRY'),'PYTHONDONTWRITEBYTECODE':os.environ.get('PYTHONDONTWRITEBYTECODE'),'TMPDIR':os.environ.get('TMPDIR')},'stdlib_root':sysconfig.get_path('stdlib')}
 origin.write_text(json.dumps(value,indent=2)+'\n')
'''
def run(name,args,kind='native'):
 guard();assert not list(I.rglob('__pycache__'))
 origins=W/'raw'/(name+'-origins.json')
 env=dict(os.environ,ORT_DISABLE_TELEMETRY='1',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(W/'tmp'),ASTROFAIRY_MODEL_CACHE=str(W/'model-cache'),PYTHONPATH=str(I/'skills/fairy/scripts')+os.pathsep+str(I),MYPYPATH=str(I/'skills/fairy/scripts'))
 argv=[PY,'-B','-c',BOOT,str(I),str(origins),*args]
 start=datetime.now(timezone.utc).isoformat();begin=time.monotonic()
 try:
  r=subprocess.run(argv,cwd=P,env=env,capture_output=True,timeout=600,check=False);code=r.returncode;stdout=r.stdout;stderr=r.stderr;timed=False
 except subprocess.TimeoutExpired as exc:
  code=None;stdout=exc.stdout or b'';stderr=exc.stderr or b'';timed=True
 end=datetime.now(timezone.utc).isoformat();streams={}
 for label,b in [('stdout',stdout),('stderr',stderr)]:
  raw=W/'raw'/(name+'.'+label);raw.write_bytes(b)
  projected=E/(name+'.'+label+'.txt');projected.write_text('Public projection: @PROJECT@/@PROVIDER@ replace roots; full raw retained in ignored own root.\n'+pub(b.decode('utf-8',errors='replace')))
  streams[label]={'raw':str(raw.relative_to(P)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'public_projection':str(projected.relative_to(P))}
 origin=None
 if origins.exists():
  raw=json.loads(origins.read_bytes());raw['native_child_environment']['TMPDIR']=str(W.relative_to(P)/'tmp');raw['stdlib_root']='provider stdlib; raw in own ignored origins'
  dest=E/(name+'-origins.json');dest.write_text(json.dumps(raw,indent=2)+'\n');origin=str(dest.relative_to(P))
 receipt={'name':name,'kind':kind,'argv':[pub(a) for a in argv],'actual_argv_raw_in_ignored_root':True,'host_cwd':'AstroFairy','child_cwd':str(I.relative_to(P)),'env_overrides':{'ORT_DISABLE_TELEMETRY':'1','PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(W.relative_to(P)/'tmp'),'ASTROFAIRY_MODEL_CACHE':str(W.relative_to(P)/'model-cache'),'PYTHONPATH':str(I.relative_to(P)/'skills/fairy/scripts')+os.pathsep+str(I.relative_to(P)),'MYPYPATH':str(I.relative_to(P)/'skills/fairy/scripts')},'started_at_utc':start,'ended_at_utc':end,'elapsed_seconds':time.monotonic()-begin,'exit_code':code,'timed_out':timed,'streams':streams,'origins':origin,'input_manifest_sha256':idx['manifest_sha256'],'source_image_index_sha256':hashlib.sha256((E/'source-image-v2.json').read_bytes()).hexdigest(),'timeout_seconds':600}
 (W/'raw'/(name+'-argv.json')).write_text(json.dumps(argv))
 (E/(name+'-run.json')).write_text(json.dumps(receipt,indent=2)+'\n')
 print(name,code,'seconds',round(receipt['elapsed_seconds'],2),pub(stderr.decode('utf-8',errors='replace')[-220:]),flush=True)
 return code
targets=['process_learning','process_diagnosis','process_package','documents','process_library','process_contracts','process_disclosure']
if sys.argv[1]=='native':
 results=[run(n,['dev.run_tests','skills/fairy/scripts/astrofairy/tests','skills/fairy/scripts','test_'+n+'.py']) for n in targets]
 results.append(run('workflow',['dev.run_tests','dev/tests','.','test_process_workflow.py']))
 sys.exit(0 if all(x==0 for x in results) else 1)
elif sys.argv[1]=='static':
 files=['skills/fairy/scripts/astrofairy/'+n for n in ['_task_learning.py','_documents.py','_diagnostics.py','_task_presentation.py','_runtime.py','_sources.py','_library.py','_library_codec.py','_library_policy.py','_package_codec.py']]
 commands={'ruff':['ruff','check','--no-cache',*files],'format':['ruff','format','--check','--no-cache',*files],'mypy':['mypy','--no-incremental','--cache-dir',str(W/'cache/mypy')],'lock':['dev.lock_dependencies','--check','--root',str(I)],'metadata':['dev.sync_metadata','--check']}
 results=[run(n,a,'static') for n,a in commands.items()]
 sys.exit(0 if all(x==0 for x in results) else 1)

elif sys.argv[1]=='metadata-only':
 code=run('metadata-license-complete',['dev.sync_metadata','--check'],'static own image omission correction')
 sys.exit(code if code is not None else 1)
