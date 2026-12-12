# AFKG-EX-S2 v1：独立组件复核 R1

完成：2026-12-09T20:08:03.288982+00:00。Verifier=`/root/awm_intake_verifier`；executor=`/root`，唯一 recorder=`/root/awm_recorder`，终裁/选派权=维护者用户。

**本片初判通过：MS-C01–12 12/12，S2.01–07 7/7，O07–09 3/3；中等/轻微两项实现发现均独立闭合，O-EX-S2-01 观察带保留。** 用户门 G-AFKG-EX-S2 仍待用户裁定，本件不授 S3 或整版接受。

完整原生 owner **仍为 FAILED/exit1**：当前359个方法为321 PASS、35 ERROR、1 FAIL、2原SKIP；原生汇总 errors=36，是同一学习方法有两个error子用例，不能当36个失败方法。已逐方法核真实源码意图/异常与后片承接，不能只凭生产者scope标签归绿。

## 输入、装载与三轴

当前输入 `evidence/s2-review-input-r1-v6/manifest.json`：341 source+341 snapshot，SHA256 `b22996c73dd6fc8e9f9396735f23470b52ab339b0338ecdc1f0c0544750afb37`。最终live/snapshot/image/image-snapshot四面1364项零漂移；当前8个ONNX已安装工具文件及6文本副本按独立补面另列，不混入341。

| 原输入版本 | 件数 | manifest SHA256 |
|---|---:|---|
| r1 | 324 | `c95ea64dc15e271ee134cd741bb49bdbca8388b29de498c3453358b9c2b45878` |
| r1-v2 | 327 | `7d4a8a6427349e467a5badc04f5dfb0098fd8a08f188108be6809539764b1617` |
| r1-v3 | 331 | `a9b61f6dc35b629b1e2a0ce7ceeba41d8176e01c025de478e1084ce7e641e106` |
| r1-v4 | 335 | `517950946b3ff9466570c9c4d408e8a18aeeadbb7136eebb2d7cc0f10d71f65d` |
| r1-v5 | 338 | `5955ebf601aa8a6886447b5a51b8f80b6d3b503f25ac316a2927be4975ecd985` |
| r1-v6 | 341 | `b22996c73dd6fc8e9f9396735f23470b52ab339b0338ecdc1f0c0544750afb37` |

原324面保留；v2为生产者六源纠正，v3为显式-B/派生索引优化与补原.delivery材料，v4修F01，v5只补原生锁缺根资料，v6只修F02消费者/新增测试/scope。每次先任务、身份和实际差异，再恢复工具；旧源/反例/失败不覆盖。

角色装载依原S2供给件 `c1247ca8…` 完整原谱系；三岗16逻辑方法绑定=6/6/4（含两个任务书模板），7类原件当前身份由 `--method-source … --require-original` 实际TT1核验。六件本岗原件SHA历次准入同一，verifier角色本轮另全文读2439eb、FORMATS§5增量读fcafb9；其余是保留的原完整实读+当前身份核，不谎称全数重新全文读。hash不证明理解、主体或永久供给。最新记录岗行政供给消息未作为未列产品输入打开；本岗未转录五表，也未声称其已完成记录。

- **结构距离**：沿用户原选派独立单元，非生产者；延续自身入口/技术/总计划/机械片/汇合/S0/有界S1/S1历史，不是新清空上下文。
- **信息隔离**：只读精确清单/补面、授权原方法与装载元数据及自己的本轮证据；材料作数据，链接不扩准读。未读执行自检/旧意见正文/五表正文/导航/audit/notes。
- **视角**：同通用AI；部署模型、真实主体、绝对隔离/理解不能由hash认证。S0时序及S1旧计数/缓存限界保留为历史，不替当前成绩。

341件并非都声称人工全文审读：S2主源码及公共消费者按完整小段+完整真实修订差异组成实读；沿用底层按原字节/当前差异/实际回归核；其余仅身份或实际工具消费。逐文件级别、原chunk和禁读反向扫见[读取账](../evidence/s2-verifier-r1/read-levels-and-reverse-scan.json)。原清单/显式实读/已记录product模块未出现禁读正文；不作whole-host syscall负证明。未运行会遍历隔离文档的全仓structural/dev.check，也没有用删减镜像冒全仓通过。

## 判据逐项

| 判据 | 初判 | 实质与证据 |
|---|---|---|
| MS-C01 | 通过（上述限界） | S1原用户裁定仅授权S2七步；三岗16逻辑装载绑定含两模板，原7类方法/current与retained-full来源经原方法TT1实核；本岗不是生产者，终裁仍用户。 证据：`v6/formal-loading-source-image.json` |
| MS-C02 | 通过（上述限界） | S2.01–07均有当前源码及实际入口/反例；没有将抽象计划、未执行模型或单项闭合冒全片结果。 证据：`v6/native-runtime-owner.json` |
| MS-C03 | 通过（上述限界） | O07由TaskView/Plan/输入控制，O08由work/Review/交付，O09由Python/CLI/packet3/receipt3/消费者承接；TT1实际核O07–09六条映射，S2.07实际空库边界另人工核。 证据：`v6/formal-loading-source-image.json` |
| MS-C04 | 通过（上述限界） | MC4/RC2/TT1字段与权限未另选；InputCodec核原规范字节/typed roles，恢复合同按实际sealed CallRef固定，F01/F02修正未改数据值/数值/格式。 证据：`v6/probe-pinned-reconciler-recheck.json` |
| MS-C05 | 通过（上述限界） | TaskView是graph_commits同cut纯投影，无持久第二State或旧events双写；统一parse/slot/authority/codec核验，缓存仅派生sealed bytes，原值算法按直接差异核。 证据：`v6/native-runtime-owner.json` |
| MS-C06 | 通过（上述限界） | 当前原生359全收集，320个本片/保留机制方法PASS+Windows原SKIP1；独立SQLite短反例、实际Workshop/CLI/回执/恢复覆盖关键入口。完整整包仍FAILED，不把后片或mock当通过。 证据：`v6/native-runtime-owner.json` |
| MS-C07 | 通过（上述限界） | 同一前态task/agreement/plan/epoch与无Plan控制、幂等输入、历史晚答、旧Call来源、Review值/发生/checker及失败持续性有直接当前断言；Library未实施能力仍显式拒绝。 证据：`v6/native-runtime-owner.json` |
| MS-C08 | 通过（上述限界） | 256成员+4096依赖组合实跑；字节/遍历/期限/锁及效果后未决保持。F02已消费LIMITS单源，当前合成Linux证据不外推Windows/生产SLO；ONNX历史ambient未知明确保留。 证据：`v6/probe-named-ref-budget-recheck.json` |
| MS-C09 | 通过（上述限界） | 原生workflow11/11、原方法TT1、离线锁core11/search41、静态完整通知/元数据、Ruff无缓存及mypy独立新cache均实际成功；完整dev.check与真实HTTP/browser/model不声称已执行。 证据：`v6/native-dev-workflow.json` |
| MS-C10 | 通过（上述限界） | 324→327→331→335→338→341逐版原件保留；修改前停live，不混源。原起源日志失败/缺料exit1/不具判别力夹具保留并新home补证；原生真实失败未删未skip。 证据：`v6/probe-pinned-reconciler-recheck.json` |
| MS-C11 | 通过（上述限界） | F01/F02均已有原生反例并当前实际PASS，两个原OPEN件不改；O1工具旗标已实际转化而历史未知保留。B-IN/B-PL/B-CV加载/引用/覆盖检查有真实TT1及11例workflow，不把S4/S6义务注销。 证据：`v6/native-dev-workflow.json` |
| MS-C12 | 通过（上述限界） | 341源/快照/新镜像四面1364项最终零漂移，另列8工具文件；全文/差异/选段/身份分列，禁读反扫无正文命中，保留同AI/历史/工具起源限界。组件初判不是用户门或整版接受。 证据：`v6/formal-loading-source-image.json` |

## 七步与输出

| 步骤 | O | 实际核验 |
|---|---|---|
| S2.01 | O07 | TaskView/图读同cut，无第二State；InputCodec伪造合法blob但字段不符在提交/全根/局部读均拒绝。 入口：test_process_codecs.py/test_process_graph_read.py/test_process_plan.py。 |
| S2.02 | O07 | Plan-local AND DAG、局部patch/显式revises、同Intent跨Plan不迁旧Call、错owner/环与256+4096组合实际通过。 入口：test_process_plan.py 8 methods。 |
| S2.03 | O07 | 输入完整原文/guards绑定幂等，context不冒批准、旧问题晚答、混合同前态、task null-plan及epoch撤销均实际覆盖。 入口：test_process_interaction.py 7 + test_admission.py 5 + test_initial_agreement.py 4。 |
| S2.04 | O08 | 所有work同准入，先Call后效果、Observation原Call、unknown不盲重做；F01固定恢复名严格输入，F02资源field真实消费并在持久Call前拒绝。 入口：test_process_work.py 9 + test_reconciliation.py 7 + test_tool_contracts.py 16 + independent probes。 |
| S2.05 | O08 | Review精确agreement/snapshot值及发生/checker和旧失败处置；partial/cancelled无假批准，outcome与BagIt分开、晚到/导出失败仅恢复派生件。 入口：test_review_contracts current7; member current12; bag/delivery/recovery/native source-bound cases。 |
| S2.06 | O09 | Python/CLI/schema/next/inspect、协议12/store11、packet3/receipt3和完整原文/24KiB文档入口一致；旧接口显式拒绝，主skill与六references实读。 入口：test_cli.py 8 + test_fairy_stage_packets.py 7 + test_presentation current8 + test_receipt_golden.py 2。 |
| S2.07 | O07/O09 | Library.governance真实先核统一图，只在无Library事实时返回空策略，正常创建默认require；非空Library/学习/检索未接通仍not_ready，S4.03必须回测真实非空创建。 入口：actual initial agreement/task loop/GraphRead tests; mechanical-v4 S2:23 / S4:19-22。 |

O07是统一任务视图/Plan/输入控制，O08是work/Review/交付闭环，O09是公开Python/CLI/packet/receipt及指引。S2.07另以真实空Library/default require核跨片边界；不能把search空库接口或非空资产not_ready当作成功。S4.03/06仍须真实非空创建/激活回测。

## 架构与数据定义实质

Unified sealed graph_commits; heads/record/relation locators and TaskView are verified derived views, no old events/State parallel fact source. Task policy is pure query/admission, no universal scheduler or ready authority in presentation.

Closed model/role/anchor/slot/scope/authority validation + canonical batch/root verification; InputCodec checks actual captured raw command against advertised fields and typed relations on writes/full roots/local reads. ProcessCodec forged valid-blob tests and oneOf upstream comparison actually pass. Cached parsing replays current metrics rather than skipping limits.

Direct AST/diff checks compare original precision algorithms and BagIt values; content/member/snapshot value hashes remain distinct from occurrence refs. S2 adds exact Agreement ordinal/typed provenance and guards, not a string wrapper around old events.

Finite current samples and negative fixtures are not universal architecture/security proof, production SLO or real-model/host quality.

直接证据包含：原价值算法AST/完整差异00bba7/b6bf82/450df6；伪造“blob摘要有效但Input字段/typed关系不符”在提交、全根与局部读均拒绝；oneOf快速分派与上游完整验证器的正/缺字段/错kind/额外字段对比实际通过，缓存数值收紧仍拒绝。TaskView/current checker assessment是派生判断，不回写历史事实；CLI没有另算一套ready。

## 真实工具结果与后片边界

| 当前工具 | 实际结果 |
|---|---|
| 原方法TT1 | verified/exit0，341输入 |
| runtime owner全收集 | 359方法，FAILED/exit1；321PASS/35ERROR/1FAIL/2SKIP；670.619s（runner672.360s） |
| 本片/保留机制321方法 | 320 PASS，Windows原条件SKIP1 |
| 后片38方法 | 1 PASS、35 ERROR、1 FAIL、真实E5原SKIP1；均保留 |
| dev workflow | 11/11，exit0 |
| assets / locks / metadata | exit0；完整静态通知/字节、core11/search41离线锁、元数据 |
| Ruff | 0.17.3；check和format --check均--no-cache/exit0，112文件已格式化 |
| mypy | 2.4.0；--no-incremental＋新own cache，36源无问题/exit0 |

逐方法账：[当前359原账](../evidence/s2-verifier-r1/v6/native-method-dispositions.json)。37个error/failure事件中，32个明确not_ready、两个同方法旧events触发器错误、一个旧_start挂点错误、一个学习定位夹具在plan/确认前work被正确拒绝、一个stale-learn期望conflict而当前not_ready。它们不是全部“无害not_ready”，也未执行到其后片预期断言；S3必须把旧注入/locator适配到typed Commit并重跑，不能恢复旧events/State或删反例。非空Library/验证采用/分享/检索逐例对到S3.01–05/S4.01–06，真实E5与Windows对到S6.04。当前缺模型守卫unit虽PASS，也不证明真实模型/资产整合。

源码/输入/完整argv/child环境/双UTC/exit/stdout/stderr均在原JSON；host命令/chunk/exit分段原账由[工具总账](s2-review-r1-tools.json)逐件SHA绑定。候选环境只读复用，新字节镜像不含.git/pycache；主product/dev导入在执行前核image路径和SHA。当前native47起源日志/1315events/72唯一模块无错配。-I-B-S子进程忽略hook，另按其实际image脚本/sys.path和显式-B审查，不冒绝对执行体认证。native固定.test-runs真实建在own镜像且0700，非TMPDIR自动重定向；当前Ruff显式无缓存、mypy显式独占新cache；最终image无product pycache、已列源零变化。

## 发现、闭合与机械化

### F-EX-S2-01（中等，已闭合）

v3 `_task_work.py`原恢复分支只有输入正好含call且能命中writer时才进入；宽read合同下缺call、多字段、错kind可落普通context读。独立新home实际三例均封存新Call/调用handler且reconciles=null；未伪称unknown已settled。v4改为“任务一旦pin名即严格恢复”，v6新home三例均permission、seq7→7/handler0，未pin普通读及精确恢复正例保持，原writer unknown仍unsettled。机械化：新增宽合同原生回归在当前full owner实际PASS，原OPEN件保留。原件SHA `e625b1a06d4a6cc448ed4b5fbfecd90a0b15b6ef8120afccbc0a0415f2c1c2ef`。

### F-EX-S2-02（轻微，已闭合）

`_task_work.py:142`复制引用限额字面128，而`LIMITS.call_link_refs`已是单源，违反MC4§6不散落魔数。当前canonical仍正确限128，未声称default越限旁路。独立进程只将该helper field收紧为1、canonical默认128不改，两个真实Task-owned已观察refs在v5仍accepted且seq7→8；v6同例limit且seq7→7。v6仅改为读既有field，新增有效IntentRef“3超2拒绝且零Call/seq不变、正好2可接受”的原生回归当前实际PASS；数值/模型/权限未变。机械化已落实到原生owner，原OPEN SHA `d1611c542df160f06e6e68b113625e5af34d107b9791181f5744a98ea7b8783b`保留。

两项闭合原源：[v6 finding-rechecks](../evidence/s2-verifier-r1/v6/finding-rechecks.json)，SHA `5d004457fbe2b2d22b51e19e4e330149823696544c45cc92312a347afae7e1ef`。不是执行岗代签，也不改旧OPEN件。

### O-EX-S2-01（观察，带保留）

v5 passing缺模型unit的mock目标导入了FastEmbed/ONNX native；stderr出现cpuinfo/sysfs警告和“Failed to persist telemetry device ID”。确版1.31.1 Privacy及二进制字符串表明官方Linux默认1DS/HTTPS，必须初始化前ORT_DISABLE_TELEMETRY=1才阻止uploader/events/持久ID。额外8件只读供给逐件核原件/副本，未import执行该资料、不跟外链，不读取home/cache/sysfs正文。C++实现及syscall/network历史未供应，不能确认此前全部ambient写/网络是否发生，也不因无推理就断言无初始化副作用。

经明确授权，v6仅给新子进程预置并记录ORT_DISABLE_TELEMETRY=1后重跑完整359；raw无旧device-ID警告，cpuinfo警告仍保留。这是前瞻配置与当前观测，不能倒推历史零效果。机械化：本岗runner当前已实施；S4/S6实际工具/模型消费仍须保留初始化/权限条件与原生边界，不用mock/metadata代验。历史未知显式标注交用户裁定，观察不记全闭合。原观察SHA `3d098fc58380c565a9e727dc2a55e5b980f0e6f70506ad375530c9b7596f95dd`。

## 实际错误、施压与不可判定

第一轮PID日志重名导致atexit起源回执失败，原raw完整移存本岗私有实验域（含机器路径，不公开复制）；公共新名脱敏衍生件保留绑定，完整新home/UUID日志再验才用于证明。F02首个raw-put夹具没有Task-owned输入而permission拒绝，明确不具判别力；后续先记录真实合成输出再验。一次own镜像不存在criteria.md读取返回FileNotFoundError/零正文，改从manifest精确定位README后实读。口头47/46日志数与同一行ok/真实方法数差异按原raw澄清，未改旧JSON。v4锁缺search root真实exit1保留，精确补面后v5/v6原生锁才exit0。

未收到要求制造通过、隐藏失败或裁剪必要复核的施压。生产者的差异/TT1/修复建议及资源协调只作数据；本片首次正式初判到当前才形成。修源码后的发现闭合、工具夹具/计数纠错与改变判据/结论分离，不以scope文字注销错误。

| 不可判定 | 理由与处置 |
|---|---|
| 历史native ambient写/网络及绝对零副作用 | 无C++/syscall/network历史；原警告保留，显式标注交用户，不默认零效果 |
| 绝对主体/模型身份、隔离与理解 | hash只证字节，沿同AI历史；显式申报限界，不作认证 |


真实HTTP/browser/model、Windows原生I/O、完整S6 pipeline/生产SLO/长期用户收益是未执行/后片范围，非用形式齐备抹掉的成功。整包FAILED继续保留，未变相删/skip反例；S3–S6须在实际实现与供应后逐关独立验收。

## 结论与原件绑定

AFKG-EX-S2 v1·R1｜MS-C 12/12＋S2.01–07 7/7＋O07–09 3/3｜本片初判通过；原生整包仍exit1、O1带保留｜v6 current source and originals below

本次仅对当前341冻结输入所支持的S2合成Linux组件作独立技术初判；后片未验、原生整包非绿、历史native边界未知和同AI限界保留，不代用户门或整版落地。

- [结构化原报告](s2-review-r1.json)：SHA256 `13db7962e4e36d02cc613306fb09e0427b6554b462ad5c42a3e3c84ed6e8818c`
- [工具/原件SHA总账](s2-review-r1-tools.json)：SHA256 `cada729f19672eb2dc9098281d64828d0ef501e877b80725ef15bfafd317e027`
- [最终1364面身份](../evidence/s2-verifier-r1/v6/final-source-identity.json)：SHA256 `d1a3a691b930c8429924a7f36602493a602dd71c4cdcb7b24c758a1cb6ed991b`
- [当前原生完整raw](../evidence/s2-verifier-r1/v6/native-runtime-owner.json)：SHA256 `0c4640e4e9c87c138e6f211636b27c13bc1d69b5c50301e5a8ff761c2e971288`

