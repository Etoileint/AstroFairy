# 统一过程图：S1共同事实、读取及恢复机制

2026-12-09；分支dev/kernel-process-graph-20261209，基准83e5806831068a8ad2e06ab599da65c134d3bb01，未提交/未锚。维护者已放行S0并授权具体S1.01–07；[原裁定](../../plans/2026-12-kernel-process-upgrade/artifacts/s0-gate-approval.json)与唯一记录保留。
当前S1机制组件已完成正式独立复核、待用户门，不是整版产品接受。原S0和设计历史不倒写。

## 实际产出

- `_store`与schema同时替换为11：唯一逻辑身份/model、唯一graph_commits规范事实，owner/record/relation/head仅派生索引；删旧事件/资产权威接口，旧库不迁移。
- `_graph`以同一封存/验证引擎管理实体、Ref、类型角色、值/根关系、全部准入前态与语义头；BEGIN IMMEDIATE内核实际授权读写并核CAS，事实和索引同批，保留提交unknown。
- 公开GraphRead仅给可信Task上下文：固定cut、出生批/共享批/read前提的最小历史前缀、proof与披露grant分离，局部出生认证不声称完整历史；Frame/coverage/游标与预算按RC2。失效/缺史/损坏不得变成不存在或假完整。
- 索引必须按事实核一致，遗漏/错行/失表拒绝；显式事务重建只从已核事实/根构造，损坏事实不自动修。
- `_maintenance` format2固定管理cut/全部参与Commit/内容及认证文档根，主库先于文档副本；新目录恢复保留身份，pending最后移除，失败保留目标；排除viewer私有资源，保留无外锚回滚检测限界。
- 必要旧消费者SQL/调用清理按[独立边界分类](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-boundary-review-r1.md)片内处理；Workshop/Library业务继续not_ready，未用兼容层/Any/ignore绕过接线，也未提前实现S2–S6。

Content/Member/Snapshot/认证文档原值算法保留。15份已批机械规格及_process_model.json/_limits.py/_contracts.py与S0 ready身份均未变；工具392ea0实际核过，详见[执行原回执](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r1.json)。

## 原始检查与未通过面

[R2工具目录](../../plans/2026-12-kernel-process-upgrade/evidence/s1-selfcheck-r2/summary.json)绑定每次未提交源码、输入、候选环境、真实argv/双时间/exit/输出；不是独立报告。
过程契约/图组件50项及维护15项通过；Ruff/format/mypy29源、锁、metadata、静态原件与pip一致性检查通过。双连接CAS、五个真实插入点失败回滚、丢失提交回执/rollback失败unknown、精确历史授权、固定游标、跨范围证明/文档/恢复等均实际执行。

全量canonical实际319项，249个not_ready错误、1个条件skip；开发owner实际83项仍2个发行副本业务start失败。它们依赖尚未实现的领域入口，未被删除/skip或改成空成功，不称整版绿，S2–S6必须继续核。
R1开发4失败原件保留；其中两处旧core依赖计数10按已核锁真实11更新，R2只余两项实际业务接入失败。12个原维护反例与新机制的对应及领域义务见[承接表](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-maintenance-test-scope.json)，合成事实不代实际Workshop/Library生命周期。

探索中发现只读blob句柄误用、清单DocHandle多投影seq、CapturedCut夹具字段错误和测试把sealed映射当列表；均按原契约修正，原失败与限界保留，未放宽schema/预算。原16KiB清单预算保持，超限拒绝/保留部分目录；不能据小样本宣称大库吞吐或硬时限。

机制夹具在新S1 TMPDIR；原生开发owner测试也使用其项目本地.test-runs临时父目录，未假称TMPDIR会改址固定路径，临时子件由原fixture清理。无真实业务数据；原环境/兄弟仓不写，无服务/browser/model/外部AI或提交发布。

## 独立与后续

同用户原选派四岗，独立供应现已重新确认；[正式任务及补面](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-task-r1-v2-supplement.md)与[272文件冻结面](../../plans/2026-12-kernel-process-upgrade/evidence/s1-review-input-r1-v2/manifest.json)已实际派发。SHA256 `944295604628bd84b63b5ad311360e0ebe0ba333c6a1802e3140f5cfaf7a7ae9`；TT1含原方法实际核验exit0/verified。
禁止执行自查/旧意见/五表正文/导航审计笔记作为独立产品判断输入；同AI视角、保留历史上下文及身份/理解无法绝对认证等限界继续保留。
当前独立产品报告未交，用户S1门未过，S2不执行；以[运行入口](../../plans/2026-12-kernel-process-upgrade/run.md)接续，五表仅由唯一recorder据原件追加。后续发现按原规格修复、另版补面重核；已批字段/权限/一致性若需改则返回原门。

## R1实现修正及影响域重验

独立F-EX-S1-01确认中等局部resolve预算遗漏：真实健康记录在收紧scope/Ref为0时仍返回SafeRecord，完整query则拒绝；没有夸成默认预算大样本绕过。原反例[独立实际回执](../../plans/2026-12-kernel-process-upgrade/evidence/s1-verifier-r1/probe-local-budget.json)保留。
相关live源读/产品工具先暂停并由独立侧确认无存活工具，root才修改_graph.py/test_process_graph_read.py；同一操作Budget传至局部查找，按实际唯一owner/Ref及直接跨出生批深度计数，保留原catalog字节/工作量与期限、grant及局部证明强度。原规格/数值不变；[修复说明](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-repair-r1-v3.json)含old/new身份，不代独立核闭。
[R3自检](../../plans/2026-12-kernel-process-upgrade/evidence/s1-selfcheck-r3/summary.json)51过程/15维护及Ruff/format/mypy通过；[执行R2](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r2.json)绑定新源，先前完整产品/开发失败不改写或挪作新源成绩。
[v3精确278输入](../../plans/2026-12-kernel-process-upgrade/evidence/s1-review-input-r1-v3/manifest.json)SHA256 `4637c00e2fd8cf350de4347efccec56490e23f947736f9d9f36442da7846c263`含两旧源快照/原清单与补面；含原方法的TT1实际exit0/verified（10e08a），已实际送原独立岗恢复身份前置后的复验，仍待其结论。

F01随后获独立实际回核：零scope/Ref/字节九路拒绝，单Intent正边界、跨范围正/负边界、删索引后局部可读而完整拒绝，未改grant或逼局部全史。
独立又确认F-EX-S1-02中等：固定总busy_timeout未扣剩余额，健康源暂时锁还被metadata转换成完整性失败。原[暖锁证据](../../plans/2026-12-kernel-process-upgrade/evidence/s1-verifier-r1/v3/probe-read-deadline.json)真实1秒过程限/控制已耗0.7秒，剩约0.2998秒仍设1000ms，约1.705秒才误报；不是默认5秒大样本或OS硬时限结论。
暂停并确认无存活工具后，四源另版v4：Store与认证档案共用读SQLite连接机制，每次execute按实际剩余期限钳等待，metadata保留暂时SQL异常/期限，清理前撤销期限，writer事务不改。
R4过程53项通过，但维护15项有1失败：原备份进度测试替换了共享time模块，连新reader初始化也被提前推过期。原失败[执行R3](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r3.json)保留；再暂停相关测试后，v5仅隔离到maintenance自身clock并增强部分数据库存在断言，仍要求真实复制progress超限报storage_busy/无manifest/源不改。
[执行R4](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r4.json)绑定R5维护15及类型样式通过；生产和过程测试与R4原53项一致，不冒重新全量运行。[v5精确289输入](../../plans/2026-12-kernel-process-upgrade/evidence/s1-review-input-r1-v5/manifest.json)SHA256 `5d5840ea19975f69ec5cfbb580e5aa9c8d44a4752ca0e01278a24b4a977dab94`经含原方法TT1实际verified/exit0（61f894）送原独立岗；F02/测试隔离仍待独立核闭，原清单/源码/工具链保留。

公开管理CLI另以新Store11合成夹具实际执行audit-state→backup→verify-backup→restore新home→audit-state，五次均exit0，恢复后身份/计数按原真实结果保留；[原命令回执](../../plans/2026-12-kernel-process-upgrade/evidence/s1-cli-mechanisms-r1.json)SHA256 `74fbde6011ab9055df8062b5459da7ae2d72153eb1de0dd956ba0acbfbd4349f`绑定v5源与实际参数/环境/双时间/输出。这是机制CLI执行证据，不是实际Workshop创建/推进/学习业务验收。

## 原预算单位补面与F03

独立侧依P3消费者直接引用申请补入P4 revisions§3原单位，v6/294源精确准读保留。原文要求G05按使用出现次数、G10核验总字节、G11遍历/验证工作项；原实现去重/仅封存负载/仅记录关系计数不足，独立真实新home小预算反例确认F-EX-S1-03中等，MS-C08暂不通过。没有将parser小预算反例说成默认65536规模或实际任务反馈业务。

暂停并确认无存活工具后，v7普通片内修复8源：单操作Budget贯穿封存/index/closure/history/projection、blob与原认证档案及管理核验；G05计出现次数，G10含根字节，G11含历史/足迹/头和各类遍历。缓存只由封存bytes派生、公开值隔离副本；按批身份预留字节并复用解码，不持久化第二事实源。重建输出计数在提交前构造，避免新计费在提交后才失败。
Limits全部102字段数值与原源AST一致，单位说明按原规范更正；_limits.py计数器实现已变，前述392ea0的S0 raw相同结论只属于当时R1源，不能套当前v7。
[当前v7/305源](../../plans/2026-12-kernel-process-upgrade/evidence/s1-review-input-r1-v7/manifest.json)SHA256 `66312f4b343b021eda2741e65fdbf879b276ce62cb2f940b0cf74f88baf9d8d9`及[修复原件](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-repair-r1-v7.json)保留全部old/new；TT1含原方法实际verified/exit0（162cd3）。[执行R5](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r5.json)/R6实际58过程＋15维护＋11流程、类型样式/锁/metadata/static/pip通过，源无漂移；[六轮原证据库存](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-selfcheck-evidence-inventory-r2.json)70件逐SHA保留。
独立v7三原反例及F01/F02/备份时钟重放通过；认证档案selected实际核验1564B、sealed7082B，两路cap7082/8645拒绝、8646成功，公开返回值修改/暖缓存后索引损坏/重建/重开与耗尽不得复活均真实核到。独立档案探针首版误拿全档案payload作selected成本的断言失败保留，未归为产品缺陷。当前三项初判均核闭，无未闭合产品发现；正式原件待固定后行政查收，不替用户门。
v7公开CLI以另新home重跑五步均exit0，[CLI R2](../../plans/2026-12-kernel-process-upgrade/evidence/s1-cli-mechanisms-r2.json)SHA256 `9a589aada1fbaef82f903def2b2612c0dcc0f96575d361d1ef8afb38fe051737`；旧CLI结果不贴新源。

两v3独立probe沿用旧数量描述但实际input SHA/278源快照/前置检查与工具时序另原澄清；旧JSON不改。早期Ruff默认缓存接触未被捕获，不归因历史或宣称全程零越面；最终另有相同准读集合--no-cache实际检查。mypy两轮本来已显式--no-incremental/独立cache-dir，不误列为未知或无故重复。方法/同AI/身份/历史上下文及S0原限界继续保留。


## 最终正式交付与用户待裁定

正式独立[正文](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1.md)、[JSON](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1.json)、[tools](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1-tools.json)及[元数据澄清](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1-metadata-clarification.json)已冻结。四SHA依次709b17f65a89c82819bc36c234e70c3069de961edf1cda4afee12a245352d51d、4ef28fed286b25ff447510724e332b12fd02f1d3016e344a2a6ffc860ddfc2b7、5a54625863fc2055e7ba090c92dc5ddea6825738f8d0a74bc2ee6f5740a9e018、ceed5a40f486759641dae12ae85623e025411e2a6ea2d6c0e7721b9045b65e9b。root按原件行政查收而不重签独立质量判断；12aa2f实际核82宿主返回分片/74原证据与305当前源/快照无漂移，fa3f28再核四原件SHA。

独立当前技术初判12/12、七步7/7、O04–06输出3/3，F01/F02/F03三中等全闭合、0未闭合。澄清只解释JSON /limits/6旧53限界句残留，绑定原v7 58项回执/逐case；原三件未改，无新产品发现或测试重跑。限界与原自有失败继续保留。R6及独立当前限定面是58过程/15维护/11流程，旧全量r2失败不换贴，不称整版绿。

[唯一最终转录回执](../../plans/2026-12-kernel-process-upgrade/artifacts/recorder-s1-postreview-receipt.json)承接四原件及实际初判，用户G-AFKG-EX-S1仍待裁定，S2未授权/未执行。[具体请求](../../plans/2026-12-kernel-process-upgrade/artifacts/s1-gate-request.md)只请求S1组件门和原S2.01–07/O07–09实施；[呈批快照](../../plans/2026-12-kernel-process-upgrade/evidence/s1-ready-input/manifest.json)固定决策材料，原生note随后capture，避免自引用。未提交/推送/发布，HEAD未变。
