from __future__ import annotations
import datetime
import hashlib
import json
import re
from pathlib import Path

P=Path("docs/plans/2026-12-kernel-process-upgrade")
B=P/"evidence/disclosure-s1"
E=B/"verifier-r1"
W=Path(".evaluation/kernel-process/afkg-disclosure-s1-next/verifier-r1")
A=P/"artifacts"
now=datetime.datetime.now(datetime.UTC).isoformat()
def identity(p):
    b=p.read_bytes()
    return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def public(s):
    s=s.replace(str(Path.cwd()),"<PROJECT_ROOT>")
    s=re.sub(r"/home/[^\s\"'<>]+","<PROVIDER_PATH>",s)
    return re.sub(r'(File )"(/[^"<>]+)"',lambda m:m.group(1)+'"<STDLIB_OR_PROVIDER_PATH>"',s)
raw_path=W/"substantive-tools.private.json"
raw=json.loads(raw_path.read_text())
commands=[]
for i,row in enumerate(raw["tools"]):
    cmd=row.get("cmd")
    output=row.get("output","")
    commands.append({
        "index":i,"chunk":row.get("chunk_id"),"exit":row.get("exit_code"),"session_id":row.get("session_id"),
        "host_started_at_utc":row.get("host_started_at_utc"),"host_returned_at_utc":row.get("host_returned_at_utc"),
        "host_collected_at_utc":row.get("host_collected_at_utc"),"action":row.get("action","exec"),
        "command_public_projection":None if cmd is None else public(cmd if len(cmd)<=1800 else cmd[:180]+" ... [complete stored command at private receipt index]"),
        "stored_command_sha256":None if cmd is None else hashlib.sha256(cmd.encode()).hexdigest(),
        "observed_output_sha256":hashlib.sha256(output.encode()).hexdigest(),
        "output_public_projection":public(output if len(output)<=1800 else output[:1500]+"\n[complete observed output at private receipt index]"),
        "complete_observed_receipt_pointer":{"ledger":str(raw_path),"json_pointer":"/tools/"+str(i)},
        "output_capture_limit":"Host truncation markers retained; a truncated returned output is not claimed complete original process output. Actual child streams have separate complete raw/public files.",
        "private_method_body_withheld":row.get("private_method_body_withheld",False),
    })
artifacts=[identity(p)for p in sorted(E.iterdir())if p.is_file()and p.name!="assemble_final.py"]
tools={
 "artifact_type":"Independent actual S1 R1 evidence and complete-receipt index",
 "unit_identity":"/root/awm_intake_verifier","recorded_at_utc":now,
 "current_input":identity(B/"review-input-r1-v3/manifest.json"),
 "future_static_input":identity(B/"next-scope-review-input-r1-v2/manifest.json"),
 "complete_observed_tool_ledger":identity(raw_path),
 "receipt_projection":"Original stored host commands/output kept once in task-owned ignored root. Public entries index exact record and byte identity; project/provider paths aliased. Private method bodies withheld, actual original semantic-read receipt56e768 and original SHA identify them. This does not invent omitted host output or reconstruct lost first graph stderr.",
 "tools":commands,"undispatched_event":raw.get("undispatched_event"),
 "actual_child_artifacts":artifacts,
 "execution_protocol":{"cwd":"AstroFairy for all host/nested children","candidate":".evaluation/kernel-process/afkg-20261209/env/bin/python; exact argv not resolved","flags":"-B and ORT_DISABLE_TELEMETRY=1 before every candidate child","scratch":str(W),"temp":"own/tmp","cache":"mypy-v3-cache, --no-incremental; Ruff both --no-cache","scope":"Only6 approved owner targets, bounded own synthetic probes, offline source/type/style/lock/metadata; no future S2 target, model/browser/HTTP/service/network/install/Git/businesshome/SQL outside synthetic fixtures.","origin_limit":"Actual coordinator imports checked inside same-byte image; native entrypoint source path and -B traced from source. Not a native syscall audit or absolute site-package/ambient absence proof."},
 "packaging":{"source":identity(E/"assemble_final.py"),"argv":["python3","-B",str(E/"assemble_final.py")],"status":"Packaging/hash receipt delivered separately; this artifact does not embed its own SHA or assert a future tool chunk."}
}
tools_path=A/"disclosure-s1-review-r1-tools.json"
with tools_path.open("x")as h:h.write(json.dumps(tools,ensure_ascii=False,indent=2)+"\n")
closure=json.loads((E/"finding-F-EX-DISCLOSURE-S1-01-closure.json").read_text())
criteria=[
 {"id":"S1-C01","initial":"通过（有限核面）","evidence":"current269双面7a22c9/b6cc6e；format常量9c286a；before/current模型结构差异185b38；contracts18、graph17实际当前运行。","assessment":"store11/protocol13/packet3/receipt3/Package2/Bundle2/Profile1/backup2保持；27个Record kind，35个定义，模型canonicalH ac58781d9b5826dcb1c3d2fe8976beb3dec768b1c0a5813a4fc94f4f4abaae1f。原26种值与数值未改；仅S1披露新发生头规则/域实现阶段政策补齐，新home及旧model拒绝，不迁移/重标。"},
 {"id":"S1-C02","initial":"通过（有限核面）","evidence":"_library_codec.disclosure_roots/_disclosure、_store.required_roots/verify_roots；当前disclosure23与backup/restore真实反例。","assessment":"原命令、同批Offer内容、精确Package发生/同owner/本批三角色与new occurrence互核；整个canonical Bundle而非只Package进typed根。原文任意hash不推Ref/grant。S4隐私/转换/宿主准入未据此实现。"},
 {"id":"S1-C03","initial":"通过（有限核面）","evidence":"当前disclosure23跨kind/同批id冲突、重放旧允许/头重指、两连接CAS；graph17原子/rollback/COMMIT unknown。","assessment":"在原前态重算/统一原消息域，旧sealed发生复用、不把重放贴成当前新允许；整批回滚与不确定性保留。验证是实际SQLite/图路径，不把结构fixture替代事务。"},
 {"id":"S1-C04","initial":"通过（原中等F01修复回核闭合）","evidence":"原6593ae；当前fc132b/84701c；v3-privacy；graph_read23/disclosure23；F01 closure。","assessment":"原94+336拆分对照已由单一430操作替代；tight336均limit且proof不变，默认正例实际record存在。fresh Budget工厂；get cap1在分配前拒绝、耗尽不复活。管理/archive同deadline，注入期限后无完成的late hash。反向私有历史→Task的9个Ref请求not_found，两个帧无私有节点/原文标记。"},
 {"id":"S1-C05","initial":"通过（有限核面）","evidence":"disclosure实际漏head/index/Bundle拒绝、重建恢复；graph/read既有损坏源反例。","assessment":"索引只作可重建缓存，完整核封存源/根后判断；漏行不解释成无deny/revoke，未引入第二权威状态。"},
 {"id":"S1-C06","initial":"通过（有限核面）","evidence":"maintenance15、disclosure实际root inventory/backup/restore/漏嵌套Bundle反例；aux真实archive正负。","assessment":"backup2包含披露、raw命令、Offer与完整Bundle根，缺/错字节/错model拒绝。恢复不自动export/授grant；无外锚的整段回滚仍不可证，既有安全边界未升格。"},
 {"id":"S1-C07","initial":"通过（当前实际源/工具核面）","evidence":"v3六owner107；Ruff check/format11；mypy43 owncache/no-incremental；offline core11/search41锁与metadata；860d78 provider metadata。","assessment":"新源使用新139件同字节镜像/独占临时与cache；原逻辑文件名配置用于Ruff。实际env Python3.12.13，包/源码0.1.0a4；runtime与dev精确pins相符。原103与所有失败只绑定各自旧源，不贴新成绩。"},
 {"id":"S1-C08","initial":"通过（交付与待用户门边界）","evidence":"本三件/原工具索引/actual-read-index/closure；未来v2请求及静态addendum。","assessment":"本岗不改产品/设计/五表，不代用户门。一个R1不冒N2、修复与重跑不另计波；下一S2仅可呈具体请求，仍需本组件接受及明确动作批准。"}
]
steps=[
 {"step":"S1.01","initial":"通过（有限）","output":"O04","evidence":"C01；graph17/contracts18","result":"身份/新home/旧model拒绝与布局保留。"},
 {"step":"S1.02","initial":"通过（有限）","output":"O04","evidence":"C02；disclosure23","result":"同域codec、封闭发生、三角色及整个Bundle typed根。"},
 {"step":"S1.03","initial":"通过（有限）","output":"O04","evidence":"C03；graph17/disclosure23","result":"原前态CAS、原id/同批冲突、重放/原子/unknown。"},
 {"step":"S1.04","initial":"通过（F01已回核）","output":"O05","evidence":"C04；原反例/新正负、read23/反向Task探针","result":"共享预算/期限与Task grant裁剪；未借管理proof扩权。"},
 {"step":"S1.05","initial":"通过（有限）","output":"O05","evidence":"C05；索引/根丢失拒绝和显式重建","result":"源优先完整性，重建不产生第二状态。"},
 {"step":"S1.06","initial":"通过（有限）","output":"O06","evidence":"C06；maintenance15与嵌套Bundle备份负例","result":"新根全闭包/安全恢复；无外锚不证明防回滚。"},
 {"step":"S1.07","initial":"通过（有限交付）","output":"O04/O05/O06","evidence":"C07/C08；本次实际107与静态/源账","result":"当前组件技术初判与用户接受分开，完整分享/下片仍未接受。"}
]
observations=[
 {"id":"O-DS1-01","severity":"observation","status":"带保留（影响/供料已显式承接）","location":"原5779B下一S1请求owners/conditional_owners；_documents.audit_archive:692","description":"原owner表未点名_documents；修复实际新增可选deadline关键字并传既有_Archive。锁/metadata最初也缺实际读取闭包，未来_process_task_support曾缺。","attack_origin":"静态效果闭包审读，非产品攻击。","disposition":"_documents是已批S1.04/S1.06管理/备份共享期限的必要直接机械依赖，无新布局、值、grant/端口或效果，纳入明确影响和实际owner/aux回验；不冒原表已列。锁/metadata精确源在269补齐并实际offline执行；future helper已补静态读取，未执行未来S2。","mechanical_transfer":{"class":"可机械化","destination":"受影响owner及实际check/import/resource闭包登记/dispatch前置","implemented_limit":"本次源清单与fresh镜像守卫已实施；不称永久全库闭包门已实施。"}},
 {"id":"O-DS1-02","severity":"observation","status":"带保留（原错误/损失不抹）","location":"83e2d7/collector-failure-01；a7c93a；e3749c/18e93c；9c286a/2686ab","description":"首次collector正则替换出错，首个graph stderr/完整时间封套未落盘并丢失；修正后另label实际重跑。反向探针首次heads API误用；新v3 wrapper源镜像变量预执行检查发现并在首次运行前纠正；模型2容器键误写kind数，纠为27 records/35 definitions；未来Python条目9→10纠正保留。","attack_origin":"本岗工具/元数据错误，不是产品漏洞。","disposition":"完整保留实际失败与原partial，不复原丢失stderr、不把失败当通过。新label、raw先落盘、通用lambda投影、fresh镜像/导入守卫和实际回跑承担当前证据。","mechanical_transfer":{"class":"可机械化","destination":"本岗run_bounded_v3.py与source-image/导入/源计数前置","implemented_limit":"raw-before-projection及source-origin守卫已实际执行；首次丢失raw不可恢复，且未声称通用解析器覆盖所有Markdown/工具。"}},
 {"id":"O-DS1-03","severity":"observation","status":"带保留（历史曝光/真实性限界）","location":"producer投影v2；own-projection-correction-01.json；旧run_serial.py","description":"producer34个公共trace投影曾漏provider根；自身collector源码也硬编码3个provider归一化根。两者均保留原bytes后修当前公共投影。旧collector实际源码归档ignored，公共listing明确未执行投影。","attack_origin":"公共投影/证据卫生扫描。","disposition":"原始streams/执行源码保留私有，公共路径别名化、逐件SHA和实际执行/投影区分。不倒推历史从未曝光，不把SHA、-B、ORTflag或导入索引当真人认证/零ambient或内核I/O审计。","mechanical_transfer":{"class":"可机械化（有限表面）","destination":"本岗raw/public分离、公共路径扫描与投影标签","implemented_limit":"本批有限表面检查；不冒永久全历史卫生/绝对无副作用证明。"}}
]
findings=[{"id":"F-EX-DISCLOSURE-S1-01","severity":"medium","original_status":"OPEN preserved","current_status":"CLOSED in bounded S1 influence","location":"_library.control initial self.view / Store.commit operation boundary","attack_origin":"独立静态检查生成的新home真实choice/disable，进程内G11=336","description":"原两个读scope工作94/336，合为430；公开调用仍成功而共享操作对照limit/rolled_back。","closure":identity(E/"finding-F-EX-DISCLOSURE-S1-01-closure.json"),"mechanical_transfer":closure["mechanical_transfer"]}]
limits=[
 "有限实际S1 R1，不是全产品/S4、N2或采样收敛证明；只有用户接受组件/决定继续采样与授权下一动作。",
 "没有真实trusted host/actual-user relay/B01现行隐私、完整S4转换/最终export/安全文件或外发端到端正例；这些保持not_ready并留原门。",
 "无真实模型/browser/HTTP/network/安装/业务home/发布；Linux当前环境的合成SQLite/文档/备份不能证明其他平台、全默认大规模SLO、断电/长期可靠性。",
 "无外部rollback anchor不能判断旧完整backup是否遗漏后续revoke；不得拿restore或hash替代fresh grant/host现实。",
 "同AI与自身主运行/局部P1-P5/DR/CV/S0等历史、重启/提示限界保留；未参与本对象生产，不声称fresh或异模型。",
 "实际导入/flags/镜像只证明记录的消费点与有界来源；第三方/native ambient行为未做系统调用审计，不能声明绝对零副作用。",
 "原首个graph stderr丢失不能复原；完整新label/current107证据另存。长host输出截断被标记；不以工具读过字节冒全语义审读。",
 "原global23/U01-U08/H未重裁或声称履行；未读五表正文，未用旧通过成绩给当前对象证明。"
]
report={
 "artifact_type":"Actual bounded disclosure S1 independent review R1","object":"AFKG-EX-DISCLOSURE-S1-001/current input v3",
 "recorded_at_utc":now,"unit_identity":"/root/awm_intake_verifier",
 "roles":{"executor":"/root","verifier":"/root/awm_intake_verifier","sole_recorder":"/root/awm_recorder","arbiter":"user"},
 "version_anchor":{"input":identity(B/"review-input-r1-v3/manifest.json"),"future_static":identity(B/"next-scope-review-input-r1-v2/manifest.json"),"git":"Git anchor not acquired; exact frozen source bytes identify this object. No Git action.","old_versions":"174v1/176v2 preserved; v2 carrier-only34 changes; v3 exactly5 current changes+93 additions."},
 "current_supply":{"available":True,"own_supply":identity(B/"verifier-supply.json"),"methods":"Original6 verifier+executor identity, conditional CONVERGENCE verified25e944; retained actual full loading, current verifier full and FORMATS250-310 semantic read56e768. Original16slots6executor+6verifier+4recorder remain7unique method originals, not16different files.","other_seats":"Allowed current executor/recorder supply+entry metadata read; commitment/previous full-load pointers are declarations, not certification of understanding or permanent availability."},
 "three_axes":{"structure":"Original separately spawned nonproducer verifier continues; no new agent/fresh clearing or production participation.","information":"Finite source+snapshot and original methods only, with own historical context. Parent administrative counts and specific reverse-order Task coverage hint received; original raw execution facts explicitly supplied/read after own counterexample. No parent aggregate grade, old whole quality reports, canonical records or unlisted link/import expansion.","perspective":"Same general AI; no heterogeneous/statistical independence, absolute person/agent/user authentication."},
 "read_scope":{"index":identity(E/"actual-read-index.json"),"current_source_snapshot_identity":"269 matched at7a22c9 and finalb6cc6e; source139 images unchanged; 14 future static bindings matched; 283bindings/282unique source paths.","actual_levels":"Per-source identity/static-semantics/partial/full/actual-consumer distinctions in index. No claim of full semantic reread of all269 or private methods current round.","reverse_scan":"No direct read of STATUS/run/notes/audit data, canonical five bodies, old whole quality reports, parent selfscore or unlisted product. dev/notes.py and supplied /checks/ tool facts explicitly allowed. Recorder metadata displayed historical S0 acceptance counts/pointers, not report bodies; not used as current proof. OwnE/own image directory scans only. No syscall-level complete I/O log."},
 "criteria":criteria,"steps":steps,"outputs":{"O04":"共同事实/封存/CAS/domain codec；有限核面通过","O05":"依赖闭合/索引/读取grant与预算；F01回核后有限通过","O06":"管理backup2/restore typed根；有限通过，防回滚/真实host限界保留"},
 "actual_current_execution":{"native_methods":closure["current_native_methods"],"total_methods":107,"subtests":"107 is unittest methods, not every subtest/assertion or independent samples.","static":"Ruff11 check/format --no-cache original logical paths/config; mypy43 --no-incremental/newcache; lock profiles11+41+metadata actual all exit0.","provider":"860d78 actual Python3.12.13, metadata/source0.1.0a4, exact current runtime+dev pins agree; no product import in metadata probe.","probes":["fc132b actual F01 fresh factory/cap336 positive-negative with state proofs","84701c direct get early allocation/exhaustion, management/archive deadline+reuse","v3-privacy opposite order9denials/two private-free frames"]},
 "findings":findings,"observations":observations,
 "history_and_failures":{"producer_raw":"Supplied original attempts retained: early fixture Workshop.close/GraphRead constructor/missing method errors, graph_read deadline during initial overlapping runs, mypy undefined budget. These are historical raw observations, not current source achievements; parallel load cause not proven. Numeric limits not expanded.","own":"Collector83e2d7 lost first stderr, APIa7c93a, pre-execution image mapping, count labels, public source projection corrections and undispatched-call event all preserved in tools/evidence.","source_version":"Original103 methods belongs old source; v3 current107 separately actually ran. Repairs/retries are sameR1, not extra waves."},
 "pressure_and_hints":{"present":True,"source":"Parent supplied explicit opposite-order Task-history coverage hint, administrative method/count information, requested actual completion and minimal truthful records; producer Store.get candidate also noted before v3.","handling":"Privacy probe is prompted, not claimed blind/independent extra wave. Budget F01 arose from own static boundary inspection and independent real probe. Parent result counts not used as own result; matched own receipts/AST. No request accepted to omit failure, lower limits or preselect green."},
 "correction_vs_verdict":{"product":"Original F01 remains recorded, current bounded closure based on new source actual negative/positive/facts, not executor assertion.","tool_errors":"Own tool/API/mapping/count/projection corrections recorded separately; no rewriting old failures into success or repair groups into waves."},
 "indeterminate":[{"claim":"全域质量/采样收敛/N2、真实人/host/privacy或其他平台/大规模SLO/断电/外锚防回滚","reason":"本次有限单R1/合成机制，相关真实供给与实验未发生或本质需外部锚。","disposition":"显式标注，保留后续授权门；用户决定接受有限核面或继续，不默认满足。"}],
 "wave_sampling":{"actual_waves":1,"product_new_clusters":1,"product_instances":1,"repair_retries_are_not_waves":True,"closure_statement":"No N2/convergence or user selection-stop claimed; original CONVERGENCE conditional method identity/full lineage retained."},
 "future_request":{"judgement":"具体有限S2请求可连同当前组件报告呈用户，仍须组件接受+明确动作授权；非本次已执行/已接受。","assessment":identity(E/"next-scope-static-assessment.json"),"current_addendum":identity(E/"next-scope-static-addendum-v3.json"),"conditions":"先按请求修TMPDIR fixture、CLI-B/timeout30，另版当前model golden保留独立oracle；未来最终source/effects/import closure再核；不可用整体绿授权S4分享。"},
 "mechanicalization":"F01 transferred to actual existing owner regressions; all3observations include destination/implemented limit, no unresolved transfer silently marked closed.",
 "limitations":limits,"current_product_tool_state":"No active independent product/tool session; CPU released after actual tools completed.",
 "tools_artifact":identity(tools_path),
 "initial_verdict":{"scope":"Only bounded actual S1 mechanism/currentv3 and static future proposal","criteria_satisfied":8,"criteria_total":8,"steps_satisfied":7,"steps_total":7,"product_findings_total":1,"product_findings_closed":1,"product_findings_open":0,"observations":3,"verdict":"通过（有限核面；限界保留）","user_gate":"pending user adjudication; no S2 authority inferred"},
 "conclusion_line":"AFKG-EX-DISCLOSURE-S1-001·R1当前v3｜S1-C08/08＋七步7/7｜初判通过（有限实际S1机制；F01已回核，限界保留）｜当前107/独立probe/静态与源账；用户门待定。"
}
json_path=A/"disclosure-s1-review-r1.json"
with json_path.open("x")as h:h.write(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
md='''# 实际披露S1组件独立复核 R1

当前v3有限核面初判通过：S1-C01–08为8/8，原七步7/7；发现1项中等产品偏差，已独立回核闭合，当前未闭产品缺陷0，保留3项观测。用户组件门仍待裁定；本件不授S2或完整S4分享。

## 对象、供给与独立性

对象AFKG-EX-DISCLOSURE-S1-001，当前输入269件v3，SHA256 c28f8c14df0a185b5a36fd28150c3f51c6a0194a63c41ff33cc18a8c950c5cb5。未来S2静态附面14件，SHA256 f9a781b29a5b80d17e1618dd8bea158e5aecadf8e3fd1b6be28571a7062fe6fc。最终283条绑定/282唯一源均现件/快照吻合；139件当前镜像同字节。Git提交锚未取，以冻结源字节为版本锚。

复核单元/root/awm_intake_verifier；executor/root、唯一recorder/root/awm_recorder、arbiter用户。原独立非生产上下文延续自身主运行、局部P1–P5、DR/CV和有限S0历史，不称fresh/异模型或统计独立。当前原方法身份25e944核同，原全文实读谱系保留；56e768增量完整实读verifier及FORMATS相关字段。原16角色槽是6+6+4、7个唯一原件，不是16份不同文件；供应回执不认证理解、真人身份或永久可用。

有限读取层级见[逐源索引](../evidence/disclosure-s1/verifier-r1/actual-read-index.json)：身份核字节、AST/效果闭包、相关正文/完整差异、实际消费和全文语义分开。没有声称269件全部全文审读。未读父aggregate评分、旧整轮质量正文、五表正文、STATUS/run/notes/audit数据或未列递归链接；dev/notes.py和限定checks原始工具数据为显式准读。角色回执曾显示旧S0接受计数/指针，不是旧报告正文或本次证明。所有exec在AstroFairy，组织只读；只写自身报告/证据，未改产品或五表。工具边界是命令/源/导入轨迹声明，不是内核全I/O审计。

## 逐判据

| 判据 | 当前初判与实际依据 |
|---|---|
| C01 | 通过：store11/protocol13/packet3/receipt3/Package2/Bundle2/Profile1/backup2不变，原数值不变；27个Record kind、35个定义。模型canonical H为ac58781d9b5826dcb1c3d2fe8976beb3dec768b1c0a5813a4fc94f4f4abaae1f。新身份/旧model拒绝与原值算法由当前contracts18/graph17及定义差异支撑，无迁移/重标。 |
| C02 | 通过：同域codec核原命令、同批Offer内容、精确Package发生/owner/三角色/新发生头；整个canonical Bundle进typed根。disclosure23和真实备份漏根反例，任意文本hash不当Ref/grant。 |
| C03 | 通过：实际跨kind/同批原id冲突、旧允许重放/重指、两连接CAS；graph17含逐写故障、rollback和COMMIT unknown，未把未知说成功或盲重做。 |
| C04 | F01回核后通过：公开调用与显式共享对照均单一430工作预算；tight336均拒绝且proof不变，默认正例实际record存在。get分配前拒绝、耗尽不复活；管理/档案期限拒绝。反向私有历史先于Task的9次Ref请求均not_found，issues/neighborhood无私有节点或标记。 |
| C05 | 通过：缺head/index/Bundle不解释成无许可/撤回；按封存源完整核后显式重建，同cut一致，无第二权威状态。 |
| C06 | 通过：maintenance15与disclosure真实根清单/restore/漏嵌套Bundle拒绝；恢复不自动export/grant，无外锚不证明整段回滚或遗漏后来revoke。 |
| C07 | 通过：当前六目标107方法另行实际串行；Ruff check/format11、mypy43、新cache/no-incremental、offline core11/search41锁与metadata均exit0。实际Python3.12.13、包/源码0.1.0a4、runtime/dev精确pins吻合。 |
| C08 | 通过：本报告/JSON/工具账区分初判与用户门；单R1不称N2/采样收敛，下一具体S2提案只静态核，不授动作。 |

## 原七步与输出

| 步骤 | 当前有限结论 | 主要证据 |
|---|---|---|
| S1.01 | 通过，身份/布局/旧model拒绝 | C01，graph17/contracts18 |
| S1.02 | 通过，封闭域codec和typed根 | C02，disclosure23 |
| S1.03 | 通过，CAS/原id/原子未知 | C03，graph17/disclosure23 |
| S1.04 | 原F01闭合后通过，grant/共享预算期限 | C04，独立原/新反例、read23/反向Task |
| S1.05 | 通过，完整性与可重建索引 | C05，漏根/缺头拒绝及重建 |
| S1.06 | 通过，backup2/restore真实根 | C06，maintenance15/嵌套Bundle |
| S1.07 | 通过，实际有限证据交付 | 当前107、静态/来源与本三件 |

O04共同事实/事务/codec、O05闭合读取/索引/grant、O06备份恢复据以上有限核面通过；不扩成完整分享或整版验收。

## F01：原偏差与独立闭合

[原OPEN](../evidence/disclosure-s1/verifier-r1/finding-F-EX-DISCLOSURE-S1-01.json)保持原字节。_library.control的initial view与Store.commit原分成两个读操作，独立新home探针测得G11为94和336；同一操作430。仅进程内收紧到336，公开路径仍返回成功，显式共享对照limit/rolled_back。该预算反例来自本岗静态检查，不是父侧隐私时序提示。

[独立closure](../evidence/disclosure-s1/verifier-r1/finding-F-EX-DISCLOSURE-S1-01-closure.json)绑定当前源与实际fc132b/84701c。Library写入口统一上下文后，两种调用默认均单一430且实际新record存在；tight336都拒绝、proof不变。get cap1在分配前拒绝、耗尽不复活；实际管理archive正例7节点，注入期限后无完成的late hash，archive deadline0拒绝、后续可复用。机械化承接为现有disclosure owner新增四条真实回归，当前23方法已实跑；原资源值、CAS和事务certainty未变。闭合只适用这组真实反例与影响域，不证明默认上限规模/SLO或所有未来消费者。

## 实际工具、失败与观测

当前独立六目标为graph17、graph_read23、maintenance15、disclosure23、contracts18、workflow11，共107个unittest方法，不冒每个subtest/断言都是独立样本。各完整streams、源与导入回执在[本岗证据目录](../evidence/disclosure-s1/verifier-r1/source-image-v3.json)，工具账索引实际argv/UTC/exit/源H。Ruff用原逻辑路径/配置和--no-cache，mypy显式新cache及--no-incremental。候选解释器用原项目相对argv不resolve，所有candidate child事前-B/ORT1，TMPDIR独占；未写共享.test-runs。没有当前存活产品工具。

原174/176及其103成绩保留；v2只修34公共trace投影，v3五源变动和93新增独立核同，不贴旧成绩。供料原失败中的fixture/API错误、初次重叠运行的deadline、mypy旧undefined budget保留，不能证明并发负载是deadline原因，也未加大限值。当前判断依靠本岗新源实际结果。

- O-DS1-01（观测，带保留）：_documents原owner表未点名；增加可选deadline并传既有_Archive，是已批管理/备份期限的必要直接机械依赖，已纳影响/实际回验，无新值/布局/grant/领域端口或效果。不冒原表已列。锁/metadata最初缺实际源闭包，269补齐后独立offline执行；未来direct helper也已补静态读。机械化去向为送检前实际import/resource/effect/owner闭包，未称永久全库门已实现。
- O-DS1-02（观测，带保留）：首个collector83e2d7正则失败，首个graph stderr/完整时间封套丢失；原partial保留，修后新label实跑。反向Task探针初次heads API误用；v3 wrapper映射在首次执行前查出纠正。模型2容器键纠为27records/35definitions，未来Python条目9→10纠正。均为工具/元数据改错，不是产品漏洞或新的波。新collector先存raw再投影、源/导入守卫已运行；首个丢失raw不可复原。
- O-DS1-03（观测，带保留）：producer公共trace曾漏provider根，本岗collector源码也硬编码三个归一化根。原bytes私有保全，当前公共listing标为未执行路径投影；完整原源码/原streams与投影分别H绑定。不倒推历史从未曝光或永久全历史卫生已完成。公共路径扫描/raw分离可机械化；不把SHA/-B/ORT/镜像当绝对无ambient/身份认证。

长host输出的截断、一个未派发exec、各原始工具失败在工具账明确留痕；不以工具读取全字节冒模型全文审读。完整原输出只存一次并可按SHA/文件/receipt index定位。

## 提示、不可判定与下一请求

父侧明确提示“先披露、后建Task”的覆盖方向；本岗实际执行、如实标记提示，不称干净新波。行政计数与修复者所述结果不作判断依据，107/43由本岗实际回执取得。没有为赶收口降低判据/限值；产品F01改判依据当前反例回核，工具/API/计数/投影改错另列，未抹原错误。

仍不可判定并显式保留：单R1的全域质量/采样收敛或N2，真实host/actual-user relay/B01当前隐私和完整S4转换/export/安全文件端到端，跨平台/真实模型/默认大规模SLO/断电/长期环境，及无外锚的整段回滚。原CONVERGENCE全文谱系和当前身份保留；此次不声明收敛、选择停或代用户决定接受有限采样。没有产品/SQL业务/网络/安装/HTTP/browser/model/业务数据/外发/发布，合成机制不能替代这些证明。原23项、U01–U08与H未重裁或称履行。

[未来S2静态核定](../evidence/disclosure-s1/verifier-r1/next-scope-static-assessment.json)及[v3补充](../evidence/disclosure-s1/verifier-r1/next-scope-static-addendum-v3.json)：具体提案可呈用户，但须本组件接受和明确S2动作批准。未来先按请求修TMPDIR fixture与CLI-B/timeout30，保留原golden，另版当前model fixture须有独立语义oracle；最终source/helper/effects闭包在实际执行前再核。未执行任何未来S2目标/改helper/生成golden，不可为了whole-file green隐含实施S4。

AFKG-EX-DISCLOSURE-S1-001·R1当前v3｜判据8/8＋七步7/7｜初判通过（有限实际S1机制；F01已回核，限界保留）｜当前107/独立反例/静态与源账；用户门待定。
'''
md_path=A/"disclosure-s1-review-r1.md"
with(W/"report-skeleton.original.md").open("xb")as h:h.write(md_path.read_bytes())
md_path.write_text(md)
for p in [md_path,json_path,tools_path]:
    p.chmod(0o600)
    assert not re.search(r"/home/[A-Za-z0-9_.-]+/",p.read_text()),str(p)
    print("FINAL_FORMAL",json.dumps(identity(p),ensure_ascii=False))
print("ACTUAL_FINITE_CONCLUSION","8/8 criteria;7/7steps;1medium closed/0open;3observations;107current methods;singleR1, user gate pending")
