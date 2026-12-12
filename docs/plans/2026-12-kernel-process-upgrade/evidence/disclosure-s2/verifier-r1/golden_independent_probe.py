from __future__ import annotations
import base64
import copy
import hashlib
import json
from pathlib import Path
image=Path(".evaluation/kernel-process/afkg-disclosure-s2-next/verifier-r1/source-image")
fixtures=image/"skills/fairy/scripts/astrofairy/tests/fixtures"
old=json.loads((fixtures/"receipt-projection-3-v3.json").read_text())
new=json.loads((fixtures/"receipt-projection-3-v4.json").read_text())
def canonical(v):
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(v):
    return hashlib.sha256(v).hexdigest()
def bodies(f):
    out={}
    for identity,encoded in f["commits"].items():
        assert digest(encoded.encode())==identity
        value=json.loads(encoded)
        assert canonical(value).decode()==encoded
        assert value["nonce"]not in out
        out[value["nonce"]]=(identity,value)
    return out
a=bodies(old);b=bodies(new)
assert set(a)==set(b)and len(a)==11
derived={a[n][0]:b[n][0]for n in a}
assert derived==new["identity_rebase_s2"]["commit_map"]
assert len(set(derived.values()))==len(derived)
old_names={identity:nonce for nonce,(identity,_)in a.items()}
new_names={identity:nonce for nonce,(identity,_)in b.items()}
def normalize(v,names,blob_names=None):
    if isinstance(v,list):
        return [normalize(x,names,blob_names)for x in v]
    if not isinstance(v,dict):
        return v
    out={k:normalize(x,names,blob_names)for k,x in v.items()}
    if set(v)=={"store","commit","key"}:
        assert v["store"]==old["store"]
        out["commit"]=["sealed-occurrence",names[v["commit"]]]
    elif set(v)=={"commit","seq"}:
        out["commit"]=["sealed-occurrence",names[v["commit"]]]
    if "canonical_input_ref"in v and blob_names is not None:
        out["canonical_input_ref"]=blob_names[v["canonical_input_ref"]]
    return out
old_blobs={h:base64.b64decode(v,validate=True)for h,v in old["content"].items()}
new_blobs={h:base64.b64decode(v,validate=True)for h,v in new["content"].items()}
assert all(digest(v)==h for h,v in old_blobs.items())
assert all(digest(v)==h for h,v in new_blobs.items())
common=set(old_blobs)&set(new_blobs)
assert all(old_blobs[h]==new_blobs[h]for h in common)
removed=set(old_blobs)-set(new_blobs);added=set(new_blobs)-set(old_blobs)
assert len(old_blobs)==len(new_blobs)==5
assert len(removed)==len(added)==1
oh=next(iter(removed));nh=next(iter(added))
oc=json.loads(old_blobs[oh]);nc=json.loads(new_blobs[nh])
assert canonical(oc)==old_blobs[oh]and canonical(nc)==new_blobs[nh]
assert oc["op"]==nc["op"]=="answer"
assert canonical(normalize(oc,old_names))==canonical(normalize(nc,new_names))
assert new["identity_rebase_s2"]["content_map"]=={oh:nh}
old_inputs={oh:"same-original-canonical-answer"};new_inputs={nh:"same-original-canonical-answer"}
old_model=old["receipt"]["body"]["cut"]["model"]
new_model="67458967984d1ebda7e2cbc84878d2716a7ff91f229d329b2585c5338cd1a8bf"
assert new["identity_rebase_s2"]["parent_model"]==old_model
assert new["identity_rebase_s2"]["current_model"]==new_model
for nonce in a:
    x=copy.deepcopy(a[nonce][1]);y=copy.deepcopy(b[nonce][1])
    assert x["model"]==old_model and y["model"]==new_model
    x["model"]=y["model"]="same-materialized-model-version-slot"
    assert canonical(normalize(x,old_names,old_inputs))==canonical(normalize(y,new_names,new_inputs))
def receipt(f,names,inputs,model):
    body=copy.deepcopy(f["receipt"]["body"])
    assert digest(canonical(body))==f["receipt"]["canonical_sha256"]
    assert body["cut"]["model"]==model
    expected_proof=digest(canonical({"store":f["store"],"model":model,"commits":sorted(f["commits"])}))
    assert body["cut"]["proof"]==expected_proof
    body["cut"]["model"]="same-materialized-model-version-slot"
    body["cut"]["proof"]="same-exact-sealed-closure"
    return normalize(body,names,inputs)
expected=receipt(old,old_names,old_inputs,old_model)
observed=receipt(new,new_names,new_inputs,new_model)
assert canonical(expected)==canonical(observed)
preserved={k:v for k,v in old.items()if k not in {"commits","content","receipt"}}
assert preserved=={k:v for k,v in new.items()if k not in {"commits","content","receipt","identity_rebase_s2"}}
mutant=copy.deepcopy(new);mutant["receipt"]["body"]["revision"]+=1
mutant["receipt"]["canonical_sha256"]=digest(canonical(mutant["receipt"]["body"]))
mutant_is_self_hashed=digest(canonical(mutant["receipt"]["body"]))==mutant["receipt"]["canonical_sha256"]
assert mutant_is_self_hashed
assert canonical(receipt(mutant,new_names,new_inputs,new_model))!=canonical(expected)
print(json.dumps({"oracle":"Independent nonce-joined whole payload/content/expected-receipt comparison; producer commit_map/content_map verified rather than used to derive join. No product or current projector imported/called.","sealed_occurrences":len(a),"content_values":len(old_blobs),"byte_identical_content_values":len(common),"typed_original_answer_rekeyed":len(removed),"full_expected_receipt_semantics_preserved":True,"historical_metadata_preserved":True,"old_model":old_model,"new_materialized_model":new_model,"self_hashed_semantic_revision_mutant":mutant_is_self_hashed,"semantic_mutant_rejected_by_independent_comparison":True,"limit":"Finite synthetic fixture; normalization permits only exact Ref/Head shapes and canonical-input IDs, never arbitrary text hash replacement. Does not prove arbitrary external-history migration or runtime host correctness."},indent=2))
