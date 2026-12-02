# 修复候选的平台诊断与交接修正

2026-12-02。接续[实现记录](2026-12-02_cache-native-delivery-repair.md)，
产品首候选`56bd470b236b1755682051fabbc940cf760244de`已推送到PR #6。
该提交的Linux CI通过，Windows CI失败；这段失败历史保留，不视为原生修复验收。

## 实际失败与修正

- [push CI 46849826004](https://github.com/Etoileint/AstroFairy/actions/runs/46849826004)
  的Windows完整门收集265项，5 failure、2 error、4 skip。缺依赖模式的两个入口在doctor中提前抛错；
  另五项故障注入仍比较普通路径与原生路径，未命中指定故障。
- doctor的模型观察现在只对`runtime_setup_required`返回`not_checked`、空path及原始问题，
  不尝试未经依赖校验的路径，不把未检查报告成absent/verified；其他错误继续传播。
  新回归先在Linux复现异常，再修复为通过；现有`-S`双入口测试仍负责原生缺依赖场景。
- 五个既有注入点使用公开逻辑路径比较目标身份，保持全部原断言、失败分类与执行条件。
  没有删除故障、扩大skip或改变交付成功条件。
- 实际skills1.7.4安装完整SHA tree URL失败：安装器将SHA交给`git clone --branch`，
  Git找不到同名分支。Windows任务改为先从GitHub固定检出回执SHA，核对HEAD和tracked文件，
  再传本地绝对目录给真实安装器；源码与复制件仍按Git blob完整SHA256对账。
  不新建标签，不以活动分支URL替代固定输入。
- 随后核对复制件集合时，发现从开发checkout安装还会带上ignored editable egg-info生成物：
  tracked文件内容一致也不足以证明整个输入集合一致。安装来源因此收敛到单独的干净detached worktree，
  不在该来源构建/安装editable项目，继续用真实安装器copy及独立cwd任务；不用手工删除开发生成物或忽略额外产品文件来过门。

## 验证与证据

本机Linux aarch64定向37项通过；新缺依赖回归已执行red→green。
真实skills1.7.4本地来源copy＋隔离cwd完整任务交付通过；本次预检使用修改后的工作树，
不能冒称已固定新提交或原生Windows验证。本机完整门通过：266运行项（2项条件skip）、44开发项，
类型/格式/锁/供应链/制品和文档门通过；原始输出为`followup-full-check.log`。
新提交的远端结果由后续回执绑定。

干净worktree方案已在固定`ee722fccc35c4692716c2501feb908ccb78871f0`实际执行：
67件技能文件的来源与安装copy逐件、全集合对齐该提交Git blob（完整SHA256记录），
运行后仅把明确列出的`__pycache__`视为解释器生成物；隔离cwd交付validated、独立Bag.validate通过。
本次收口只更新任务与记录，产品输入不再改变；仍不替代Windows实测。

原始日志保留于维护端ignored目录`.evaluation/repair-implementation-20261202/`：
`windows-ci-failure.log`、`remote-install.log`、`source-install-diagnosis/`及
`local-source-install.log`、`local-source-install-logs/`。
固定干净来源通过原件为`clean-source-install.log`、`clean-source-install-logs/`及
`clean-source-install-identity.json`；此前直接开发来源的额外egg-info发现不改写成集合通过。
普通clone不包含这些维护端原件；CI日志通过上方链接获取。

后续仍按[Windows任务](../../validation/2026-12-repair/windows.md)完成独立源码复核、
LongPathsEnabled=0深/短对照、固定模型恢复和真实推理。CI通过与这项原生验收分别记录。
未合并main、未发版、未变更用户Issue或兄弟仓。
