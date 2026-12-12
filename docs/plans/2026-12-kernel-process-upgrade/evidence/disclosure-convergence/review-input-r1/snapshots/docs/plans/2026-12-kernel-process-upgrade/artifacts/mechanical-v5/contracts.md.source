# 机械片共同契约 MC v5

2026-12-10。本件为披露局部定稿采用后的新规范候选，待本轮规范及七片v5用户门；不是产品已实现的schema。旧MC4保持历史身份。
上游为[已批准总计划v2](../total-plan-v2.md)、已接受主设计/技术选择，以及[已采用披露定稿](../../../../optimization/2026-12-kernel-process-upgrade/share-disclosure/p5/acceptance.md)。
本件只具体化已有语义；发现权限/一致性/领域含义需要新选择时停相应片并回设计，不由执行时自行决定。
所有修改先落实本规格/受影响机械片及汇合，不能“先编码再补契约”。

## 1. 格式及表示

S0落实新协议/受信定义，S1落实全部新根/策略消费者；现有store11/packet3/receipt3/Package2/Bundle2/Profile1/backup2值与布局不变，不能只改model标签而漏codec/policy。表中原格式升级理由为主设计历史，当前只按本列做新源回验。旧格式/字段直接拒绝，不设迁移/别名/回退解释器。

| 面 | 当前观察→候选 | 实现单源/原因 |
|---|---|---|
| protocol | 当前12→候选13 | _contracts.PROTOCOL_VERSION；本次披露控制/完整Offer/现行上下文端口改变，原计划机制保持 |
| stage packet | 当前3维持3 | _contracts.STAGE_PACKET_VERSION；精确目标/epoch/context与大原文入口 |
| receipt projection | 当前3维持3 | _contracts.RECEIPT_PROJECTION_FORMAT；固定图cut/历史与当前评估分离 |
| main store | 当前11维持11 | _store.STORE_VERSION；权威负载换成Commit，不识别旧event/asset事实表 |
| graph model/definition manifest | manifest1维持，受信定义产生新model H | 可信定义manifest格式1，其canonical摘要进入Commit.model；未知身份拒绝 |
| ProcessFrame/cursor | 新1 | 格式1，游标绑定cut/query/grant/format；不能只用task seq |
| canonical asset package/bundle | 当前2/2维持 | _library唯一领域codec；类型化evidence和结构化profile实质改变，明确升级 |
| profile content | 当前1维持 | package.content中的结构化格式1，不接受旧任意文字profile作为新结构 |
| backup manifest | 当前2维持 | _maintenance；Commit/owner heads/闭包/内容清单改变，旧备份不自动迁移 |
| 内容/member/snapshot/认证文档节点与archive/BagIt | 维持现行 | 不因图包装改值算法/成员描述符或归档节点；S0对当前常量/清单逐一核实际未变 |
| viewer descriptor/lease protocol | 新1 | 私有派生运行资源，排除备份/分享/任务事实 |

新格式的值确实变了才产生新值身份；同一合法Package规范字节被不同Record引用仍是同一package ref。
不得把RecordRef/当前头/本次时间附进Content/Member/Snapshot/Package的值哈希来制造新身份。
包格式2的规范值与格式1不同，不宣称把旧包自动转换后还保留原摘要；不做此转换或旧包兼容。

规范字节使用现有canonical：UTF-8、sort_keys、紧凑分隔、ensure_ascii=False、allow_nan=False。
入口限字节并拒绝重复键/不可UTF-8/非有限数/未知字段。结构数组按本节规定排序，用户原文和Plan展示顺序保留。
整数拒绝bool；JSON给浏览器的标识/摘要/序号和可能超JS安全整数的计数使用无损十进制文本，
Python内部计数仍为int；不改变历史规范值字节来迁就浏览器。

## 2. 共同图类型与存储

记号：H为SHA256小写64hex，U为运行时生成uuid4的32hex，K沿现有NAME规则；字段集合封闭。

| 类型 | 精确字段与检查 |
|---|---|
| Owner | task=`{type:"task",id:U}`；library=`{type:"library",scope:"personal"或"team"}`。scope不是账号权限 |
| StreamHead | `{commit:H,seq:int>=1}`；空流为null，不用序号单独标识状态 |
| RecordRef/RelationRef | `{store:U,commit:H,key:K}`，角色定义核其实体类别、owner、kind及出生批 |
| 批内Ref | `{local:K}`，只能指本Commit；与外部Ref的联合类型无其他字段/歧义 |
| Record | `{key:K,owner:Owner,kind:K,format:1,value:object}`；value严格按可信kind表，不扫描任意文字猜Ref |
| Relation | `{key:K,kind:K,format:1,anchor:Ref,source:Ref,target:Ref,value:object}`；anchor必须本批新Record，owner归anchor |
| Footprint | `{owner,access:"read"或"write",expected_head:StreamHead或null}`；仅write另有`next_seq`，必须原序号+1/首批1；每owner唯一 |
| HeadChange | `{owner,slot:K,expected:RecordRef或null,next:Ref或null,basis:[Ref]}`；每(owner,slot)唯一，全部expected核同一前态；slot参数由登记模板核，不任意写 |
| Commit payload | `{format:1,model:H,store:U,nonce:U,footprints:[],records:[],relations:[],heads:[]}`；nonce不可复用，digest不在payload |

records/relations按key排序、共用本批键唯一命名空间；footprints按Owner的canonical字节、heads按Owner/slot排序。
关系值没有特殊附加字段时为`{}`；新kind/字段/角色/slot/writer/模型身份未知均拒绝。
同批互引保持local形态再哈希，封存后由本Commit摘要展开；不把尚未存在的digest写进payload求自指。
外部Ref只指已封存历史，单历史Ref不自动CAS其owner最新头；实际关键当前状态读取必须有read/write足迹。

SQLite保留内容存储和可靠事务机制。新事实表为`graph_commits(digest,payload)`，只接封存规范字节；
owner流、record/relation、语义头的查询表只作可重建索引，不能给独立领域写权。
同一BEGIN IMMEDIATE内固定/核全部准入读取、前提、计数、定义/权限及头，插一Commit后仅推进write流。
失败整批rollback；提交不确定性沿现有_transaction_failure保留unknown，不改为成功/盲目重做。
索引缺/损坏/漏行不能作为事实不存在的证明；完整状态查询先按已核Commit核所需历史，重建显式管理动作。
所有领域共用同一提交入口；禁止旧events/asset_events事实表与新图双写，禁止消费者独立SQL拼真相。

新store metadata唯一行固定`version=11,store_id=U,model=H`，新建时供应，恢复副本保持原store_id；
`graph_owner_entries(owner,seq,commit)`、record/relation定位和`graph_heads(owner,slot,ref)`均可重建。
首版不加入认证检查点/跳过完整历史的优化；普通维护不自动修复旧格式或损坏历史。
backup format2键为`format,store,store_id,model,created,cut,commits,content,files,excludes`：
cut固定管理owner/head，commits为闭包内全部digest清单，content为所引用不可变内容/文档根清单，
files仍为workshop.sqlite3及存在时documents.sqlite3的字节/hash；excludes保留现行项并加入viewer_runtime。
固定主库cut后再备份append-only文档档案，核所有根/参与者；文档/内容先写后主库提交，失败只留无权威孤儿，不拆source/child主库原子性。
恢复新目录/restore.pending纪律保留，缺任一参与历史/根/文件或分叉拒绝；无外锚不声称能检测整段回滚。

可信manifest有`format,kinds,relations,heads,commands,policies`六键；每项具名/格式/封闭schema、
角色/端点/owner/anchor/基数/允许writer及安全显示、blob/值地址字段和导出类别。
policy仅登记可信代码中的具名版本，不解释任务字符串/动态导入/任意表达式；manifest hash不是处理函数正确性证明。
全14个P3家族及具体kind在[领域字段表](domain-fields.json)枚举，S0按表出schema/类型，S1做通用结构检查。

## 3. 读取与领域接口

公开读取的封闭Query/输入cut/节点边/覆盖/完整性/assessment及四GET参数回包错误单源为[RC2](read-contract.json)，
不是实现时另选的JSON形状；GraphRead提供`query(...)`、`resolve(ref)`、`neighborhood(ref,roles,cursor)`、`heads(owner)`及`task_view`/`library_view`，
均消费同一个只读上下文：store/model、明确请求cut、query、可信grant和资源策略。
Python新增导出的`GraphRead.open(home,task=TaskKey)`只读context manager，Store只读工厂使用mode=ro，
无库/restore.pending/未知版本拒绝且不mkdir/建表/注册能力/准备搜索。trusted grant由入口从该Task的固定来源生成，不接受模型参数自加scope。
管理性读取由备份/审计/无task身份命令的明确内部入口供应，不能由viewer路由或普通Task参数选择管理grant。
CLI next/inspect/graph及viewer采用该只读入口；已存在writer Workshop的next/inspect同样委托相同纯查询，不再通过创建Workshop来做无库读取。
`resolve`单Ref只声明局部认证；当前状态/完整邻域/缺失检查必须完整核其所需owner历史。
闭包含共享写Commit、已固定read前提和外部Ref出生批；显式请求头冲突即拒绝，内部owner只扩到必要最小前缀。
所有scope/Ref/字节/工作量/深度及Python/SQLite期限在消费点计数；read-only busy_timeout受剩余read deadline约束，不沿默认30秒拖过5秒目标。超限明确unavailable/局部覆盖，不跳验。

内部完整cut可以含未授权owner，不能把它的正文/私有owner清单/批原文放进模型/窗口响应。
对外ProcessFrame.cut携授权面heads及绑定内部cut的opaque proof digest；完整内部cut只留可信读取上下文。
`ProcessFrame={format,cut,nodes,relations,coverage,integrity}`六键；format=1，规范次序固定。
节点页50/max200、关系100/max400、label预览160字符，完整原文经已有认证文档按需读。
帧节点/边保存精确来源，当前assessment/导出观察另列独立表示及身份；图布局不参与确认/检查/完成判断。
cursor封闭负载含format、cut身份、query、grant身份、位置，并经服务端认证/绑定上下文；不得跨源/跨grant/换头重用。
HTTP游标用HMAC-SHA256绑定进程instance、opaque cut/query/grant摘要与offset，URL-safe编码；
服务端只缓存有界cut描述符，不缓存第二份权威图。上下文被逐出则明确cursor_stale，不能换成当前头续页。
认证文档节点/档案格式不变：新帧派生文档归明确Task或受信管理读取，viewer不能把无Task的管理文档当公开资源；
固定source文档以可信grant逐根核，不用“知道hash”代替权限，不为viewer查询初始化不存在的主库或源档案。
GraphRead本身只读；展示适配器仅在已有主源核验后按RC2将固定派生表示写入既有认证文档缓存（可建派生档案），
与源读取/主图写入隔离，失败明确view_unavailable，不成为第二状态权威，不能借缓存跳过源核。
GraphRead无任意SQL/path/写图、scope遍历扩权；捕获source_document只授权固定快照，不能读其源未来Task史。

TaskView负责Agreement/Plan/问题/确认/work_ready/Review适用/失败/关闭，LibraryView负责质量/选择/激活及管理性当前披露控制，后者不参加普通Task可选/skip/ready。
视图从图查询，不存可独立修改State。Runtime Adapter先封Call，事务外做效果，后另批Observation。
`Workshop.start/submit/invoke/check/prepare_delivery/next/inspect/deliver/learning_task/validation_task`保留职责入口，
输入/输出形态改按协议13；删除旧State/replay(events)权威链，不造旧签名兼容别名。

## 4. 任务命令与用户输入

命令op及精确required/optional字段见[命令表](command-fields.json)，由同一表供应parser/schema；
既有expected_seq为可选独立范围序号前提，不拿它当版本Ref/确认目标，消息幂等先识别原输入再核新提交前提。
所有新work（request/invoke/check/publish/review/prepare-delivery/complete）另必须带
`expected_context={agreement:RecordRef,plan:RecordRef,confirmation_epoch:RecordRef}`，原目标不自动刷新。
TaskView在同一次准入事务核开放/refined/适用Plan/确认或有效skip/无pending，另核权限/预算/目标。

Plan命令不提供任意图写入：`plan`给非空Intent定义/已有同Task IntentRef、display_order、完整dependencies、reason/basis和expected_agreement/base_plan。
`plan.patch`给同样前提及remove/upsert/order/dependencies，生成并校验完整新Plan；upsert可复用未变Intent。
dependencies每项`{after:logical_key,before:logical_key}`，端点都是本版成员；无自环/重复/环，多前置AND。
同名不证明同义，不跨Task共用Intent。纯重做不新Plan，只新Call关联旧Intent/responds_to；前置改变不转移旧Call的Plan。

answer.kind为context或decision，message_id沿NAME的80字符上限，完整规范输入经唯一InputCodec保留/比对，不只按text去重。
InputCodec的不可变原输入文档与声明的typed引用/图关系同批核字节一致；备份/历史读取使用同一codec，不能藏不可解析Ref。
同id同完整规范输入返回原提交并另算当前效力，异输入拒绝；不得只刷新目标/epoch后自动重发旧决定。
context保留原文，reply_to可无；命中当前问题才清该pending，历史晚答不清新问题；未知/错owner拒绝。
context推进Agreement、旧Plan陈旧；可原子携task范围skip/require，不能把混合新要求当纯批准。

decision载`{action:"accept"|"skip"|"require",scope:"brief"|"task",target,expected_confirmation_epoch}`。
brief只允许accept/skip，target为`{agreement:Ref,plan:Ref}`且Plan须当前适用；task只允许skip/require，
target为`{task:TaskCreatedRef,agreement:Ref,plan:Ref或null}`，Task/Agreement及形成决定时当前适用Plan均核同一准入前态；
仅task控制在尚无适用Plan时允许显式null，不把它当brief内容批准。两种均核原epoch，不能只凭Task相同忽略约定/计划目标已变；
context携decision仅限task分支，先核所见前态Task/Agreement/Plan/epoch，再原子生成新Agreement/输入/控制事实，不能拿生成的新头补旧前提。
brief accept/skip不推进epoch；task skip/require以该Input成为新epoch；初值为TaskCreatedRef。
require不改约定、撤销skip效力并要求在其后重确认；普通/晚答不隐式批准，沉默/超时无决定。
原文确认包含完整Agreement字段/Plan意图与依赖声明，不用摘要替代；用户不维护Ref/epoch/节点。

Capability新增不可变admission=context/work，默认work；context仅effect=read且无formal outputs，所有新Call仍require_open。
file.capture与model request是work。contract_ref固定admission和原合同；late report/observation从原Call取关系，不换当前头。
context调用可在未ready阶段提供只读准备；不得靠read名称绕过终态、权限或伪造formal outputs。

Call还固定`operation`（已存在的capability+canonical输入摘要规则，model输入为purpose/refs）及
`reconciler:null|{name,contract_ref:H}`；仅write能力可声明已注册read reconciler，writer封存前核其输入合同接受
`{call:原writer RecordRef}`并把完整canonical read definition另存为不可变blob；writer definition里的名字不能替代此独立身份。
先将候选Commit的全部payload固定并计算摘要，用所得候选writer RecordRef核该read输入合同，
核验不得修改payload或合同；复算摘要必须相同后才提交。实际Ref不写回本Commit负载，避免自指；
任何合同不接受该精确输入都在效果前拒绝，不以仅验证某个替身Ref冒充实际校验。

`invoke`只有识别为精确恢复时才走原reconciliation分支：parameters严格仅`{call:已封存writer RecordRef}`，
同Task、原Call.effect=write且在本次新Call之前；已注册read能力的name和canonical contract_ref逐字匹配原writer.reconciler。
新read Call在出生时封存`reconciles`关系至原writer，不从任意UUID/文本猜目标；目标不符、合同漂移、跨Task/不可读目标拒绝。
恢复不作为新work、不要求当前Plan已确认，绑定原writer的Agreement/Plan/Intent/epoch而非当前头；
拒绝宿主另附不同expected_context/intent_refs/responds_to来重贴来源。它仍require_open，并消费原effects/预算/重复operation约束，
不授予新的write或任意formal output路径。普通context限制不因read名字放松，只有此精确分支可产生原恢复合同允许的证据输出。
关闭后不新启恢复Call，已开始恢复的合法晚到Observation仍按原Call保留。

恢复Observation仅实际tool来源、status=ok且固定read输出合同通过时可携`reconciliation`：
`{target:{call:writerRef,operation:原writer.operation,contract_ref:原writer.contract_ref},final:bool,result:JSON,basis:text}`。
final严格bool；false只是一份未最终确认的观测，保留原未知。true还核三目标逐字相等、basis非空、result通过
原writer固定output合同，result.outputs按完整成员值多重集包含于本次read实际捕获outputs，内容根可读/身份正确。
不凭模型report或跨合同声明解除unknown；全部Observation与冲突保留，TaskView沿原确认/冲突规则解释，不写最后status权威头。


Review精确字段/关系及FrozenCheckerIdentity/ExistingExactTarget见domain-fields表；snapshot值和本次snapshot发生关系
独立于target_value保留。Review固定当前Agreement/criterion fingerprint/snapshot及原producer合同；revision只作该Agreement
修订链的正整数序号，不能以相同数字替代Ref。内容相同但snapshot发生不同仍保留当次依据，不自动复用/抹去失败。
语义Review无checker Call/合同，tool Review必须满足原review_is_grounded的Call/合同/参数/result/evidence条件；
当前checker注册身份核验只进入独立assessment，不回写历史Review。所有别名的封闭字段/原精确校验函数在领域表明示。

## 5. 资产、来源及分享

Package格式2保留name/scope/kind/summary/tags/content/evidence/version/base和原可选applicability/dependencies/invalidation字段；
类型/计数/名称等沿既有值校验，format固定2。scope仍personal/team，不是账号权限。
evidence是带id的封闭联合：external=`{id,type:"external",source,note}`；local=`{id,type:"local",records:[RecordRef],note}`。
所有local引用由唯一PackageCodec正规化关系/核原字节；不可解析/越权引用不得以文本声明冒充本地可信关系。
profile.content=`{format:1,entries:[...]}`，entry有key/guidance/applicability/evidence_ids/nature，
nature为recommendation或standing_user_instruction；evidence_ids必须属于本包且local可解析，结构通过不等于语义有效/已获用户激活。

Library质量candidate/验证/trial/stable/retired与选择enable/disable及条目activation/revoke是不同事实。
family目标是scope/name，version目标是精确package ref；条目激活固定精确已采用Package和entry_key、真实用户来源/future_tasks/plan_confirmation值及原控制前提。
created只在仍adopted/selectable、存在本地明确激活、适用无冲突时固定初始skip来源；否则默认确认，task require优先。
导入/新版本不继承激活，停用阻断未来选择/已固定历史不被删，重新enable不重建已撤销激活。
共享底座S3先于学习source/child，S4补其余质量/选择/身份并回验S2非空创建，不固定返回空库。

便携bundle格式2为`{format:2,source_ref:H,ref:H,package:<Package2>}`：source_ref是发送者原canonical包身份，
ref是实际传输package的规范字节摘要，逐字核验；两者不能混称。source_ref只是一项发送者来源声明，不是接收者已证明的包或质量。
外部证据包无需改值时两摘要相同；有本地证据时，唯一PackageCodec按以下确定转换，不改变发送端原Package/质量/选择/激活：

1. 用发送者现有可信grant解析每个local条目的全部精确RecordRefs，并核原Package/证据id及其字节；没有该权限或来源缺损先拒绝。
2. 保留该条目的id与note，将type变为external、移去records；source取UTF-8规范JSON字符串，封闭描述符为
   `{format:1,claim:"sender-declared",package_ref:source_ref,evidence_id:NAME,record_refs:[RecordRef],content_refs:[H],locally_verifiable:false}`。
   record_refs按规范字节排序/去重，仅作发送者声明文本，不登记成本地图关系；content_refs仅为这些获准记录直接登记的blob值身份，
   按规范顺序去重，不遍历原始Task/共享批/未来流，不将hash视为读权限。没有直接blob则空数组，不编造内容；原证据note也仍是发送者声明。
3. 其余包字段、profile.content及evidence id完全保持，原内容字节和身份不因转换漂移；转换后的包有新ref，
   原version/base只作为该传输值的发送者谱系保留，不谎称新ref已继承原本地质量，也不无痕写回原包。
4. 导出前核所有实际传输字段（含name/summary/content/provenance/note/描述符/依赖/base等），仅分享用户明确请求的资产；
   默认不夹带Task原文/附件/ProcessFrame/私人profile/viewer凭据，不因省附件就宣称隐私已证。
   有私人文字/不允许公开的来源身份/超原字段或总量预算则拒绝，不静默删改后保留旧摘要；可另提出明确新候选供本地验证再分享。

接收端先完整核bundle字段/摘要/Package2结构及全部evidence/profile引用，传输包只允许external证据；
未转换的foreign local仍拒绝。sender-declared描述符只是不可本地核验的来源文字，不能自动解引用、扩大grant或升格成本地证据。
发送方身份/来源真实性并未由摘要证明；界面和候选说明保留来源/限界，不产空白“验证通过”。
导入仍走既有本地propose语义：保留实际传输的内容/条目/evidence及可选任务知识字段，
在同一Library前态用本地当前family质量头作为base、该family已发生最大version+1构造新的canonical Package2候选；
不将发送者base写成本地base关系，不拿外部version冒充本地顺序。仅format/version/base因本地构造确定变化，
发送者原source_ref、传输ref和完整bundle_ref存入新asset.package的import_source，三者与本地candidate ref分列；
bundle_ref为本地不可变内容根，原外部声明可追溯，绝不声称四种身份相同。新候选仍须精确本地验证/采用，无激活继承。
若传输ref已是本地同值Package，返回该既有ref并保留原质量；否则以Library owner内的精确transport ref查询已封存import_source映射，
已有映射返回原本地候选ref，不重建版本/重置质量/激活。新导入映射随candidate在一次Commit封存，竞争只允许一个，
投影可由图重建；需要rebase时另走明确的新候选动作并重新验证，不能用重复import暗中刷新base。

## 6. HTTP、凭据与运行资源

具体参数单源为[resources.json](resources.json)；实现放_limits/可信viewer配置，不复制散落魔数。
Waitress3.0.2仅封闭WSGI适配，Cytoscape3.35.0固定本地JS，既有完整许可/原件hash见技术采购，绝不远程CDN/unsafe-eval。
浏览器测试选用独立外部测试工具Playwright1.61.0及其官方固定Chromium1228，不是运行依赖；
一手元数据/许可/版本来源见[研究目录](../../evidence/slices-sources/browser-test-tool.json)，
额外pyee/greenlet/浏览器/driver许可与实际制品身份由S0采购检查取得，S5只用已核定的显式工具路径，不自动改全局env/下载任意浏览器。

| 路由 | 方法/身份/负载 |
|---|---|
| `/`及固定`/static/...` | GET/HEAD，只有打包白名单无业务数据；不作目录服务器/接受任意文件名 |
| `/v1/frame`、`/v1/record`、`/v1/document`、`/v1/assessment` | GET/HEAD，client bearer、绑定instance/grant、限query/响应；无请求体，ETag绑定完整对应表示 |
| `/v1/lease` | POST，client bearer/相同Host-Origin，无请求体，只续本进程单调lease，不改Task/授权范围 |
| `/control/register` | POST，仅私有descriptor的control bearer；JSON严格`{instance,task}`，服务器从可信Task入口/固定来源生成grant并私返client/token，不接客户端自选home/任意scope |
| `/control/stop` | POST，仅control bearer，无body；进程自身退出，不杀描述符里的PID |

loopback固定127.0.0.1、随机可用端口；Host必须匹配实例，Origin存在时必须本源，浏览器数据端点另核同源请求，CLI无Origin不等于免鉴权。
不信代理身份头、不开放CORS；未知方法/路由、跨源、缺/错/过期凭据/重放实例失败关闭；日志/错误不含令牌或原始请求headers。
描述符0600/父目录私有，filelock单实例，实例challenge验证后才复用；不得以端口存在或保存PID推定身份。
POSIX核运行目录/文件lstat、所有者、权限及受控打开；不能拿Windows的chmod读写位当ACL保密证明。
没有已核私有运行文件保护后端/实际权限时不启动viewer、返回text；新增viewer平台能力按S6实际范围说明，不削减既有core渠道承诺。
opener私读control/register响应，用URL fragment交固定页面立即清除地址/历史，后续内存header鉴权，CLI/模型只得无令牌状态/恢复命令。
client token只续自己lease，不注册scope；control secret不交页面；重启换instance及全部凭据。令牌属于受信本地进程/浏览器边界，不防恶意宿主。

单调监视器独立于HTTP worker，只有有效已鉴权client续租算客户端，不以socket活跃/pending Task延长生存。
无人有效租期后的idle期限驱动收口；Waitress墙钟/close/dispatcher timeout不是退出证明。
期限到仍有busy worker时只允许该只读viewer自身有界终止，不发未知目标信号；下一启动只清理核实归本实例的派生残留。
测试父进程如需强制回收，也须使用本方spawn且内核身份可核的活句柄；不能核则不发signal并留失败，禁止保存PID/killpg/pkill式清场。
实际墙钟回退/worker挂起/慢连接/无有效client/重启/退出需S5/S6进程观测，工程期限不是硬实时OS保证。
图节点用普通canvas标签，详情textContent，CSP拒绝unsafe-eval/外链脚本/任意HTML；遇Function后备分支不松CSP，失败留证并回技术选择/text降级。

## 7. 共享产物与实施文件

共同逻辑职责采用少量深模块：_contracts输入与schema；_graph共同类型/定义/封存及GraphRead；
_store SQLite/内容/索引；_kernel纯TaskView/policy；_library唯一PackageCodec/LibraryView；_runtime协调命令与效果；
_viewer HTTP/lease进程适配及`viewer_static/`本地文件。不为每行再造转发类/多数据库抽象。
_graph是共同核心，必须加入governance.core_files，_kernel不再保留领域State重放权威。
物理名落实如需调整，先同步七片/命名接线并独立核影响，不用移动代码规避core审查。
所有consumer通过GraphRead/纯领域视图，不自拼SQL或维护独立关系/批准条件。
CLI新增`graph TASK --query FILE [--cut FILE] [--cursor VALUE]`、`identity [--task TASK]`及
`view TASK [--no-open] [--stop]`，start增加`--viewer auto|text|browser`（默认auto）。
auto/browser都须可信宿主/首次环境准备明确授予背景进程/浏览器能力；模式参数本身不证明获准，缺能力则text与原因。
Python Workshop不启动窗口/后台进程；CLI只回无秘密状态，control/register与opener私传响应，不把带凭据URL写stdout。
S6才以固定源码/制品/环境独立核接受；候选版本拟0.1.0a5，实施时只在_version单源供应，不标为已发布/创建tag。

## 8. 披露闭环的机械接线（已采用语义）

精确运行字段/端口唯一来源为[已采用contract.json](../../../../optimization/2026-12-kernel-process-upgrade/share-disclosure/p5/contract.json)，旧candidate状态由acceptance.md追加采用覆盖，不重写历史。domain/command/read/resource表是本规范机械投影，不是新领域选择。只新增asset.disclosure；Offer是现有内容库值，完整Bundle和审阅使用现有Codec/认证文档。Store.commit/GraphBatch和底层模型六键结构不变，不新增审批表/TTL/全局epoch或动态策略。

prepare_share绑定精确package发生、store/model/nonce、完整规范Bundle及purpose。管理性分享允许candidate/trial/stable/retired，但不改变质量/Task selectable。独立读grant按本次共享Budget解析全部local Ref并只取直接登记blob；沿§5唯一Codec转sender-declared文本，原全部合法字段/evidence id不变。Offer/整个Bundle分别受原blob/command上限约束，不能仅包体合格就输出超限wrapper。完整审阅含所有字段/用途/身份/许可界限；大表示经已有文档完整可取，不制造人已读事实。

公开规范op assets.disclosure经Library.disclosure端口到受信writer disclose；这是路由/内部写权映射，无旧接口兼容别名。命令字段必须精确依contract.command；raw canonical command由based_on内容保存，disclosure_offer绑定同批Offer内容，package指精确发生，均同Library owner/出生anchor/一Commit。所有Library控制kind统一按完整原输入message_id比对，先识别重复再判断新效果；同id异输入冲突，重放不复活旧allow、不重做文件，历史selected不冒出口全部有效。原choice/activation可选message_id规则保持；提供id时仍与新disclosure处同一owner内原消息冲突域。单一注册kind/原输入codec派发只供去重；质量/选择/激活/Task来源消费者保留各自精确kind判断，不能把disclosure当activation形状处理。

allow必须额外显式传本次有效trusted_read_context；actual-user relay只供应真实来源和原输入。deny/revoke可无context，不重开已不可读来源。模型JSON/命令名/跳确认/质量不授来源或披露权。B01的当前clear由可信宿主/实际用户上下文给出，不从旧allow/hash推出；restricted/unknown/缺供给拒绝。现行头d.<offer_ref> expected在同前态CAS，新准入只交核过的精确全字节。

export接精确决定Ref和fresh context，重新核当前allow/clear头、所有根、来源grant/当前隐私判断及完整Bundle。昂贵重算在最终短一致准入前完成，最终准入核当前头/前提，不复用prepare旧cut或只核submit；外部host上下文保证限于本次有效性，不能冒与OS/外部现实全局原子。准入前撤回阻断，之后只能阻断后续准入。相同许可可重取同字节用于恢复，不能扩大到新Offer/用途/发送。

CLI仅是端口适配：prepare_share输入package_ref/purpose、disclosure规范命令文件、export精确决定Ref与out路径分别绑定上述端口；可信host的actual relay/read context和路径许可由宿主内部适配器独立供应，不开放JSON权限字段/自己选管理principal。不凭shell参数推真人认证。精确CLI拼写在同轮command-fields适配表固定，缺可信供给拒绝；未来S4验收必须有获准host适配的真实端到端正例，持续not_ready不能算完整分享。

文件采用排他新建，不用atomic_write replace未知目标；以实际平台私有保护/可信父路径核安全。existing只在安全有界判定普通/私有文件、实际打开句柄与路径身份/全值吻合后可报verified-existing，与created分开。不能先阻塞open FIFO/设备再fstat；符号链接/身份切换/异值/partial/无法保护拒绝或保留unknown。写/flush/fsync/核字节的实际结果独立于许可事实；未知先只读核对，不盲删/覆盖/重试/发送，不声称断电或目录持久性已证。

Offer内package Ref/bundle根、raw command的offer_ref/expected_control、三关系和当前头须由唯一领域codec按登记字段解码/互核并纳入所有读/备份/恢复闭包，不扫描文本hash。导入不携Offer/许可/质量/激活；恢复不自动导出，旧backup可能丢后来revoke，fresh grant/host判断仍必需；无外锚不冒防回滚。新modelH由实际可信定义机械生成，不造提前已实现值；旧model/store拒绝，不迁移旧home。新定义消费点全链回验，原通过历史不冒新model通过。

F-SH-P4-01独立export oracle和F02安全有界文件检查必须进入真实实现回归，原模型/文件原型不冒产品证据。全部共享模型/codec注册在新路径接齐，未整合端口只明确not_ready，不先接受新事实后补验证。原S0–S3已通过历史保留，S4未完成，S5/S6未来动作仍逐门授权。
