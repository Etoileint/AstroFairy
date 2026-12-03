# 当前开发状态

核对日期：2026-12-03。本文件是新接手者的导航；Issue 的实时状态以 GitHub 为准，
版本事实以标签、发布说明及其对应源码为准。它不代替协议或设计规范。

## 从这里接手

1. 阅读 [AGENTS.md](AGENTS.md) 和 [CONTRIBUTING.md](CONTRIBUTING.md)。
2. 按 README 的开发命令准备环境，启用提交钩子，执行 `dev/check.py`。
3. 从 [AstroFairy Issues](https://github.com/Etoileint/AstroFairy/issues) 选择已授权的任务，
   先核实报告与影响域，再设计、实现和验证。下面的历史批次不是自动重开的任务单。
4. 接手验收取证时，先读[证据获取与复验](docs/development/evidence.md)。
   使用维护者外部开发组织时，按[组织接入规则](CONTRIBUTING.md#external-development-organization)加载原件。

## 已发布基准

- [0.1.0a4 Alpha](https://github.com/Etoileint/AstroFairy/releases/tag/v0.1.0a4)，2026-12-03已公开预发布。
- 源提交：`2c2829d01dff487ea590dd54b3a7485d6ddad748`；技能目录和调用名为`fairy`。
- 本版协议11、阶段包2、回执投影2、存储10、归档1；没有旧库迁移/兼容承诺，使用获准的新home。
- [双语发布说明](docs/releases/v0.1.0a4.md)、[项目逻辑讲解](docs/guides/understanding-astrofairy.md)、
  [发布执行与附件核验](docs/audit/changes/2026-12-03_v0.1.0a4-published.md)。
- 源提交的候选/main/tag两平台CI均通过；Git归档制品、三种独立安装、固定标签安装器复制、
  草稿及公开附件下载校验均通过。Alpha发布不代表全部长期效果验证已完成。
- 此前[0.1.0a3](docs/releases/v0.1.0a3.md)、[0.1.0a2](docs/releases/v0.1.0a2.md)及更早发布保留原标签/附件/历史结论，不覆盖。

## 当前收到的问题

`0.1.0a4`的[发布准备](docs/audit/changes/2026-12-03_v0.1.0a4-release-preparation.md)及
[正式执行](docs/audit/changes/2026-12-03_v0.1.0a4-published.md)均已完成：
版本/双语说明/讲解同步，main及annotated tag精确指向冻结源，四附件公开下载核验通过。
PR #6已合入；实际标签URL的五种复制安装及隔离交付通过，不据此认证原生宿主行为。

本批[Windows独立技术验收](docs/audit/changes/2026-12-03_windows-repair-acceptance.md)已通过，
接受候选`2903cf65fe14c296ff3e8aa06c895c8467e39ebc`；无需要产品返工的阻断项。
72产品/101开发输入与Git blob一致，两套安装各67件匹配；266运行收集（7条件skip）、44开发通过，
原生深路径与真实E5均实际通过。执行端错误home的两次运行已剔除；正确重跑有效，事故清理证明未随包，
限界保留于查收记录。**修复已随a4公开Alpha发布，未自动变更用户Issue。**

本批[根因修复实现](docs/audit/changes/2026-12-02_cache-native-delivery-repair.md)
采用[ADR-0013](docs/adr/0013-verified-model-files-and-native-delivery-io.md)，模型自有文件发布、交付原生I/O、
无cwd依赖的BagIt1.0生成与受控百分号codec修正已实现。本机完整检查、真实SDK单成员恢复及E5推理已取得通过记录。
已按[Windows修复候选任务](docs/validation/2026-12-repair/windows.md)完成交付独立复核与原生实测；
旧任务固定标签/提交保持历史基准，不以分支最新源码代替旧输入。
首候选Windows CI暴露的分层诊断及故障注入路径身份问题已[定向修正](docs/audit/changes/2026-12-02_candidate-platform-followup.md)，
交接安装改为Git固定SHA检出后交真实skills安装器复制；最新候选SHA与CI结果以PR #6回执为准。

此前[Windows定向根因取证查收](docs/audit/changes/2026-12-02_windows-root-cause-intake.md)已完成：
深路径已定位至staging245字符下的`mkstemp/os.open`，实际临时文件路径260字符、errno2；短路径交付通过。
16件清单原件及68产品/97开发输入完整摘要核验；外层原始日志/独立运行前清单的归档限界明确保留。
不再等待本轮Windows取证，也不重跑权重下载/300秒超时。
[根因调查与设计工作稿](docs/repairs/2026-12-cache-delivery/README.md)中的两项因果输入已具备：
当时进入方案定稿；其后完成的实现、验收与发布以上方a4记录为准。

此前[Windows补件查收](docs/audit/changes/2026-12-02_windows-technical-supplement.md)已完成：五副本315条文件映射的大小/短摘要与Git一致，
网络尝试原件确认未留存；当时两项实际失败未修复，整体结论保持不通过，其后修复以上方a4为准。

此前[Windows发布后实测查收](docs/audit/changes/2026-12-02_windows-technical-intake.md)已完成：
回交报告14 pass/1 fail，但整批尚不能验收通过。当时确认DL-04损坏缓存恢复失败及深路径交付失败待定位，
以及副本完整摘要原件/网络尝试观测的证据限界。正常冷准备、原生锁、真实E5与正常路径安装已有成功证据。
以下旧验收和发布结论保持原基准，不覆盖这些新增发现。

四条公开反馈保持开放；实现与三轮定向返工已完成独立技术复验。
**Windows第二轮指定复测已通过，无新增返工项**，见
[原件查收与独立验收](docs/audit/changes/2026-11-08_windows-round2-acceptance.md)。
维护者已接受本批修复并授权新Alpha发布；剩余集成与真实使用观察按发布后范围保留，不冒称全量验证完成。

| 入口 | 已确认根因 | 当前验证与剩余范围 |
|---|---|---|
| [#1](https://github.com/Etoileint/AstroFairy/issues/1) | 宿主marker求值导致Windows条件依赖遗漏 | Windows条件依赖、真实导入、完整任务及新环境CI已通过；不据此宣称所有平台认证 |
| [#2](https://github.com/Etoileint/AstroFairy/issues/2) | 空活跃库显式refresh跳过准备，doctor只看依赖元数据 | 六文件核验、自有目录逐成员恢复与Windows真实E5通过；冷准备/中断及进程锁观测保留旧基准，新布局全量冷权重未重复 |
| [#3](https://github.com/Etoileint/AstroFairy/issues/3) | BagIt上游路径表示与项目POSIX分类边界不一致 | Windows深/短原生交付、BagIt清单codec、junction及repair和三制品任务通过；不声称穷尽所有重解析点、共享或Windows ACL |
| [#4](https://github.com/Etoileint/AstroFairy/issues/4) | close/晚到事实提交后导出失败仍被推断为delivered，不限于Windows | 原生关闭/导出/恢复owner回归通过；T34真实host按准确控制接续仍待观察 |

### a3发布前的候选和验证（历史基准）

下面保留a3准备期的输入和观察；当前公开基准及a4修复结论以上方最新记录为准。

- 产品候选：`c9824b24b1627dd10de70fbcfe028a0dc9dfcfd5`；测试修正候选：
  `6ced5c9a1a59d0f615c0f324564f48955c58fed1`；GitHub交接HEAD：
  `3645fc6a601b5e162f801d6e62b96c7ee1c8b025`。产品runtime、锁、协议及版本未因测试修正改变。
- [交接任务](handoff/windows-validation/README.md)与[草稿PR #5](https://github.com/Etoileint/AstroFairy/pull/5)
  是该轮使用的GitHub取件/回交通道，不作为新任务入口。
- Windows第二轮ZIP69,575字节，整体及62件清单原件全部核验，前后377项源码/制品身份一致。
  26条外层命令均exit0；255运行（248通过、7项允许skip）＋42开发通过。
  7项skip为3项POSIX专项、2项真实WinError1314文件symlink和2项真实模型；目录junction实际执行。
  源/wheel/sdist/ZIP各8条CLI均在checkout外完成任务及上游BagIt验证，制品来源核对通过。
- 同一交接HEAD的[PR CI](https://github.com/Etoileint/AstroFairy/actions/runs/42523300428)与
  [push CI](https://github.com/Etoileint/AstroFairy/actions/runs/42523294898)均通过：
  Linux x86_64/Windows x64完整门、smoke、wheel/sdist构建和skill打包均实际执行。
  Linux aarch64本机255运行（默认1skip）＋42开发与同一collector演练此前通过；平台结果各自保留。
- 第一轮87,226字节/148件原件已核验；当时完整门与CI失败的结论保留。
  后续已修正测试连接生命周期、工具发现及原生断言，不能再将旧失败表述为当前CI状态。

### 发布后技术观察及原任务去向

技术部分已备好[独立执行任务书](docs/validation/2026-11-postrelease/assignment.md)、
[用例清单](docs/validation/2026-11-postrelease/cases.json)与
[回交模板](docs/validation/2026-11-postrelease/return.template.json)，供其他agent执行后回原会话验收。
Linux11格已回交并完成独立补证，见[查收记录](docs/audit/changes/2026-12-01_linux-technical-intake.md)。
Windows15格已从PR #6回交，见上述最新查收；不再记为未执行。补件已受理其实际限界，
DL-04失败与深路径问题转上述根因调查；不追索已经确认未留存的历史网络日志。

本批已有冷准备、原生进程锁、Windows真实E5和安装矩阵正常路径执行证据；
新增两项失败的修复候选已完成上述Windows独立技术验收，不再列为待执行原生复验。
T34真实宿主的准备/失败调查/交付恢复/学习仍为另一条未执行的用户观察。
这些是原计划剩余观察，不增加新的平台承诺，也不自动要求对已通过的修正重复返工。
macOS及其他解释器/架构未由本轮认证。

原范围、根因及权威依据见[专项供料](docs/repairs/2026-11-platform-readiness-delivery/supply.md)、
[方案](docs/repairs/2026-11-platform-readiness-delivery/README.md)、
[ADR-0012](docs/adr/0012-platform-readiness-and-delivery-observation.md)及
[实施计划](docs/repairs/2026-11-platform-readiness-delivery/plan.md)。
[第三次返工独立复验](docs/repairs/2026-11-platform-readiness-delivery/acceptance-recheck3-2026-11-08/README.md)
保留STD01、F1/F2/F3等技术闭合及两轴0open结论；其
[剩余表](docs/repairs/2026-11-platform-readiness-delivery/acceptance-recheck3-2026-11-08/remaining-validation.md)
保留当时基准，新取得的平台结果以上述最新查收为准。

历史入口：[首轮独立验收](docs/repairs/2026-11-platform-readiness-delivery/acceptance-2026-11-08/README.md)、
[首轮返工复验](docs/repairs/2026-11-platform-readiness-delivery/acceptance-recheck-2026-11-08/README.md)、
[第二次返工复验](docs/repairs/2026-11-platform-readiness-delivery/acceptance-recheck2-2026-11-08/README.md)、
[第一轮Windows原件复核](docs/audit/changes/2026-11-08_windows-validation-evidence-review.md)、
[跨平台测试修正](docs/audit/changes/2026-11-08_cross-platform-test-repair.md)和
[第二轮交接准备](docs/audit/changes/2026-11-08_windows-validation-round2.md)。旧记录、原件和旧失败不改写。
本轮原件位于本机忽略目录`.evaluation/windows-acceptance/round2-20261108/`，公开GitHub分片及摘要
登记在最新查收记录；普通clone不假定含有维护者的本机证据。

本次正式发布授权已落实为0.1.0a4；后续版本按届时用户指令执行。
四条用户Issue状态/评论及兄弟仓写入未随本次操作变更；后续发现按新证据处理。

## 已完成批次与仍待观察的效果

初版技术修复及后续整体优化已有各自的验收记录。
[2026-11-03 最终技术验收](docs/optimization/2026-11-acceptance/final-2026-11-03/README.md)
关闭了当时原10项发现、流式校验回归和收尾发现。发布检查收集195项运行测试
（194通过，默认跳过的真实模型测试另行通过），20项开发测试通过。
这是该版本和试验范围下的历史结论，不覆盖发布后的新报告。

真实成员易用性、宿主遵循率、广泛跨平台和原生插件生命周期、冷模型下载环境及长期团队收益，
继续按各项记录保留限界。它们不因发布而自动通过，也不要求无期限等待才能开展正常开发。

历史入口：[早期复核](docs/reviews/README.md)、[早期修复与工作范围](docs/repairs/README.md)、
[整体优化](docs/optimization/README.md)、[设计与变更记录](docs/audit/INDEX.md)。
旧交接中的未提交工作树、旧目录、旧格式号、旧任务状态和当时授权，只解释其冻结时点。
当前开发使用本入口、现行指南、真实源码与本次任务授权。

## 维护此入口

发布新版本、确定任务优先级或改变验证范围时，更新本文件的日期及链接；历史报告保留原基准。
新增可复用设计决定进入 ADR，任务执行和审查事实进入项目记录。产品经验仍进入外置资产库，
不持续追加到 AGENTS.md 或 CLAUDE.md。
