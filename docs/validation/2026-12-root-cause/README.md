# Windows定向根因取证

本任务已由[原件查收](../../audit/changes/2026-12-02_windows-root-cause-intake.md)接收。
当前产品修复验证使用[新任务](../2026-12-repair/windows.md)，不再用本任务的a3标签或旧驱动作候选输入。

2026-12-02。接续[技术实测](../2026-11-postrelease/windows.md)，只补F-INSTALL-01的底层异常。
不是重新执行15格，不授权产品修复、改锁、改系统设置或发布。
产品仍为`v0.1.0a3` / `b31b1cc5266178f43785dc157538d72757863100`。
取件和回交沿用`handoff/postrelease-technical-20261201`及[PR #6](https://github.com/Etoileint/AstroFairy/pull/6)。

## 先读与权限

先保护本机旧改动、失败现场和证据；从GitHub取该交接分支最新提交，记录实际HEAD。
读AGENTS.md、CONTRIBUTING.md、STATUS.md及[调查记录](../../repairs/2026-12-cache-delivery/README.md)。
沿用已有锁定解释器、Node与skills1.7.4；不需要重新下载权重、执行300秒超时或重装全部环境。
产品/模型声明/锁必须仍与发布Git blob逐件一致；新增开发工具单独记来源，不要求它等于旧开发HEAD。

允许使用本项目新建的忽略夹具目录，运行真实标签安装器与产品，观测失败和保留证据。
允许在PR #6回交本次诊断报告和原件。不得修改产品、系统LongPathsEnabled、权限、锁或安装器版本，
不得加路径前缀、缩短产品staging名字或以跳过断言消除失败；不改main、tag、Release、用户Issue或旧PR。

## 唯一必做：交付失败与短路径对照

使用[诊断驱动](../../../dev/diagnose_postrelease.py)。它调用现有真实安装验证，仅运行github-copilot目标，
在close子进程中包装交付边界，记录阶段、路径长度、异常链、errno/winerror及filename/filename2。
无论子进程返回0或非0都按原始字节保留stdout/stderr；子包装返回真实CLI退出码。
输出直接流入日志文件；超时、启动失败或中断在`calls.json`记为`incomplete`，退出码保留未知，
已输出的部分阶段日志仍可读取。`launch_attempt`仅代表启动尝试，不能单独当作子进程已运行。
旧包装未转交CLI返回码且父驱动仅在非零时打印stderr，不能用旧诊断无输出推定某阶段没有异常。

先复用原失败场景的路径层次与长度，输出位置使用**新的同长度末级名字**。
例如旧路径以`fixtures/installation-repro3`结束，则可用同级新目录`fixtures/installation-repro4`。
不要直接用下面较短的占位位置代替原失败路径。保留原生LongPathsEnabled与原令牌。

```powershell
& $fairyPython -B dev/diagnose_postrelease.py installation --node PATH_TO_NODE --skills-cli PATH_TO_SKILLS_CLI --python $fairyPython --out ORIGINAL_PARENT/installation-repro4 --logs .evaluation/root-cause-windows/deep-logs
$deepExit = $LASTEXITCODE
```

`--out`必须在当前checkout内部；`--logs`必须在该checkout的`.evaluation`内且尚不存在。
`$fairyPython`为已有准备好的实际解释器完整路径。不要把深路径夹具迁到另一个短checkout来执行。
驱动默认从真实发布标签URL安装；不要换成本地未发布源码或其他版本。
失败时驱动非零退出是预期观察；先检查`deep-logs/close.stderr.txt`和`calls.json`是否确已生成。
如安装阶段先失败或无close日志，保留外层stdout/stderr，报告实际断点，不将它算作交付复现。

随后只改变夹具路径长度，使用同一checkout、解释器、安装器、版本、令牌、环境和参数做一次短路径对照：

```powershell
& $fairyPython -B dev/diagnose_postrelease.py installation --node PATH_TO_NODE --skills-cli PATH_TO_SKILLS_CLI --python $fairyPython --out .evaluation/rc-short --logs .evaluation/root-cause-windows/short-logs
$shortExit = $LASTEXITCODE
```

保留两条完整外层命令、cwd、开始/结束时间、退出码、stdout/stderr和日志。
从阶段日志提取实际失败操作、完整路径、路径长度、errno/winerror、异常链与调用位置；如异常没有路径字段，
结合对应阶段和traceback说明仍缺哪项，不能仅根据LongPathsEnabled=0判根因。
若深路径不再复现，逐项核对与旧现场的差别并如实回交；不要无限扩展安装矩阵或重跑全套。

## 可选小文件验证

缓存失败已有真实Windows全模型与维护端实际SDK小文件复现，无须重做DL-04。
仅当本端需要核对SDK/布局差异时，使用新空目录：

```powershell
& $fairyPython -B dev/diagnose_postrelease.py cache --out .evaluation/root-cause-windows/config-only
```

此命令只从声明的官方repo/revision下载`config.json`，在新缓存内翻转同长内容，再强制下载该文件。
`not_recovered`及exit1是缺陷复现；`unsupported_layout`表示本次使用了符号链接，不是普通文件布局通过。
不要修改共享成功模型缓存或权重；不要把这项写成已执行全模型产品恢复。

## 回交

回交报告须分清事实、假设和未检项。附实际HEAD、OS/解释器/安装器身份、LongPathsEnabled与令牌背景、
产品前后Git-blob比对的完整SHA256清单，以及本次程序、命令记录、两组日志和新夹具的`results.json`（若生成）。
不包含权重、venv、缓存、凭证或旧证据全量包。把文件按POSIX成员路径打包，提供逐件bytes/完整SHA256清单、
ZIP整体bytes/完整SHA256；使用原PR #6附件或既有Base64分片协议，不修改旧原件和报告。
无需先使测试全绿，不提交产品修复。此任务交回后，维护端核实根因并完成整体修复方案。
