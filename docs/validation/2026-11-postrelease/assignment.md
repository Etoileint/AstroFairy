# 0.1.0a3发布后技术实测任务书

日期：2026-11-09（原任务范围）；2026-12-01接续。Linux已回交并经独立补证，Windows待执行。
跨机取件、当前权限与回交位置以[Windows执行入口](windows.md)为准；用例清单和产品基准保持不变。
本次补齐明确的技术证据；已发布Alpha及此前修复验收结论保持原范围。

## 1. 开工指令

> 先读本任务书、[用例清单](cases.json)与[回交模板](return.template.json)，再读仓库AGENTS.md、
> CONTRIBUTING.md和STATUS.md。按四个工作包完成真实技术实测，保留原始命令/输出/程序/校验和。
> 自主处理夹具和常规环境准备。产品源码、依赖锁、协议、发布标签与附件保持不变。
> 遇到真实失败先分类和最小复现，回交根因及建议；本任务不授权顺手修复产品或重新发布。
> 执行后将完整证据及报告交原会话，不能自行将未执行、替身或环境阻塞改成通过。

一个主执行agent负责整合结果；Windows原生部分可交Windows执行端，依赖顺序和证据合并由主执行agent管理。
不要求使用者选择API、设计夹具、组织子任务或解释技术字段。普通实现选择由执行agent决定。

## 2. 固定对象与范围

| 项目 | 本次对象 |
|---|---|
| 产品 | AstroFairy `v0.1.0a3`，源提交`b31b1cc5266178f43785dc157538d72757863100` |
| 开发/说明基准 | `89d55373107a5c2580e61d27c7d1e47b7a1f7ae2`；它只比发布提交追加发布记录/导航 |
| 项目 | [Etoileint/AstroFairy](https://github.com/Etoileint/AstroFairy)，仅本独立仓和专用实验目录 |
| 解释器 | CPython3.12；记录发行渠道、原生OS/架构、SQLite和实际依赖。其他版本不自动加入本轮 |
| 原生环境 | 当前可用Linux aarch64或x86_64任选一格，加Windows x64；Windows不能用WSL/容器模拟 |
| 模型 | [已锁定模型声明](../../../dev/model_profiles/multilingual-e5-large.json)，按其repo/revision、六文件大小/SHA256和消费者规格取数，不重新选模型 |
| 安装器 | README已验证的skills1.7.4及其Node要求；五目标为Codex、Claude Code、Cursor、GitHub Copilot、Gemini CLI |

可使用包含本任务材料/验证驱动的派生工作树，但产品目录、运行依赖锁及模型声明必须与固定基准相等。
前后生成Git-blob基准的文件身份清单，分别列出产品、开发驱动及文档改动；不得用工作区自身作为唯一身份来源。
新建独立worktree/clone或分支前先检查现有改动，保留其他工作。不得改写发布tag、旧证据或用户业务状态。

关联范围：原T10下载/完整性恢复、T11缓存并发、Windows真实E5，以及T32的当前安装矩阵子项。
**T34真人/真实宿主行为、长期学习收益、语义检索质量评测不在本任务内。**
已通过的普通BagIt/junction、三制品安装和完整门不重新扩展为无界复核；只在本轮驱动修改后运行所需回归。

现有结论以[发布记录](../../audit/changes/2026-11-08_v0.1.0a3-published.md)、
[Windows独立验收](../../audit/changes/2026-11-08_windows-round2-acceptance.md)及
[原剩余观察](../../repairs/2026-11-platform-readiness-delivery/acceptance-recheck3-2026-11-08/remaining-validation.md)为依据。
最后一份是历史冻结表，本任务不重新打开其中已补齐的平台项。

## 3. 权限、资源与驱动

允许在本项目专用`.evaluation/postrelease-technical/<run-id>/`、独立venv、临时夹具和专用缓存内写入，
从锁定官方源准备依赖/模型，执行真实子进程和本任务内的受控中断。收到执行委托后按此范围开展，
本次准备任务书不代表已经启动任何下载或实测。

允许编写实测/取证驱动；确有需要时可修正`dev/`验证工具及对应owner测试，单列diff供复核。
不得改产品runtime、主skill/协议、依赖或模型pin来适配测试；不得删除断言、扩大skip或加入旧协议兼容分支。
产品缺陷只负责调查回交，产品修复须另行定界。开发驱动修改按仓库规范跑相关测试及`dev/check.py`，不绕hooks。

不授权提交/推送本轮改动、创建外部PR/Issue或发外部评论、合并、发版、提权、全局安装和真实业务数据访问。
上一次发布授权不泛化为新外部动作。需要跨机器交接时先备齐可审阅资料，再按维护者实际授权同步新验证分支/PR；
本地可独立的工作继续推进。已合并PR #5及旧Windows sender只是历史原件入口，不复用为本轮发送目标。

资源安排由执行agent负责：

- 从模型声明计算实际下载量和缓存/损坏副本所需磁盘；完整权重约2GB级，已有推理观察约4GiB峰值，
  先检查可用资源。完整冷准备优先在Windows执行，并复用其成功缓存完成Windows E5；不要每个安装目标重复加载模型。
- 可复用经完整哈希验证的缓存做正向推理/锁试验；冷下载必须隔离实际使用的HF/Xet等缓存，不能拿复制或暖缓存冒充。
  隔离上游缓存使用其官方支持的参数/变量，不覆盖真实用户HOME或CODEX_HOME，不依赖维护者已有`.tools`/`.cache`。
- 损坏试验只操作本轮独立物理副本，不经symlink/hardlink破坏共享原件。可共用真实动作的结果映射多个用例，记录重叠。
- 外层命令设合理deadline并保留超时证据；原生缓存等待使用发布实现的真实限值，不能缩短常量后声称已测生产超时。
  不设人为提问次数/固定总耗时上限。资源/网络确实不足时准确登记blocked，先完成其他独立项。
- 只能中止本次Popen创建且身份确定的子进程，保留PID/开始时间、退出/回收记录；禁止广泛按名称或进程组杀进程。

## 4. 执行顺序

1. 完成BASE环境/身份登记，校准驱动与协议11，建立统一命令记录和覆盖表。
2. Windows先执行空缓存只读/普通查询负例，再做完整冷准备；Linux执行小文件真实下载及中断试验。
3. LOCK-NET-01观测器必须在DL-03启动前就绪，复用其真实网络窗口；之后复用已验证缓存做两平台独立进程锁试验。
4. Windows执行真实E5向量和索引/查询；五目标安装矩阵可与长等待等独立工作交错执行。
5. 汇总每个case，封装证据；发现缺陷完成分类/最小复现，交原会话独立验收。

### 工作包A：真实下载与恢复

入口：[运行器_search.py](../../../skills/fairy/scripts/astrofairy/_search.py)的
`FastEmbedder.prepare/verify`、`SearchIndex.prepare/refresh`与公开`assets prepare`/`assets search --refresh`。
既有[准备测试](../../../skills/fairy/scripts/astrofairy/tests/test_search_preparation.py)使用替身的部分仅作契约参考。

必须观察：

- **DL-01**：Linux上用锁定`huggingface_hub`真实API，从固定repo/revision冷下载声明内的小文件，
  对照声明大小/SHA256；保留真实来源和缓存前后状态。缩小allow_patterns只用于上游下载层试验，不能当产品六文件准备成功。
- **DL-02**：在实际传输发生后中断下载子进程，保留部分缓存/退出和事件时序，再由真实API重试并核验原始字节。
  可选声明内较小文件或受控限速以产生可观测窗口；不得把“调用前抛异常”冒充下载中断。
  网络故障注入与原生自然失败分开；不强求上游必须复用部分字节，只要求最终固定字节正确且状态诚实。
- **DL-05**：Windows新home/独立空缓存下的`doctor`、普通空库发现不下载、不加载模型；记录目录副作用和下载入口观测。
  之后的显式准备行为与这项负例分开。
- **DL-03**：Windows从隔离的真实空缓存，经未替换的产品准备路径取得全部六文件，逐件核验并记录来源、耗时、传输/落盘量。
  空库显式refresh还应保留准备观察且`projection.state=empty`；可复用刚准备的同一缓存，不必再下载一遍。
- **DL-04**：在独立副本对一个已声明小JSON做同长损坏，同一对象显式verify必须重新发现；真实prepare恢复固定内容后再verify。
  记录损坏前/后/恢复后的hash，保证原缓存不变。现有六文件单元负例可引用，不要求对大权重逐文件重复全量下载。

`doctor --verify-search`只是模型字节验证；不得把它当成下载或推理。六文件不全或hash不符不得输出verified成功。
真实准备的恢复如导致上游整组重新传输，记录实际开销，不通过更改force_download/模型声明消除现象。

### 工作包B：真实跨进程缓存争用

同机两个**独立解释器进程**、同一规范化缓存地址，实际使用发布实现的原生filelock；线程替身不足以闭合本包。
入口为`FastEmbedder._cache_lock/prepare`；超时取`_limits.LIMITS.model_prepare_lock_seconds`，发布值为300秒。

Linux和Windows分别执行：

- **LOCK-<平台>-01 正常等待/接续**：A确定持锁后再启动B；用IPC/barrier证明B等待，A释放后B进入并完成准备/验证。
  记录进入/离开临界区的时间与PID，区间不重叠；允许只控制延时/观测，锁及成功验证不能替换成无条件成功。
- **LOCK-<平台>-02 原限值超时**：A持续持锁，B沿真实发布路径等待到原限值，收到`search_busy`及准确恢复信息。
  记录单调时钟等待与外层时长，考虑启动/调度余量；至少实际走完该限值，不以极短替身超时冒充。
- **LOCK-<平台>-03 持锁者退出**：在A真实持锁时有控制地结束本次A，确认B/后继C能够取得原生锁并完成后续验证；
  不能删除锁文件强制放行，不能把遗留不完整模型当verified。进程回收、缓存状态和同一目录的后继动作齐全。

**LOCK-NET-01**：复用DL-03实际网络窗口，在真实SearchIndex准备/空库refresh路径记录同一Store事务状态/SQL时序，
另一个连接在下载尚未结束时可取得同一SQLite库的写事务并立即rollback。
用网络事件/IPC建立先后关系；仅结束后看一次`in_transaction=False`不足以证明网络期间没有长事务。
辅助进程不修改权威任务事实。模型缓存、投影锁、SQLite锁分别记录，不把不同锁的等待混成一个结果。

完整缓存的接续验证可读复用本轮或先前经hash核验的缓存，但不能借修改模型hash、虚构snapshot或替换verify结果完成。
SDK调用只控制时序但委托原实现的情况，明确标为“真实锁/真实字节＋受控时序”，不冒称自然网络竞态。

### 工作包C：Windows真实E5

复用DL-03验证成功的Windows缓存，只在同一个明确的模型/revision/消费者环境下实测。

- **E5-WINDOWS-01**：实际加载FastEmbed/ONNX，分别执行passage/query嵌入。记录真实provider、模型/消费者身份、
  向量维度、有限值和归一化检查，规格从模型声明读取；不是只导入SDK或检查dist-info。
- **E5-WINDOWS-02**：用合成且已合法采用的资产完成真实refresh、非空语义查询，保存profile/generation、结果ref及实际模型调用。
  准备完成后在禁止下载的观察条件下执行，证明使用固定本地模型；记录网络尝试而非只相信普通成功返回。
  可直接使用现有显式真实模型测试作为一条核心证据，再补所缺观测。

PowerShell入口（先将路径替换为本轮专用缓存，命令整体同样需要统一取证）：

```powershell
$fairyPython = Join-Path (Get-Location) '.venv\Scripts\python.exe'
$env:ASTROFAIRY_MODEL_CACHE = (Join-Path (Get-Location) '.evaluation\postrelease-technical\RUN\model-cache')
$env:ASTROFAIRY_TEST_E5 = '1'
& $fairyPython -B -m unittest astrofairy.tests.test_search_contracts.SearchContractTests.test_real_e5_model_smoke_when_explicitly_enabled -v
```

明确标出真实执行与skip；没有Windows/内存/网络时仍是未完成格，Linux成功不能替代。
这证明推理/检索链可执行，不对检索准确率或真人体验作新结论。

### 工作包D：当前安装矩阵

本轮“完整”指以下有界范围：**Linux与Windows各五个项目级`--copy`目标**。
不新增第三种Linux架构、macOS、全局用户级安装、symlink安装、所有installer版本或原生应用生命周期为必测维度。
真实宿主不必安装/启动，显式指定installer目标即可；不把目录复制成功当应用已加载技能。

| 显式目标 | Linux | Windows |
|---|---|---|
| `codex` | INSTALL-LINUX-codex | INSTALL-WINDOWS-codex |
| `claude-code` | INSTALL-LINUX-claude-code | INSTALL-WINDOWS-claude-code |
| `cursor` | INSTALL-LINUX-cursor | INSTALL-WINDOWS-cursor |
| `github-copilot` | INSTALL-LINUX-github-copilot | INSTALL-WINDOWS-github-copilot |
| `gemini-cli` | INSTALL-LINUX-gemini-cli | INSTALL-WINDOWS-gemini-cli |

每格使用新项目目录、真实skills1.7.4和固定标签URL，指定`--skill fairy --agent <目标> --copy --yes`；
记录实际安装目录、退出码、所复制文件与发布Git blob的映射。CLI可执行入口以实际官方包为准。
不要使用40位SHA的`/tree/<sha>`URL：该版本安装器走git clone --branch；正式tag URL已在发布时验证。
不用@latest或另一个同名旧包替代本次固定安装器/产品。

复制后从源checkout外，用准备好的解释器和复制出的launcher在隔离模式完成doctor→完整任务→上游BagIt校验，
核对所有成员/回执和来源。可复用[dev/smoke_task.py](../../../dev/smoke_task.py)的`--cwd/--launcher/--trace`；
依赖venv可跨五格复用，任务home/安装目录各自独立。不要每格重复下载2GB权重或跑全仓测试。

**驱动校准点**：[dev/check_installation.py](../../../dev/check_installation.py)保留五目标定义，但当前源码仍直接访问
`close`返回的顶层`artifact_path`/`receipt_path`；协议11的真实结果在`delivery`内，还可能经文档投影返回。
该校准点现已修正；2026-12-01又补齐仓库外cwd并单列验证，原说明保留供理解驱动来历。
先观察真实响应与schema、保留驱动原始失败，再修正验证工具/采用准确的取证驱动；不得为此改产品回包或增加旧字段别名。
同样检查fixture路径相对关系及receipt生产者的真实结构。开发工具修正与产品行为结论分别回交。

## 5. 证据与回交

每条命令留：参数数组、cwd、开始/结束UTC及耗时、PID/退出码/启动失败、原始stdout/stderr、输入JSON。
进程竞争另留IPC事件与单调时钟；下载另留上游调用参数、真实传输/中断点、缓存前后清单和hash。
捕获失败也落盘；重试使用新run-id或追加attempt，不覆盖旧结果。不只留截屏、摘要或模型自述。

交付结构：

```text
return/
  report.md                 # 逐工作包结论、失败分类和下一步
  return.json               # 按模板逐case填写，引用实际证据
  environment.json          # 每台机器的原生环境/依赖/工具/资源，避免完整环境变量
  source-before.json
  source-after.json          # 绑定固定产品blob；开发驱动/文档diff另列
  runs.json                 # 全部命令/attempt，包含失败
  programs/                 # 实际驱动和临时探针，不能再缺脚本
  raw/                      # 原始CLI、下载、进程/SQL事件和哈希观测
  findings.json             # product / harness / environment / upstream，附最小复现和依据
  changes.patch             # 如有开发验证工具修正；没有则空文件并说明
  evidence-inventory.json   # 每件原件POSIX相对路径、bytes、SHA256，不含自己
```

所有平台合并成一份case覆盖表；不同机器的原件保留各自路径和原始身份，不能合并改写时间/平台。
封ZIP及sidecar SHA256，先读回逐件校验；不放模型权重、venv、下载缓存、凭证、业务资料或无界数据库。
跨机只走获准GitHub通道，分享报告与可重组的原始包；本机忽略路径不能代替另一机器实际取得原件。
无需修改已发布资产，也不把本轮失败伪装为绿色来绕提交hooks。

## 6. 原会话验收标准

用例集合以[cases.json](cases.json)为准，报告不能漏格、重名或靠总成功数遮蔽未执行格。
可一份原件支持多格，但必须准确说明它实际证明哪一层。

- **pass**：实际平台、发布实现、指定输入/故障和可核验原件均满足本case；提供命令及程序/输出引用。
- **fail**：已执行而结果违约；保留最小复现、实际现象、产品/驱动/环境/上游分类及其依据。
- **blocked**：本格被具体外部条件阻断，记录已尝试动作/证据/可行下一步；不能改成skip通过。
- **not_run**：尚未执行或仅有计划，不冒充阻塞或通过。回交时允许未完成，但整批结论不得写全部完成。

通过还须满足产品身份前后不变、驱动真实、错误记录完整，且下列替代均未发生：
暖缓存≠冷下载，调用前异常≠传输中断，线程≠独立进程，改短限值≠原生300秒超时，
导入≠推理，HashEmbedder≠E5，布局/脚本任务≠真实宿主遵循，Linux≠Windows。

如出现产品缺陷，原会话先核实和定界，再制定根因修复方案；不以补丁、兼容分支或削弱保证收尾。
执行agent回交不代维护者最终裁定，不自动关闭Issue或发布下一个版本。

## 7. 查引与建议技能

权威接口以[原来源目录](../../repairs/2026-11-platform-readiness-delivery/sources.json)、
锁定依赖、已存官方快照和实际源码为准；需要补采购时只用上游官方文档/发行元数据并登记URL、时间和SHA256。
模型声明值从仓库读取，不用模型记忆手抄。

优先参照：[HF下载官方指南](https://huggingface.co/docs/huggingface_hub/en/guides/download)、
[filelock官方API](https://py-filelock.readthedocs.io/en/latest/api.html)、
[skills1.7.4官方npm元数据](https://registry.npmjs.org/skills/1.7.4)、
[Node官方发行目录](https://nodejs.org/dist/)。可用工具缓存只是便利，不是其他机器的前提。

出现难定位失败时可用`diagnosing-bugs`；开发验证工具有实质改动时可按`review`做规范/任务两轴复核。
普通实测不引入新的全量设计复核流程。最终回交明确已用的方法及真实执行范围。
