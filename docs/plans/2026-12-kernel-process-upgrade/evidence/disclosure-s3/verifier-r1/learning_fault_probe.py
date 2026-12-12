from __future__ import annotations
import json,sqlite3
from pathlib import Path
from unittest.mock import patch
from astrofairy._errors import FairyError,_CoreError
from astrofairy.tests._support import WorkshopTest
class AckLost:
 def __init__(self,connection):self.real=connection
 def __getattr__(self,name):return getattr(self.real,name)
 def execute(self,sql,*args,**kwargs):
  result=self.real.execute(sql,*args,**kwargs)
  if sql.strip().upper()=='COMMIT':raise sqlite3.OperationalError('Synthetic commit acknowledgment loss')
  return result
results=[]
for mode in ['workspace-after-commit','commit-acknowledgment-lost']:
 case=WorkshopTest();case.setUp()
 try:
  w=case.workshop;task=w.start('Preserve actual learning outcome certainty')
  w.submit(task,{'op':'close','outcome':'cancelled'})
  before=w.state(task);ids=set(case.task_ids());connection=w.store.connection
  mkdir=Path.mkdir
  def reject_child(path,*a,**k):
   if path.parent==case.home/'workspaces':raise PermissionError('Synthetic child workspace refusal')
   return mkdir(path,*a,**k)
  try:
   if mode=='workspace-after-commit':
    with patch.object(Path,'mkdir',autospec=True,side_effect=reject_child):
     w.submit(task,{'op':'learn','expected_seq':before.seq})
   else:
    w.store.connection=AckLost(connection)
    w.submit(task,{'op':'learn','expected_seq':before.seq})
  except FairyError as error:
   assert isinstance(error,_CoreError)
   controls=dict(error.controls);code=error.code
  else:raise AssertionError('Fault injection did not reach the actual operation')
  finally:w.store.connection=connection
  children=set(case.task_ids())-ids;assert len(children)==1
  child=children.pop();source=w.state(task);view=w.state(child)
  assert source.seq==before.seq+1 and view.seq==1 and len(source.learning_decisions)==1
  assert source.learning_decisions[0]['learning_task']==child
  assert source.learning_decisions[0]['ref']['commit']==view.created['commit']
  assert controls['learning_task']==child and controls['task']==task
  assert controls['committed']==(True if mode=='workspace-after-commit' else 'unknown')
  assert controls['recovery']['inspect_before_retry']
  assert not (case.home/'workspaces'/child).exists()
  proof=w.store.graph().proof()
  # Read-only recovery does not append a second learning/child or prepare workspace.
  w.inspect(task,history=True);w.state(child)
  assert w.store.graph().proof()==proof and len(w.state(task).learning_decisions)==1
  results.append({'case':mode,'error':code,'reported_committed':controls['committed'],'actual_source_delta':source.seq-before.seq,'actual_new_children':1,'child_seq':view.seq,'same_atomic_commit':True,'read_only_recovery_no_append':True,'workspace_not_created':True,'recovery':controls['recovery']})
 finally:case.doCleanups()
print(json.dumps({'probe':'learning-fault-certainty-and-read-only-recovery','cases':results,'limit':'Controlled real SQLite/filesystem boundary faults; no real power loss/long-term guarantee and no blind learning retry'}))
