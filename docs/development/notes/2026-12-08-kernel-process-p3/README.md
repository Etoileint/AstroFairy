+++
id = "2026-12-08-kernel-process-p3"
title = "内核过程升级 P3 结构与统一职责"
recorded_at = "2026-12-08T10:15:54+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["architecture", "design", "kernel-visibility", "learning"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "4a0af107ae2070ada94cf3c860c888e14e4fcc8aa1908ecbb052736bc8c358bf"
+++

# 内核过程升级 P3 结构与统一职责

## Context and scope

维护者批准P3并提醒架构应优雅清晰、避免散乱堆砌、保持整个系统自洽统一。
本批将该提醒明确为R01/I6，完成结构候选，不实施产品。
基准为 `83e5806831068a8ad2e06ab599da65c134d3bb01`，main；既有未提交工作保留。
开发组织参考保持只读，项目记录全部留在AstroFairy。

沿用已加载的FDP v1.1.0 A支线；辅助读取codebase-design的原始SKILL，
用于模块深度、接口负担、删除测试和职责局部性的检查，不启动其可选多代理设计分支。
执行者当前AI，独立核验者和裁定者维护者，不自签P3通过。

## Work and observations

核对P2材料、现有ADR-0001及能力定义/组合命令路径。
特别确认file.capture虽为read却产生正式输出，故仅按effect区分等待期间操作不足；
能力的prepare已有独立非副作用职责，不能借其原名表达新的准备阶段。

产出[内核结构](../../../optimization/2026-12-kernel-process-upgrade/architecture.md)、
[消费者契约](../../../optimization/2026-12-kernel-process-upgrade/consumers.md)、
[取舍与删除测试](../../../optimization/2026-12-kernel-process-upgrade/decisions.md)、
[检验与实施依赖](../../../optimization/2026-12-kernel-process-upgrade/verification-plan.md)。
同步设计状态、STATUS、优化导航及[审计](../../../audit/changes/2026-12-08_kernel-process-p3.md)。

本批纸面推导覆盖正常任务、计划改道、用户纠正、旧确认重试和偏好停用。
它们是规则下的推导例，不是新产品实测；本批没有重跑P2定向回归或完整产品门。
收尾做文档结构/链接、笔记/索引、diff及来源一致性检查，结果范围不扩大为结构正确性或独立复核。

## Decisions and reasons

候选主线是现有权威记录＋共享RecordRef/WorkContext＋确定性过程投影。
任务新增计划声明，确认是原用户输入的明确决定类型；
返工由响应依据、新调用和结果表达，诊断用普通模型报告，避免平行状态机。

计划与约定变化各有身份：纯确认与计划更新不改约定，实际context答复仍推进revision。
确认目标绑定约定/计划而不是所有事件seq；同一消息可返回历史回执，但当前效力另算。
计划确认由状态派生，避免又建立普通asked导致两份等待；普通待答仍有其真实对象。

跨消费者引用规则共用，不能每个视图自行从字符串猜关系。
新work准入区分context和work，file.capture不因read逃过等待；
既有观测晚到与原上下文关联，关闭不借恢复通道无意新开调用。

停用资产与采用资产的职责分开，在Library中完善选择机制，避免退役最新版让旧偏好回露。
身份卡读取来源与选择，不另建记忆库；明确常设用户指令与推测偏好的不同效力。
本地浏览器只读载体为动态图候选，模型不维护进度，确认沿原宿主输入；
新增进程/权限/运行依赖成本明确留给采用与实施前决策，不偷偷启动。

## Uncertainty and remaining work

P3尚待维护者核验与出口裁定，P4/P5未进入。
候选结构未完成对抗穷尽，也未证明性能、真实宿主遵循或长期学习收益。
新预算数值、读取/轮询/空闲期限和实际HTTP/布局依赖采购需要P4/P5供给，
这些未测参数不冒充已锁定性能保证；若影响结构选择须回退P3。
所有新格式、主skill和全消费者实现/验收仍属后续未执行工作。

## Continuation

维护者核验结构、取舍及重要行为变化，裁定是否进入P4。
若获准，按verification-plan逐条攻击职责边界、Ref语义、准入/决定/变更规则与全部消费路径；
发现结构问题先回退修复影响域，再继续，不能先实现再补解释。
当前等待保留在设计过程内，不作为方案完成或终止声明。

## References

- [设计状态与裁定](../../../optimization/2026-12-kernel-process-upgrade/design.md)、[P3结构](../../../optimization/2026-12-kernel-process-upgrade/architecture.md)。
- [消费者](../../../optimization/2026-12-kernel-process-upgrade/consumers.md)、[取舍](../../../optimization/2026-12-kernel-process-upgrade/decisions.md)、[检验输入](../../../optimization/2026-12-kernel-process-upgrade/verification-plan.md)。
- [P2供料](../../../optimization/2026-12-kernel-process-upgrade/research.md)、[权威资料](../../../optimization/2026-12-kernel-process-upgrade/references.md)、[P2笔记](../2026-12-08-kernel-process-p2/README.md)。
- [审计](../../../audit/changes/2026-12-08_kernel-process-p3.md)、[状态](../../../../STATUS.md)、[贡献指南](../../../../CONTRIBUTING.md)、[笔记约定](../README.md)。
- [本批机械自查](../../../optimization/2026-12-kernel-process-upgrade/evidence/p3-structure-check.json)。
