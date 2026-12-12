# 机械片共同契约 MC v2

2026-12-08。这是待七片独立复核/用户门的实现规格，不是产品已实现的schema。
上游为[已批准总计划v2](../total-plan-v2.md)、已接受P3及[技术选择](../technical-selection.md)。
本件只具体化已有语义；发现权限/一致性/领域含义需要新选择时停相应片并回设计，不由执行时自行决定。
所有修改先落实本规格/受影响机械片及汇合，不能“先编码再补契约”。

## 1. 格式及表示

S0冻结并落实下列单源契约和消费者；Store版本常量与schema在S1一并替换，不能先把旧schema标成11。旧格式/字段直接拒绝，不设迁移/别名/回退解释器。

| 面 | 当前观察→候选 | 实现单源/原因 |
|---|---|---|
| protocol | 11→12 | _contracts.PROTOCOL_VERSION；计划/输入/强引用/工作前提改变 |
| stage packet | 2→3 | _contracts.STAGE_PACKET_VERSION；精确目标/epoch/context与大原文入口 |
| receipt projection | 2→3 | _contracts.RECEIPT_PROJECTION_FORMAT；固定图cut/历史与当前评估分离 |
| main store | 10→11 | _store.STORE_VERSION；权威负载换成Commit，不识别旧event/asset事实表 |
| graph model/definition manifest | 新1 | 可信定义manifest格式1，其canonical摘要进入Commit.model；未知身份拒绝 |
| ProcessFrame/cursor | 新1 | 格式1，游标绑定cut/query/grant/format；不能只用task seq |
| canonical asset package/bundle | 1→2/1→2 | _library唯一领域codec；类型化evidence和结构化profile实质改变，明确升级 |
| profile content | 新1 | package.content中的结构化格式1，不接受旧任意文字profile作为新结构 |
| backup manifest | 1→2 | _maintenance；Commit/owner heads/闭包/内容清单改变，旧备份不自动迁移 |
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

GraphRead提供`resolve(ref)`、`neighborhood(ref,roles,cursor)`、`heads(owner)`及`task_view`/`library_view`，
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
固定source文档以可信grant逐根核，不用“知道hash”代替权限，不为viewer查询初始化不存在的主库/档案。
GraphRead无任意SQL/path/写图、scope遍历扩权；捕获source_document只授权固定快照，不能读其源未来Task史。

TaskView负责Agreement/Plan/问题/确认/work_ready/Review适用/失败/关闭，LibraryView负责质量/选择/激活。
视图从图查询，不存可独立修改State。Runtime Adapter先封Call，事务外做效果，后另批Observation。
`Workshop.start/submit/invoke/check/prepare_delivery/next/inspect/deliver/learning_task/validation_task`保留职责入口，
输入/输出形态改按协议12；删除旧State/replay(events)权威链，不造旧签名兼容别名。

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

bundle格式2为`{format:2,ref:H,package:<Package2>}`，ref必须等于原包规范字节摘要，导入同codec且不生本地激活。
默认分享不得带任务原文/附件/私人profile/viewer凭据；不能无痕删证据后还声称原package ref/原质量。
不能安全导出的包明确拒绝并要求另生成/验证可分享版本；安全外部来源包可原样导出。
不可解析foreign local-evidence拒绝，不伪造当地事实/偷扩grant。此失败关闭不新增跨store联邦/引用迁移机制。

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
