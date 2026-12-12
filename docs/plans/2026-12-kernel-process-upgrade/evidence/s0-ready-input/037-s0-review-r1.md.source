# AFKG-EX-S0 v1：实际S0组件独立复核 R1

本单元对当前冻结输入 **R1-v4** 的初判：**S0-E01–09 v1 9/9通过，S0.01–07 7/7通过；六项发现已逐项闭合（3中等、3轻微），两项非缺陷观测保留**。该初判仅覆盖S0共同契约和实施准备，附本文读取时序及能力限界。**G-AFKG-EX-S0仍待维护者裁定；不授予S1或整版产品接受。**

`AFKG-EX-S0 v1·实际S0组件复核R1（当前R1-v4）｜S0-E01–09 v1 9/9；S0.01–07 7/7；6发现已闭合、2观测保留｜初判通过（限S0技术范围，含READ-TIMING-01过程限界）｜本报告及s0-review-r1-tools.json`

结构化原报告：[s0-review-r1.json](s0-review-r1.json)。原工具账：[s0-review-r1-tools.json](s0-review-r1-tools.json)，SHA256 `f7c70d629e42bbc85903f8bc068669ca3ed3e1c6cc78c67c60b9aa0c182d2c90`。工具账绑定52段、156个实际命令／会话返回记录；命令原文和返回文本仅对机器根路径作具名替换，原返回文本SHA、chunk、session、exit保留。原绝对argv可在宿主对应工具回执定位。未复制外部方法正文。

## 1. 对象、版本与角色

对象AFKG-EX-S0 v1，判据S0-E01–09 v1；原机械S0 v4及MC4／RC2／TT1不变。当前输入：
`evidence/s0-review-input-r1-v4/manifest.json`，SHA256 `1fb2cc366e49137cad2c822331068e089e4987006887a28eebf066c2691271e5`。**496源／992源快照面＋60原始附件**在初收和收尾实际核对吻合（`95fab4`、`378231`，exit0）。清单本身SHA单独核验。

执行／调度=/root；本独立复核=/root/awm_intake_verifier；唯一记录岗=/root/awm_recorder；裁定／选派权=维护者用户。本单元没有生产源码、采购、环境或五件正式记录；只写自身原报告、工具账、必要原证据和全新合成fixture。原六阶段历史报告及加载原件没有改写。

| 输入阶段 | 源／附件 | manifest SHA256 | 实际变化和保留 |
|---|---:|---|---|
| R1-v1 | 423／52 | `282ec98094d7eec67c342878177cba852f6094632ef2ef724b4bda99bcd2e970` | 初始身份全部吻合；原快照保留。修订后不再声称五个live源仍匹配旧SHA |
| R1-v2 | 484／55 | `11202eb6476097444a2fe8a467733f60ebff295f29b17b1caa0fb4070135a878` | 独立diff确认只修五源；新增61项准读，含48项原已存在的工具前提和完整许可载体 |
| metadata-r1 | 2原文＋1不存在性 | `cfe069926a16fcd4a457947a9e43bed9704fea24d656c763818ed0ab9c317014` | 旧根PKG-INFO/top_level全文及requires.txt不存在。旧存在性只代表采集时点 |
| R1-v3 | 495／60 | `547d8a9a944e4e1c291c5d157c934ccf9d95efb127d06fa2371d28b0874f168b` | 仅改workflow测试；保全隔离5份生成元数据；新增.gitignore只涉及原始09.log，不隐藏Python／测试源 |
| R1-v4 | 496／60 | `1fb2cc366e49137cad2c822331068e089e4987006887a28eebf066c2691271e5` | 仅修Frame隔离测试，增修订定位原源；产品model／graph／环境同v3 |

新准读不等于新生产；各版原manifest、snapshot及修订old/new SHA可追溯。188份实施前源码副本与原1557项inventory逐项绑定（`9c141c`），不是授权修改后代码必须保持不变的调查锚。实际HEAD为`83e5806831068a8ad2e06ab599da65c134d3bb01`，分支`dev/kernel-process-graph-20261209`（`7cb2ab/a806a0`）；新实验根属当前uid且0700（`edf6de`）。这些是工作树／本地字节身份，尚未Git锚定、提交或发布。

## 2. 加载、三轴和实际读面

重启恢复时，本单元保留岗位和历史摘要，没有冒称旧全文仍完整可用；因此完整分段重读Router、AWM、PROTOCOL、FORMATS、verifier及条件TASKBOOK，再读项目治理和S0任务。原回执`s0-verifier-recovery-load.json`的SHA为`d8fe05b82666cbc3395b59dd2cfdc2032db9272d039a92cc1244a9baf9a8370c`，含真实范围／chunk和截断后的补读。本次同SHA沿用，正式helper另核当前三岗16项身份／原加载声明／模板／供给；不把声明绑定冒称理解或身份认证。原方法六件：

| 原件身份 | 当前SHA256 |
|---|---|
| Router | `4b3ca7031ceed2c79b827faf23446d540a64c74e406036a8dcfb9a8afa530bd6` |
| AWM | `bbf07383fe1e3d072791824636410398789f62b14bd515285cc75fc480851297` |
| PROTOCOL v1.2.0 | `811c66a92460404bba576bbfe7c8acbbfaebd2b7ff2e5ad515959ce4c8fcbb06` |
| FORMATS v0.2 | `f268d879fa3ce2e92d4ad3db061a2cd7cc26bc4f4fea3626630144e791735fce` |
| TASKBOOK v0.2 | `f8a26bda4361b1a3c7bdc26d55c3606e2ef2c4e47726258523e04c84437bb540` |
| verifier | `8294ced8222c27691d5975e248181ea7625cc4143a9c7e0e5c7c89cca428939f` |

- **结构距离**：同一原独立verifier上下文延续，未参与本次生产；不是新清空／异模型上下文。带自己的入口、选型、总计划、机械片及汇合历史，旧分数不证S0。
- **信息隔离**：未打开禁读的他路技术意见、执行自查结果／logs、导航、审计、笔记或五表正文。准读transition中看见producer red_probe元数据，以及调度先验；不作为独立通过证据。下述时序差错必须随报告保留。
- **视角**：同通用AI技术视角；确切部署模型版本未知。没有异视角、完美理解、主体真实性或全宿主隔离保证。

**READ-TIMING-01：一次可避免的暂停期读取差错。** 在`a45e6a`只想核版本时执行了`from astrofairy._version import __version__`，包初始化经`__init__ → _contracts → process_definitions()`间接读取当时的live model（导入链以`89d414`和原loader源码确认）。这是指定对象的版本／读取时序越序，不能称为零越序；不是读取另一评审意见或执行自查文件。该时刻没有单独保存model字节，不能以随后v2准读倒推当时合规。即时报告调度；不采用该次导入作v2源码验收，正式输入身份核到位后重新运行了相关检查。后续纯metadata红绿探针用AST取版本，避免不必要的产品导入。此事属于用户应审读的过程限界，没有被“通过”抹去。

逐件实读级别见[实际读取清单](../evidence/s0-verifier-r1/read-inventory-final.json)，SHA256 `f699e9f7e3087652579ce32a31be82c6c4360a51546cefc81960bd8269d557ba`。全部496源／快照和60附件都做身份核对；以下才是主要语义审读，不把`read_class`或“文件已哈希”当全文理解：

| 核面 | 实际动作 |
|---|---|
| 新共同实现与两owner | _graph全文及全部修订、_limits全文、两测试全文＋各版差异、两个新dev helper全文＋差异、原生runner／collector全文 |
| 复用边界 | _contracts原语／SchemaContract／新loader及全部变化；CLI／Workshop建库前guard；旧值／文档／存储源字节对照，未验收旧业务引擎 |
| 上游规范 | MC4全文、S0全文、TT1全文；P3共同结构1–160、定义／消费者、P5 S0相关范围；领域／命令／RC2指定字段、12头槽、预算与实际schema对表 |
| 采购／环境 | 官方metadata与wheel成员、driver／许可副本、ZIP→缓存、PAK／Brotli原格式、完整credits和760非空块、7个共同载荷、ldd、真实metadata遮蔽红绿 |
| 仅机读或身份 | 未在读取清单声明的旧源码／后片计划／规范余段不冒全文语义审读；风格／类型／锁机读也不等于逐行人工审读 |

反向核保留所有访问级别，包括被截断输出和READ-TIMING-01。禁读文件正文未入实际读面；同一路径在暂停时的版本越序单列，未隐瞒为纯metadata。Git仅HEAD／branch元数据，原方法根只读，fixture只在本单元全新实验路径。此反向核基于本单元工具轨迹，不是独立系统调用监控器。未触发无关CONVERGENCE波次或CAPACITY分支，没有扩读旧FDP/P4意见。

## 3. 逐判据与七步骤初判

| 判据 | 当前初判 | 实质依据与限界 | 本单元工具证据（均可定位原argv／exit／返回） |
|---|---|---|---|
| S0-E01 | 通过 | 188份原源码副本与实施前inventory逐件绑定；实际HEAD/隔离分支吻合，新实验根归当前uid且0700。旧源与授权修改后的源分开，不以旧调查SHA强求现代码相等。全主机/旧环境绝对不变不在证明范围。 | `82febb`、`9c141c`、`7cb2ab`、`a806a0`、`edf6de`、`378231` |
| S0-E02 | 通过 | 共同Owner/Ref/Footprint/Commit及26kind/66role/12head登记同源；严格整数、未知字段/模型、重复键、UTF8/非有限及批键正反例实际通过。原revision0下界偏差经v2修正并回放。协议12/packet3/receipt3；store10保持，整合入口建库前not_ready，不宣称S1存储已实现。 | `40b840`、`e03ad8`、`4714df`、`7ca80a`、`4008c1` |
| S0-E03 | 通过 | P3十一预算与MC viewer/http/tool共52项值/类型/单位/具名消费点一致；47数值边界独立验证超限拒绝，_graph计入core_files。未来S1/S5消费计数、最坏组合及真实期限尚待对应门。 | `90b67f`、`93ba7f`、`39e4c9`、`10de9c` |
| S0-E04 | 通过 | 正式helper对当前496冻结源、三岗16方法身份/原读取声明/模板/供给及规范端点核对成功。coverage必填，8映射从冻结source_policy/coverage_scope派生；原两种删除旁路已独立回放拒绝。无原源的公开离线模式不冒原件已核。语义/实际阅读真实性仍由人工与岗位声明承担。 | `a67bfc`、`140ef8`、`243073`、`7ca80a`、`7244dd` |
| S0-E05 | 通过 | Waitress3.0.2/Cytoscape3.35.0官方hash/integrity、所选原min.js与完整主/四内嵌通知及wasyncore原头对账；package_data/MANIFEST/锁接线及native离线锁核通过。Waitress实际安装21载荷与保留wheel相同；后片分发/漏洞复查责任不冒已完成。 | `6e7251`、`3b76f3`、`5efce1`、`7df38b` |
| S0-E06 | 通过 | Playwright1.61.0四wheel官方身份、完整传递依赖/driver/许可载荷与实际工具环境核齐；固定1228/149.0.7827.55 ZIP到缓存13载荷相同、ldd无缺。补得同版平台官方完整19803871字节通知，独立解码/hash、760非空许可及7共同载荷核齐；未安装/launch浏览器。OS fallback和driver内部beta版本分列，完整上游载体不等于全源码/SBOM法律审计。 | `0dd04a`、`499d23`、`f6ab09`、`d09243`、`e12bd2`、`8990ba`、`0f8579`、`3e2fdd`、`d7d74e` |
| S0-E07 | 通过 | 当前17合同＋11流程实跑；全准读Python按既有vendor排除Ruff/format通过，后两次改动文件分别复核；mypy29源和锁/metadata通过，其受检源码v2后未变。候选env与22工具官方版本、无用户site、hash安装原回执与payload核对。根旧metadata经五文件字节/模式保全隔离，真实红夹具/当前绿查询与源SSOT一致守卫通过。 | `23c737`、`4008c1`、`e44a25`、`198d98`、`123f0c`、`70d30a`、`52f551`、`bb8c24`、`392d07`、`5efce1`、`62a1c8`、`5239b9`、`5dd116`、`05f70d` |
| S0-E08 | 通过 | RC2封闭Query/cut/Frame/Coverage/独立Assessment/ReadError及命令边界实际校验；部分/出生验证不冒全史。UTC两字段非法/无时区/非UTC/非法日期拒绝，Z/+00:00接受。Frame隔离反例改为合法正例后只加assessment，新owner能抓住放开该字段的控制故障。未实现或执行GraphRead/HTTP引擎。 | `54f8ad`、`a5eed0`、`2d6e93`、`9c09d1`、`95fab4`、`faff3c`、`4008c1` |
| S0-E09 | 通过（附明确过程限界） | 当前源/快照/采购/锁/环境与本单元真实argv/exit/输出及六项闭合链绑定；完整读与机器/身份读分开。一次暂停期意外当前model间接读取如实披露并重跑，不声称零越序；未读他路意见/执行自查/五表正文。此项通过仅指当前证据/独立报告义务，不证明全过程无差错。用户门与S1执行仍待另授。 | `7244dd`、`378231`、`95fab4` |

S0-E09的“通过”指当前报告与证据义务具备，**不是全过程无差错证明**。方法时序偏差、同AI视角和未知主体身份随门呈裁；本单元不能替用户接受这些限界。

| 步骤 | 冻结输出承接 | 当前初判 | 实际范围 | 证据 |
|---|---|---|---|---|
| S0.01 | 准备证据 | 通过 | 基准/隔离面/保留原工作，为O01–03供准备证据，不新增冻结输出映射；原生成metadata另有痕保全隔离 | `9c141c`、`7cb2ab`、`a806a0`、`edf6de` |
| S0.02 | O01 | 通过 | 当前共同类型/可信定义/格式和建库前not_ready；不等S1已实现 | `4714df`、`7ca80a`、`4008c1` |
| S0.03 | O01／O02／O03 | 通过 | 预算/HTTP参数单源、core/owner、加载/映射/节号检查 | `39e4c9`、`10de9c`、`7ca80a`、`7244dd` |
| S0.04 | O02 | 通过 | 固定来源/锁/静态原件/完整通知；不代S6分发验收 | `6e7251`、`3b76f3`、`5efce1` |
| S0.05 | O02 | 通过 | 完整外部工具/固定缓存/许可采购准备；不launch | `499d23`、`d09243`、`0f8579`、`3e2fdd`、`d7d74e` |
| S0.06 | O03 | 通过 | 当前隔离环境/合同流程/样式类型锁metadata，非整版业务测试 | `4008c1`、`23c737`、`392d07`、`5dd116`、`05f70d` |
| S0.07 | O03 | 通过 | 独立原报告及输入/工具账；recorder与用户门未代行 | `378231`、`7244dd` |

原冻结8项S0正向映射保持：O01→S0.02/03；O02→S0.03/04/05；O03→S0.03/06/07。S0.01只是准备证据，不擅增正式映射。当前根架构使用可信定义数据、统一schema／封存核和_limits单源；实际验证了字段、范围、引用、映射删除和元数据／通知反例，不以26／66／12的计数代替语义。旧State相关文件仍是留存源码，公共业务入口在旧Store创建前not_ready；GraphRead、领域准入／权限和持久化解释属于后片，没有声称已经统一完成整版运行路径。

## 4. 六项发现与独立闭合

### F-EX-S0-01　中等／已闭合：Review记录修订号下界

位置：`_process_model.json:3705`，`/kinds/records/review/value_schema/properties/revision`。原MC4规定初始1的正整数；原Record schema.minimum=0，独立合法Review字段反例revision=0被接受（`2bba9c`），不是要求S0提前核当前Agreement匹配。

修复v2为minimum1并加0／负数／bool／浮点反例。实际回放0拒绝、1接受，-1／true／1.0拒绝（`7ca80a`）；当前17项合同通过。可机械化，B-EX-S0-01已落实到记录值schema和原owner测试。没有把命令语义就绪或后片Agreement适用性冒成已验。

### F-EX-S0-02　中等／已闭合：缺完整固定浏览器一手通知载体

位置：原`evidence/s0-supply/facts.json:170`。初始只给Chromium主LICENSE及ffmpeg COPYING，并明确未取得全部三方通知。独立核headless ZIP／缓存以及三PAK有界拆解，未取得完整载体；未把关键词无命中推成全二进制绝对不存在。

v2补入同Playwright1228／Chromium149.0.7827.55／linux-arm64的官方完整Chrome ZIP，只作许可取源。独立重算：

- 完整ZIP SHA `ec044b50ed065adeb4c5ffdb42d1529901cbaf897cdf542bfef8af01d6e0cc79`；其中resources.pak与所留原件逐字相同。
- 按原PAK布局定位41561及上游ResourceBundle的0x1e9b／8字节Brotli头，用已核driver Node builtin zlib独立解包；得到**19803871字节**，SHA `28501aea1ebb4dde6f5aa4f4842a3f3137ebb1da641fd581de35ddd347111082`，与保留HTML完整相同（`0f8579/3e2fdd`）。
- 760标题／760非空许可块，原序与库存一致；ANGLE、SwiftShader、Vulkan、V8、BoringSSL、ICU等具体块存在。完整与headless归档的全部7个同名共同载荷逐字相同，含4个库（`d7d74e`）。
- 实读同版BUILD／生成器／codec相关原文：credits动作无GN target或CPU过滤，源自shipped目录扫描和原许可文件。未运行生产者解码脚本或任何browser。

闭合的是“缺完整一手载体”供给缺口。上游生成器会catch LicenseError并continue（已见原文）；本轮未重建整个Chromium源码／链接SBOM，不宣称上游永不漏项或绝对法律覆盖。没有新的已知缺失组件被藏为此限界。可机械化部分本门已实际执行；B-EX-S0-02登记原S5/S6显式工具消费门继续核冻结身份和完整carrier，owner执行者；不冒称永久公共checker已实现。

### F-EX-S0-03　中等／已闭合：coverage删除与自缩必需集旁路

位置：原`dev/check_process_plan_evidence.py:158`。移除整个coverage，正式require_original仍exit0（`a67bfc`）；另在冻结policy保留O02时同步删required及mapping、保留O03，原helper仍exit0（`140ef8`）。攻击不是仅缺一个名字，而是同一配置自行缩小“必需”范围。

v2强制coverage；从冻结source_policy及manifest.coverage_scope=[S0]派生8个必需triples，required必须等于政策集，逐映射比path／line／text及真实源字节。原两种独立反例均转为exit1，完整基线exit0（`7ca80a`）；当前正式helper496源／三岗16绑定通过（`7244dd`）。可机械化，B-EX-S0-03已落实原helper及整段／双行删除owner反例。节号意义和批准政策的语义充分性仍由人工审读，不从字符串匹配外推。

### F-EX-S0-04　轻微／已闭合：UTC字段只是任意文字

位置：`_process_model.json:1130,1210`。原Assessment observed_at及export occurred_at为utf8-text，not-a-time、非法日期、无时区及非UTC都被实际接受（`a5eed0/f62010`）。

v2明确零时区UTC格式，stdlib核真实日期；独立在两字段分别回放上述非法值拒绝，Z和带小数+00:00接受（`2d6e93`）。可机械化，B-EX-S0-04已进原schema／validator及owner；没有提前实现assessment引擎。

### F-EX-S0-05　轻微／已闭合：工作目录旧生成metadata遮蔽新供应

位置：旧根`astrofairy.egg-info/PKG-INFO:3`（保全副本同第3行）。标准项目cwd的metadata查询选0.1.0a1，而新env／源码为0.1.0a4；旧metadata也没有Requires-Dist。首次查询是发现线索，不借它验收v2源码。精确补面核了原两件正文／requires不存在（`ad7bde`）；mtime只是观测，不认定创建者或本轮引入因果。

v3完整保全原5件字节／模式后原子移到新实验根quarantine，原根路径显式消失；未删除、重装或版本override。独立逐件核保全，并复制精确旧metadata到**自己新合成cwd**：真实查询红=0.1.0a1≠源码SSOT／exit1，当前项目cwd绿=0.1.0a4＝源码／exit0（`5dd116`）。新增真实集成守卫和当前11流程通过（`23c737`），metadata --check通过（`62a1c8`）。可机械化，B-EX-S0-05已进现有owner面。旧metadata补面的存在性按当时理解，不能把后来的有痕隔离说成无痕丢失。

### F-EX-S0-06　轻微／已闭合：Frame负例会因无关错误假绿

位置：`test_process_contracts.py:335`。原v1–v3用cut／coverage／integrity均为空的本已非法Frame再加assessment，因此assertRaises不能证明隔离。我方合法Frame基线接受、只加assessment拒绝，**产品边界原本正确**；在自己的schema副本放开Frame额外字段后，旧fixture仍因必填字段缺失拒绝（`9c09d1`），证实测试覆盖缺口。

v4仅修该方法：有效PublicCut／Coverage／Integrity正例先validate，再只加assessment负例，原ReadError独立例保留。当前17项合同通过（`4008c1`）。独立控制故障只在本进程的测试调用中放开Frame额外字段，当前测试精准失败1／错误0，探针exit0表示故障被抓住（`faff3c`），没有写产品schema。可机械化，B-EX-S0-06已落实原owner，无新测试面。

## 5. 实际工具结果与资源

| 实际工具／输入 | 结果与范围 |
|---|---|
| CANDIDATE_PYTHON -B -m dev.run_tests skills/fairy/scripts/astrofairy/tests skills/fairy/scripts test_process_contracts.py | 当前v4 **17项通过**，`4008c1/exit0`，12.821s；CLI schema／doctor／not_ready用新合成路径 |
| CANDIDATE_PYTHON -B -m dev.run_tests dev/tests . test_process_workflow.py | 当前保持的v3 **11项通过**，`23c737/exit0`；v4该源同字节 |
| Ruff check／format | v2准读Python源按原vendor排除94文件通过；v3/v4两个变动文件各自复核通过；原配置select=ALL／排除项未改 |
| mypy --no-incremental --cache-dir OWN_NEW_CACHE | `392d07/exit0`，29源无问题；这些受检源v2后同字节，测试仍按原配置不计mypy面 |
| dev/lock_dependencies.py --check | `5efce1/exit0`，core11／search41与官方快照一致，v4相关源同字节 |
| dev/sync_metadata.py --check | 当前`62a1c8/exit0`，生成metadata正确；真实metadata API另有F05红绿，不用此工具替代 |
| dev/check_process_assets.py | `6e7251/exit0`；另独立逐块核完整Cytoscape四内嵌通知、wasyncore原头及原min.js（`3b76f3`） |
| dev/check_process_plan_evidence.py --input CURRENT_MANIFEST --role-loads ROLE_JSON --references REFS_JSON --method-source ORIGINAL_ROOT --require-original --out NEW_JSON | 当前`7244dd/exit0`，496源和当前／原岗位声明／原件绑定。完整真实argv在工具账；外部根仅以别名落盘 |
| 供应身份 | 22 dev锁根／官方wheel／已装metadata吻合（`5239b9/ba7247`），两env pip check无破依赖；Waitress21实际成员匹配，BagIt按PEP427 relocation／shebang核6成员（`7df38b/05f70d`） |
| 浏览器／driver | 四wheel一手hash／闭包／完整许可副本及安装成员、固定目录清单、ZIP→13载荷、ldd、完整credits；**没有browser launch／HTTP／DOM或模型测试** |

工具账中保留失败探针：误用audit参数后改正audit-state；显式Ruff文件列表意外绕过原vendor排除后以force-exclude按原配置复跑；wheel的headers／data／scripts正常安装重定位被初始简单映射误判后按PEP427核实；截断输出不计全文。它们不是产品缺陷，也没有删去失败回执。预期元数据红例和Frame变异失败与实际产品测试失败分开。最终装配的路径片段误拦截／变量遮蔽错误只影响本单元派生件，已纠正，不改源或结论。

预算核：52项设计值／类型／单位／消费点无偏差，47数值边界超限拒绝；不代表后片每个消费点已接线，也不代表允许最大组合能同时满足期限。采购原账117059277字节初次ZIP载荷＋124680958字节安装整机RX观测＋196280473字节许可源ZIP＝438020708；再计47785579字节外部工具wheel载荷仍为485806287，小于536870912。小型原元数据另有长度；此混合payload／RX账不是精确全会话TLS计量。原缓存观测353324227，小于2147483648；安装20.234s、首准备35.897s、新增ZIP17.945s均是原观测，非OS硬实时或全会话峰值保证。未替用户扩权限或安装系统包。

## 6. 观测、不可判定与裁定边界

**O-EX-S0-01（观测，非缺陷）**：官方安装日志明确OS不属Playwright官方支持、使用ubuntu24.04-arm64 fallback。ldd无缺不证真实DOM／CSP／生命周期／平台支持；原S5/S6真实消费门继续核，owner执行者，S0没有launch授权。

**O-EX-S0-02（观测，非缺陷）**：Playwright Python发行1.61.0随包driver/package内部版本为`1.61.1-beta-1782139630000`（`8990ba`）。它是既定官方wheel中的逐字相同载荷，不据字符串判断另换候选或已证不兼容。后片以完整wheel／driver／browser身份核，不将层次混写。

不可判定／处置：

1. 主体真实身份、隐藏上下文、完美理解及永久供给没有独立认证渠道；**显式标注，不作保证**。字节核／角色声明不是对此的证明。
2. a45e6a间接model的当时确切字节未捕获；**保留READ-TIMING-01**，不倒推授权／不作源码验收证据；用户审读方法限界。
3. 上游credits不能替代整个源码／链接SBOM法律核查；**显式限定为完整官方载体与已核绑定范围**。没有因此默过当前已知缺件。
4. S1真实事务／历史／grant、S2–4领域、S5真实HTTP／browser／lease／OS支持、S6分发／全套／最大组合成本是**未执行的后片义务**，不是本轮已通过或本质不可判定的当前判据。

施压／暗示面：没有要求删发现或改绿；有旧通过历史、收尾调度和repair／transition中的生产者元数据。均只作范围／定位，独立实际证据另列。六项发现分别闭合，没有按生产者自报最小影响域或时间／token原因默认通过。改错误与改结论分开，原v1失败及后续F05／F06不倒写。

**覆盖限界**：本轮证明的是指定冻结S0准备组件在上述源码、契约、真实工具／合成反例和静态采购面下满足判据；不证明整版现实正确性、全宿主身份、完整上游法律／源码审计、真实浏览器可用或后片已完成。五件记录由唯一recorder另行转录，用户终裁；此前用户批准岗位、汇合或S0实施不等于本门已放行。

发生顺序按工具chunk／session留痕；未保存精确开始UTC，不用manifest采集时刻冒充。正式记录时间见JSON原件。完成复核≠落地，当前三件原报告未提交／推送／发布。
