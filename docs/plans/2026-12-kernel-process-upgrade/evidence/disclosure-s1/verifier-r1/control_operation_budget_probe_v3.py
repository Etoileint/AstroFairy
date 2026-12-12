from __future__ import annotations
import json
import sys
from pathlib import Path
from dataclasses import replace
from contextlib import nullcontext
from unittest.mock import patch
image=Path.cwd()/".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1/source-image-v3"
sys.path[:0]=[str(image),str(image/"skills/fairy/scripts")]
from astrofairy._errors import FairyError
from astrofairy._graph import _read_operation
from astrofairy._limits import LIMITS,Budget
from astrofairy.tests.test_process_disclosure import DisclosureMechanismTests

def attempt(label,cap=None,outer=False):
    fixture=DisclosureMechanismTests("test_fixed_task_grant_cannot_read_disclosure_or_its_input")
    fixture.setUp()
    budgets=[]
    def create():
        b=Budget(LIMITS if cap is None else replace(LIMITS,read_records_and_relations=cap))
        budgets.append(b)
        return b
    try:
        before=fixture.workshop.store.graph().proof()
        command={"target":{"package_ref":fixture.package},"decision":"disable","text":"Synthetic independent budget-boundary check","message_id":"budget-operation","expected_control":None}
        with patch("astrofairy._graph.Budget",side_effect=create), (_read_operation() if outer else nullcontext()):
            try:
                value=fixture.workshop.library.control("assets.choice",command)
            except FairyError as error:
                result={"outcome":"rejected","code":error.code,"details":error.details}
            else:
                result={"outcome":"accepted","value":value}
        after=fixture.workshop.store.graph()
        result["proof_unchanged"]=after.proof()==before
        if result["outcome"]=="accepted":
            result["actual_record_exists"]=any(row["ref"]==result["value"]["record"]for row in after.records())
        return {"label":label,"cap":cap,"explicit_outer_operation":outer,"result":result,"budgets":[{"values":b.snapshot(),"exhausted":b.exhausted}for b in budgets]}
    finally:
        fixture.doCleanups()
rows=[attempt("unbounded-public"),attempt("unbounded-explicit-one-operation",outer=True)]
maximum=max(b["values"].get("read_records_and_relations",0)for b in rows[0]["budgets"])
whole=max(b["values"].get("read_records_and_relations",0)for b in rows[1]["budgets"])
cap=336
rows.extend([attempt("tightened-public",cap),attempt("tightened-explicit-one-operation",cap,True)])
assert all(row["result"]["outcome"]=="rejected"and row["result"]["proof_unchanged"]for row in rows[2:])
assert all(row["result"]["actual_record_exists"]for row in rows[:2])
assert len([b for b in rows[0]["budgets"]if b["values"].get("read_records_and_relations",0)])==1
print(json.dumps({"purpose":"Actual public Library control operation preflight vs commit operation accounting; independently generated, no product source modification","maximum_stage_work":maximum,"whole_operation_work":whole,"rows":rows},indent=2))
