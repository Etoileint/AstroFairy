from __future__ import annotations
import json
from pathlib import Path
from astrofairy._contracts import canonical,parse_json
from astrofairy._documents import audit_document
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead,Owner
from astrofairy._presentation import read_document
from astrofairy.tests.test_process_disclosure import DisclosureMechanismTests
from astrofairy.tests.test_process_package import proposal
def full_document(home,root,task):
 parts=[];offset=0;selection=None
 while True:
  row=read_document(home,root,task=task,pointer='',offset=offset,limit=4096)
  assert row['integrity']=='selected'
  if selection is None:selection=row['selection']
  assert selection==row['selection']
  parts.append(row['text'])
  if row['next_offset'] is None:return ''.join(parts)
  assert row['next_offset']>offset;offset=row['next_offset']
case=DisclosureMechanismTests('test_real_disclosure_history_root_inventory_restore_and_rebuilt_indices')
case.setUp()
try:
 w=case.workshop;owner=Owner('library','personal')
 private=case.admit(case.command('verifier-private-before-source'))
 private_refs=[private,{**private,'key':'input'},{**private,'key':'offer'}]
 history=w.store.graph();library_head=history.head(owner.value());quality=w.library.status(case.package)
 task=w.start('Capture only this exact normal task history')
 w.submit(task,{'op':'close','outcome':'cancelled'})
 pre=w.state(task);reply=w.submit(task,{'op':'learn','expected_seq':pre.seq})
 child=w.state(reply['learning_task']);source=child.captured_sources[0]
 payload=full_document(case.home,source['document'],child.task)
 parsed=parse_json(payload);assert parsed['seq']==pre.seq and parsed['task']==task
 assert audit_document(case.home,source['document'],task=task)['integrity']=='full'
 assert all(r['owner']=={'type':'task','id':task} for r in parsed['records'])
 assert not any(r['kind']=='asset.disclosure' for r in parsed['records'])
 assert all(s not in payload for s in ['Actual synthetic input','Test sharing','verifier-private-before-source','assets.disclosure'])
 assert not child.assets and child.spec['initial_confirmation']=='require' if 'initial_confirmation' in child.spec else not child.assets
 assert child.plan is None and not child.confirmation_satisfied
 late=w.submit(task,{'op':'feedback','text':'Later source append outside the child cut'})['record']
 assert full_document(case.home,source['document'],child.task)==payload
 package=proposal();package['name']='captured-evidence-probe';package['evidence']=[{'id':'captured','type':'local','records':[reply['source']],'note':'Only this authenticated source'}]
 ref=w.library.propose(package);validation=w.validation_task(ref);validated=w.state(validation)
 assert [x['ref'] for x in validated.captured_sources]==[reply['source']]
 assert full_document(case.home,source['document'],validation)==payload
 assert w.library.status(ref)=='candidate'
 assert not validated.confirmation_satisfied and validated.plan is None
 denied=0
 for consumer in [child.task,validation]:
  with GraphRead.open(case.home,task=consumer) as reader:
   view=reader.task_view()
   for target in private_refs+[late]:
    for cut in [None,view.cut]:
     try:reader.resolve(target,cut=cut)
     except FairyError as error:assert error.code=='not_found';denied+=1
     else:raise AssertionError('Private or future record entered normal task grant')
   for kind in ['issues','neighborhood']:
    query={'kind':kind,'node_limit':200,'relation_limit':400}
    if kind=='neighborhood':query['roots']=[view.created]
    frame=reader.query(query);text=canonical(frame).decode()
    assert not any(x in text for x in ['asset.disclosure','Actual synthetic input','verifier-private-before-source'])
 assert w.library.status(case.package)==quality
 assert w.store.graph().head(owner.value())!=library_head # own package proposal only, not source learning writing library
 print(json.dumps({'probe':'private-disclosure-before-source-to-learning-and-validation','private_resolve_rejections':denied,'source_records':len(parsed['records']),'source_seq':pre.seq,'child_seq':child.seq,'fixed_document_unchanged_after_source_append':True,'captured_document_full_audit':True,'new_package_quality':'candidate','child_confirmed':child.confirmation_satisfied,'validation_confirmed':validated.confirmation_satisfied,'scope':'real synthetic Store/codec/Task/Library/document; no actual-user host/privacy/export proof'}))
finally:
 case.doCleanups()
