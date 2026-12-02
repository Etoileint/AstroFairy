# 缓存与原生交付修复：Windows独立复核和实测

2026-12-02。本任务接续[原生根因查收](../../audit/changes/2026-12-02_windows-root-cause-intake.md)，
验证[ADR-0013](../../adr/0013-verified-model-files-and-native-delivery-io.md)的修复实现。
取件仍为`handoff/postrelease-technical-20261201`及[PR #6](https://github.com/Etoileint/AstroFairy/pull/6)。
**候选源码必须采用维护端最新修复回执中的完整提交SHA；不是v0.1.0a3标签。**
该分支现含产品修复，旧任务的固定产品/驱动基准继续留在原提交，不混作本次结果。

## 权限与环境

保护旧证据和工作树，不使用强制reset/clean。完整fetch后按回执SHA取件，记录实际HEAD；
有未提交改动就保留并使用独立worktree/clone。读AGENTS.md、CONTRIBUTING.md、STATUS.md及上述ADR。
允许本项目新夹具、独立venv、官方锁定依赖安装、固定提交检出后的真实安装器及本次必要SDK小文件下载。
允许在PR #6回交本次报告/原件；不授权产品返工、改pin/系统设置/权限/注册表、main合并、Release或用户Issue变更。
可编写独立取证程序并随原件回交；不得为使测试通过而修改产品、删除断言或扩大skip。
失败也应回交，不擅自使断言通过。

保持原生Windows、原令牌及LongPathsEnabled=0，不提权、不修改策略；记录实际状态。
本候选使用带标准codec修正的本地版本BagIt，**新建隔离venv**，保留此前a3解释器环境：

```powershell
& $previousPython -m venv .evaluation/repair-native/venv
$repairPython = (Resolve-Path .evaluation/repair-native/venv/Scripts/python.exe).Path
& $repairPython -m pip install --require-hashes -r skills/fairy/scripts/requirements-runtime.lock
& $repairPython -m pip install --no-index --find-links skills/fairy/scripts/wheels --require-hashes -r skills/fairy/scripts/requirements-delivery.lock
& $repairPython -m pip install --require-hashes -r skills/fairy/scripts/requirements-search.lock
& $repairPython -m pip install -r requirements-dev.lock
& $repairPython -m pip install --no-deps -e .
```

`$previousPython`使用原实际CPython3.12解释器路径；旧模型目录只读，可共用pip下载缓存。
只有runtime/delivery/search为hash锁；开发工具为版本锁，不误写为四份hash锁。
沿用已验证Node/skills1.7.4，不全局安装。每条外层命令保存argv/cwd/起止/退出码/原始stdout和stderr。

## A. 独立源码复核

本端是实现者之外的验证主体；从基准`a4f268652a0e8f06c985bb12af567d6ae2d033b7`重新读diff和现行源码，
不以维护端通过结论替代证据。仅审本批范围：

- 模型自有目录、逐成员恢复、SDK force/local_dir、返回位置/普通文件/摘要检验、并发锁、中断和清理错误。
- `_paths.py`的drive/UNC/UTF16/设备namespace/尾点空格、公开逻辑路径与原生消费路径。
- `_delivery.py`的RFC1.0、两种摘要、百分号一次编解码、无cwd变化、manifest相对路径与可信生成绝对路径分流。
- 锁/观察/暂存/发布/修复/隔离/失败清理全链，以及copy/atomic_write调用点；既有重定向防护和已提交事实。
- vendor官方sdist＋有hash补丁→wheel模块关系、独立Bag.validate、锁/运行元数据及源码包完整性。

已完成缓存专项独立复验；交付实现的独立检查曾因服务额度中断，只有两项初步发现及其修正记录，
没有完整通过结论。本次需要完成交付侧独立结论，列明确问题/证据/未检，而不是只运行测试。
发现范围外问题单列，不无限扩张原复核。

## B. 基础门与原生深路径

```powershell
& $repairPython -B dev/check.py
```

保存完整输出及逐项skip原因。新`test_native_windows_deep_delivery_observation_and_repair`必须实际执行：
它创建约160字符home、包含非BMP/百分号的嵌套成员，使最终文件超出旧260边界，检查观察、重交、损坏拒绝和修复。
文件symlink权限确为WinError1314时允许对应条件skip，但不能用此替代目录junction；不扩大skip。
默认真实模型test仍为显式执行项，见D。

## C. 真实提交安装器深/短对照

使用[诊断驱动](../../../dev/diagnose_postrelease.py)，两次均显式提供已从GitHub取回、固定到回执SHA的本地检出目录；
默认旧a3 URL不适用。skills1.7.4把GitHub tree URL中的引用传给`git clone --branch`，不能直接安装完整SHA。
因此先通过Git固定源码，再让真实安装器从该目录执行copy；不新增标签，也不使用可漂移的分支URL。
以下命令从候选checkout根运行，`$candidateSha`填维护端最新回执的完整SHA；安装来源另建固定提交的干净worktree，
不在该worktree安装editable项目或运行构建。开发checkout中的ignored egg-info等生成物也可能被安装器复制，
只核对tracked无改动不足以保证输入集合。按下文Git blob清单核对来源与复制件的完整集合及摘要。
深路径复用原夹具层次、使用新的同长度末级名字（例如installation-repro5），不覆盖旧现场。
若换了checkout路径，调节夹具层次使实际路径达到原失败深度；以原始审计日志为准，不能只报目录名“deep”。

```powershell
$candidateSource = Join-Path (Get-Location).Path '.evaluation/repair-native/install-source'
git worktree add --detach $candidateSource $candidateSha
if ($LASTEXITCODE -ne 0) { throw 'Cannot create clean pinned installation source' }
$actualSha = (git -C $candidateSource rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $actualSha -ne $candidateSha) { throw 'Candidate SHA mismatch' }
$trackedChanges = git -C $candidateSource status --porcelain --untracked-files=no
if ($LASTEXITCODE -ne 0 -or $trackedChanges) { throw 'Candidate tracked files changed' }
& $repairPython -B dev/diagnose_postrelease.py installation --node PATH_TO_NODE --skills-cli PATH_TO_SKILLS_CLI --python $repairPython --source $candidateSource --out ORIGINAL_PARENT/installation-repro5 --logs .evaluation/repair-native/deep-logs
& $repairPython -B dev/diagnose_postrelease.py installation --node PATH_TO_NODE --skills-cli PATH_TO_SKILLS_CLI --python $repairPython --source $candidateSource --out .evaluation/repair-short --logs .evaluation/repair-native/short-logs
```

两组均应exit0且交付validated/独立BagIt检查有效。驱动现在还记录`tempfile.mkstemp`原始审计事件，
包含实际路径、Python字符数和UTF16单元数；审计不替换文件操作。确认深组确有超过旧边界的临时文件，
并检查成功/失败均无cwd变化、公开bag/file路径没有内部namespace前缀。
保留两组完整外层日志、close.stdout/stderr/calls及results.json；不能再次遗漏commands中引用的raw文件。

若完整门发现原生问题，保留断点和全部原件，完成可独立部分，不修改产品。
UNC只有在本机已有获准共享目录时才实测；否则明确未检，不创建共享、不索要管理员权限。
原生锁/junction/隔离故障由现有owner测试与独立源码复核覆盖；报告其实际执行范围，不将模拟故障称作真实断电。

## D. 固定模型恢复及真实推理

使用此前DL-03六文件目录（可从旧记录定位），不是其上层cache根。先保留旧原件；新工具只读源、物理复制到新缓存，
校验全部文件后只损坏副本config，并通过真实SDK恢复；不重下2GB权重，不重复300秒锁测试。

```powershell
& $repairPython -B dev/verify_model_recovery.py --source-model PATH_TO_OLD_FIXED_SIX_FILE_DIRECTORY --out .evaluation/repair-native/model
```

结果必须显示六文件重新校验成功、只有config.json进入实际SDK取件、原源文件与其余有效成员未变。
这项复用了固定模型，不能称作全量冷下载。旧源若已不存在就记缺口，不静默重新下载或换模型。
从result.json读取新cache路径，设置本次进程的ASTROFAIRY_MODEL_CACHE后：

```powershell
$env:ASTROFAIRY_MODEL_CACHE = (Get-Content .evaluation/repair-native/model/result.json -Raw | ConvertFrom-Json).cache
$env:ASTROFAIRY_TEST_E5 = '1'
& $repairPython -B -m unittest astrofairy.tests.test_search_contracts.SearchContractTests.test_real_e5_model_smoke_when_explicitly_enabled -v
```

另用实际CLI在新获准home执行doctor --verify-search及assets prepare，确认新目录被消费、完整验证成功，
已就绪prepare不再下载。保留原始回包与环境设置；别把HF_HUB_OFFLINE或缓存未变写成系统网络尝试捕获。

## 回交与验收

提交源码复核结论、环境/命令记录、每项实际结果/skip/未检/失败、两组安装与模型/推理原件。
开始和结束分别按Git blob记录候选产品（skills/、pyproject、MANIFEST、LICENSE、.claude-plugin）、
开发驱动（dev/、governance、requirements-dev）和两个安装副本的完整SHA256，文件集合也须对账。
不要仅报短摘要或拿工作区自身作基准。

只封装本次原件/程序及逐件bytes/完整SHA256清单，不包含venv、权重、下载缓存或凭证。
封包前核对每个报告/commands引用确在包内，明确重定位映射；保存ZIP整体大小和SHA256并读回校验。
在PR #6使用既有附件或Base64分片协议回交，标明本次是“修复候选验收”，不是旧根因包或a3成功结果。
由维护端查收；本端不得自行发布或替维护者裁定。
