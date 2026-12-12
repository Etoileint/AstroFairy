from __future__ import annotations
import json
import sys
from pathlib import Path
image=Path.cwd()/".evaluation/kernel-process/afkg-disclosure-s2-next/verifier-r1/source-image"
sys.path[:0]=[str(image),str(image/"skills/fairy/scripts")]
from astrofairy._contracts import canonical
from astrofairy._errors import FairyError
from astrofairy._graph import GraphRead,Owner,model_identity
from astrofairy.tests.test_process_library import ProcessLibraryTests
from astrofairy.tests.test_process_disclosure import DisclosureMechanismTests
fixture=ProcessLibraryTests("test_adoption_does_not_activate_and_birth_pins_exact_user_source")
fixture.setUp()
results={}
try:
    w=fixture.workshop
    profile=fixture.profile()
    activation=fixture.activate(profile)["record"]
    before=w.start("Own nonempty profile Task before private disclosure")
    helper=DisclosureMechanismTests("test_fixed_task_grant_cannot_read_disclosure_or_its_input")
    helper.workshop=w;helper.home=fixture.home;helper.owner=Owner("library","personal");helper.package=profile
    helper.occurrence=w.library.view().record(profile)["ref"]
    helper.bundle=w.store.put(canonical({"format":2,"source_ref":profile,"ref":profile,"package":w.library.get(profile)}))
    helper.offer=w.store.put(canonical({"format":1,"store":w.store.store_id,"model":model_identity(),"nonce":"d"*32,"package":helper.occurrence,"bundle_ref":helper.bundle,"purpose":"PRIVATE_DISCLOSURE_PURPOSE_S2"}))
    command=helper.command("own-nonempty-disclosure-allow");command["text"]="PRIVATE_DISCLOSURE_ORIGINAL_S2"
    allow=helper.admit(command)
    middle=w.start("Own nonempty profile Task after private allow")
    revoke=helper.admit(helper.command("own-nonempty-disclosure-revoke",decision="revoke",expected=allow))
    after=w.start("Own nonempty profile Task after private revoke")
    states=[]
    for task in [before,middle,after]:
        state=w.state(task)
        applied=state.facts.targets(state.created,"applied_activation")
        assert state.confirmation_policy=="skip"and state.assets==[profile]and applied==[activation]
        states.append({"task":task,"confirmation_policy":state.confirmation_policy,"assets":state.assets,"applied_activation":applied})
    private=[allow,{**allow,"key":"input"},{**allow,"key":"offer"},revoke,{**revoke,"key":"input"},{**revoke,"key":"offer"}]
    denials=[];frames=[]
    for task in [before,after]:
        state=w.state(task)
        with GraphRead.open(fixture.home,task=task)as reader:
            cut=reader.query({"kind":"record","ref":state.created})["cut"]
            for ref in private:
                for mode,operation in [("birth",lambda ref=ref:reader.resolve(ref)),("cut",lambda ref=ref:reader.resolve(ref,cut=cut)),("query",lambda ref=ref:reader.query({"kind":"record","ref":ref}))]:
                    try:operation()
                    except FairyError as error:
                        assert error.code=="not_found",error.code
                        denials.append({"task":task,"mode":mode,"code":error.code})
                    else:raise AssertionError("Private disclosure escaped fixed Task grant")
            for query in [{"kind":"issues"},{"kind":"neighborhood","roots":[state.created],"depth":4}]:
                frame=reader.query(query)
                assert not any(node["kind"]=="asset.disclosure"or node["ref"]in private for node in frame["nodes"])
                text=json.dumps(frame)
                assert "PRIVATE_DISCLOSURE_PURPOSE_S2"not in text and "PRIVATE_DISCLOSURE_ORIGINAL_S2"not in text
                frames.append({"task":task,"query":query["kind"],"node_kinds":[node["kind"]for node in frame["nodes"]],"private_node_or_marker":False})
    assert len(denials)==36
    results={"scope":"Actual nonempty profile/adoption/activation plus private allow/revoke before/after Task creation; synthetic actual store, not public trusted host or real privacy approval","model_identity_actual":model_identity(),"state_count":len(states),"states":states,"denials":len(denials),"denial_codes":sorted({x["code"]for x in denials}),"frames":frames,"profile_activation_not_replaced_or_revived_by_disclosure":True,"prompt_context":"Prior explicit S1 reverse-order hint retained; this verifier composed current nonempty C06 case. Same AI/context/singleR1, not a clean new wave."}
    print(json.dumps(results,indent=2))
finally:fixture.doCleanups()
