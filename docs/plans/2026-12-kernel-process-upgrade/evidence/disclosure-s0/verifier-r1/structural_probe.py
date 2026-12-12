from __future__ import annotations
import copy
import json
import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

project = Path.cwd()
image = project / ".evaluation/kernel-process/afkg-disclosure-20261210/verifier-r1/source-image"
sys.path[:0] = [str(image), str(image / "skills/fairy/scripts")]
from astrofairy._contracts import canonical, digest
from astrofairy._errors import FairyError
from astrofairy._graph import expand_reference, model_identity, model_manifest, parse_commit
from astrofairy._library import Library
import astrofairy._library_codec as codec
from astrofairy._library_policy import control_kinds, control_operation
from astrofairy._record_codecs import CodecContext, verify_record

store = "1" * 32
owner = {"type": "library", "scope": "personal"}
package = {"store": store, "commit": "2" * 64, "key": "package"}
prior = {"store": store, "commit": "3" * 64, "key": "prior"}
cases = []

def fixture(change=None, previous=None, noncanonical=False):
    offer = {"format": 1, "store": store, "model": model_identity(), "nonce": "4" * 32, "package": package, "bundle_ref": "5" * 64, "purpose": "Exact synthetic review with unrelated hash " + "9" * 64}
    if change:
        offer.update(change)
    offer_bytes = canonical(offer)
    command = {"op": "assets.disclosure", "offer_ref": digest(offer_bytes), "decision": "allow", "privacy": "clear", "text": "Actual synthetic input " + "8" * 64, "message_id": "independent-message", "expected_control": prior if previous else None}
    raw = json.dumps(command, sort_keys=True, indent=1).encode() if noncanonical else canonical(command)
    record = {"key": "decision", "owner": owner, "kind": "asset.disclosure", "format": 1, "value": {k: command[k] for k in ("offer_ref", "decision", "privacy", "text")}}
    contents = [{"key": k, "owner": owner, "kind": "content", "format": 1, "value": {"ref": digest(b), "bytes": len(b)}} for k, b in [("input", raw), ("offer", offer_bytes)]]
    targets = {"based_on": {"local": "input"}, "disclosure_offer": {"local": "offer"}, "package": package}
    relations = [{"key": key, "kind": "asset.disclosure." + key, "format": 1, "anchor": {"local": "decision"}, "source": {"local": "decision"}, "target": target, "value": {}} for key, target in targets.items()]
    body = {"format": 1, "model": model_identity(), "store": store, "nonce": "6" * 32, "footprints": [{"owner": owner, "access": "write", "expected_head": None, "next_seq": 1}], "records": [record, *contents], "relations": relations, "heads": [{"owner": owner, "slot": "d." + command["offer_ref"], "expected": command["expected_control"], "next": {"local": "decision"}, "basis": list(targets.values())}]}
    commit = parse_commit(body)
    records = [{**r, "ref": commit.reference(r["key"]).value()} for r in [record, *contents]]
    external = [{"key": "package", "ref": package, "owner": owner, "kind": "asset.package", "value": {"package_ref": "7" * 64}}]
    if previous:
        external.append({"key": "prior", "ref": prior, "owner": previous.get("owner", owner), "kind": previous.get("kind", "asset.disclosure"), "value": {"offer_ref": previous.get("offer_ref", command["offer_ref"])}})
    indexed = {canonical(r["ref"]): r for r in records + external}
    calls = []
    def resolve(ref):
        calls.append(copy.deepcopy(ref))
        return indexed[canonical(ref)]
    blobs = {digest(raw): raw, digest(offer_bytes): offer_bytes}
    context = CodecContext(read=blobs.__getitem__, resolve=resolve, home=Path(), history_at=None, commit_at=lambda _ref: commit)
    edges = [{**e, **{k: expand_reference(e[k], store, commit.digest) for k in ("anchor", "source", "target")}} for e in relations]
    return records[0], edges, context, command, blobs, calls

def observe(label, callback, expected_error=None):
    try:
        result = callback()
    except FairyError as error:
        if expected_error is None:
            raise
        assert error.code in expected_error, (label, error.code)
        cases.append({"case": label, "observed": error.code, "expected": sorted(expected_error), "result": "pass"})
        return None
    assert expected_error is None, (label, "unexpected acceptance", result)
    cases.append({"case": label, "observed": "accepted or assertion satisfied", "result": "pass"})
    return result

def roots(f):
    return codec.disclosure_roots(*f[:3])

f = fixture()
refs, blobs = observe("closed baseline structural positive", lambda: roots(f))
assert refs == [package] and len(blobs) == 3
assert "8" * 64 not in blobs and "9" * 64 not in blobs
assert all(x["key"] in {"package", "input", "offer"} for x in f[5])
cases.append({"case": "typed roots never resolve free-text hashes", "result": "pass"})
g = fixture(previous={"valid": True})
refs, _ = observe("same-Offer previous control positive", lambda: roots(g))
assert refs == [package, prior]
for field, value in [("model", "0" * 64), ("store", "0" * 32), ("package", {**package, "store": "0" * 32})]:
    observe("valid syntax but wrong Offer " + field, lambda field=field,value=value: roots(fixture({field: value})), {"integrity_failure"})
for previous in [{"kind": "asset.activation"}, {"owner": {"type": "library", "scope": "team"}}, {"offer_ref": "0" * 64}]:
    observe("wrong previous control " + next(iter(previous)), lambda previous=previous: roots(fixture(previous=previous)), {"integrity_failure"})
observe("noncanonical but semantically equal command", lambda: roots(fixture(noncanonical=True)), {"integrity_failure"})
for label in ["foreign birth content", "duplicate role", "extra role"]:
    f = fixture()
    if label == "foreign birth content":
        for key in ["source", "anchor"]:
            pass
        f[1][0]["target"] = {**f[1][0]["target"], "commit": "0" * 64}
        original_resolve = f[2].resolve
        actual = original_resolve({**f[1][0]["target"], "commit": f[0]["ref"]["commit"]})
        f = (*f[:2], replace(f[2], resolve=lambda _ref,actual=actual: actual), *f[3:])
    elif label == "duplicate role":
        f[1][0]["kind"] = f[1][1]["kind"]
    else:
        f[1].append(copy.deepcopy(f[1][0]))
    observe(label, lambda f=f: roots(f), {"integrity_failure"})
f = fixture()
raw_size = max(map(len, f[4].values()))
for field in ["blob_bytes", "command_json_bytes"]:
    with patch.object(codec, "LIMITS", replace(codec.LIMITS, **{field: raw_size})):
        observe(field + " exact structural envelope boundary", lambda: roots(f))
    with patch.object(codec, "LIMITS", replace(codec.LIMITS, **{field: raw_size-1})):
        observe(field + " one byte excess", lambda: roots(f), {"limit"})
f = fixture()
observe("valid structural record cannot enter domain codec", lambda: verify_record(*f[:3]), {"not_ready"})
assert not f[2].verified_library and not f[2].verifying_library
observe("public Library control cannot enable disclosure early", lambda: Library.__new__(Library).control("assets.disclosure", f[3]), {"not_ready"})
first = f[3]["offer_ref"]
for field, value in [("purpose", "Changed purpose"), ("bundle_ref", "a" * 64), ("nonce", "a" * 32)]:
    changed = fixture({field: value})
    assert changed[3]["offer_ref"] != first
    observe("whole Offer identity changes for " + field, lambda changed=changed: roots(changed))
kinds = control_kinds()
assert isinstance(kinds, frozenset) and kinds == {"asset.choice", "asset.activation", "asset.disclosure"}
manifest = model_manifest()
manifest["policies"]["library_user_controls"].clear()
assert control_kinds() == kinds and control_operation("asset.disclosure") == "assets.disclosure"
observe("unknown control kind rejects despite cached registry", lambda: control_operation("asset.unknown"), {"invalid"})
cases.append({"case": "cached registry is immutable and external manifest copy cannot mutate trusted data", "result": "pass"})
print(json.dumps({"cases": cases, "count": len(cases), "model_identity": model_identity(), "scope": "Independent synthetic structural/current not_ready probes only; no real user, grant, history admission, full Bundle/backup or S1/S4 implementation proof."}, indent=2))
