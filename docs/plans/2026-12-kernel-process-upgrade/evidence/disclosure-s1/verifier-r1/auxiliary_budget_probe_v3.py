from __future__ import annotations
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from dataclasses import replace
image=Path.cwd()/".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1/source-image-v3"
sys.path[:0]=[str(image),str(image/"skills/fairy/scripts")]
from astrofairy._errors import FairyError
from astrofairy._graph import _read_operation
from astrofairy._limits import LIMITS,Budget
from astrofairy._store import Store
from astrofairy._documents import freeze,audit_archive
from astrofairy._maintenance import audit_state
from astrofairy.tests.test_process_disclosure import DisclosureMechanismTests
fixture=DisclosureMechanismTests("test_fixed_task_grant_cannot_read_disclosure_or_its_input")
fixture.setUp()
results={}
try:
    made=[];allocations=[]
    def fresh():
        b=Budget(replace(LIMITS,read_commit_bytes=1));made.append(b);return b
    original=Store._blob_value
    def allocating(store,ref):
        allocations.append(ref);return original(store,ref)
    with patch("astrofairy._graph.Budget",side_effect=fresh),patch.object(Store,"_blob_value",allocating):
        with _read_operation():
            try:fixture.workshop.store.get(fixture.package)
            except FairyError as error:results["get_tight"]={"code":error.code,"allocations":len(allocations),"factory_instances":len(made),"exhausted":any(b.exhausted for b in made)}
            else:raise AssertionError("Uncharged direct get accepted")
            try:fixture.workshop.store.get(fixture.package)
            except FairyError as error:results["get_after_exhaustion"]={"code":error.code,"allocations":len(allocations)}
            else:raise AssertionError("Exhausted operation revived")
    assert results["get_tight"]["code"]=="limit"and not allocations and len(made)==1
    assert isinstance(fixture.workshop.store.get(fixture.package),bytes)
    freeze(fixture.home,{"value":"Own synthetic archive"},task="a"*32)
    counts=audit_state(fixture.home);assert counts["document_nodes"]>0
    results["management_positive"]=counts
    clock={"now":time.monotonic(),"expired":False};fake=SimpleNamespace(monotonic=lambda:clock["now"])
    original_graph=Store.graph;original_hash=Store.hash_ref;late=[]
    def expire_after_history(store):
        history=original_graph(store);clock["now"]=history.deadline+1;clock["expired"]=True;return history
    def track_hash(store,ref,*,deadline=None,budget=None):
        result=original_hash(store,ref,deadline=deadline,budget=budget)
        if clock["expired"]:late.append(ref)
        return result
    with patch("astrofairy._graph.time",fake),patch("astrofairy._store.time",fake),patch("astrofairy._maintenance.time",fake),patch.object(Store,"graph",expire_after_history),patch.object(Store,"hash_ref",track_hash):
        try:audit_state(fixture.home)
        except FairyError as error:results["management_expired"]={"code":error.code,"late_completed_hashes":late}
        else:raise AssertionError("Expired management operation accepted")
    assert results["management_expired"]["code"]=="deadline"and not late
    try:audit_archive(fixture.home,budget=Budget(),deadline=0)
    except FairyError as error:results["archive_expired"]={"code":error.code}
    else:raise AssertionError("Expired archive audit accepted")
    assert results["archive_expired"]["code"]=="deadline"
    results["post_failure_audit_reusable"]=audit_state(fixture.home)["document_nodes"]>0
    assert results["post_failure_audit_reusable"]
    print(json.dumps(results,indent=2))
finally:fixture.doCleanups()
