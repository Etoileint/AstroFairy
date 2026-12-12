+++
id = "2026-12-08-kernel-process-p4"
title = "内核过程升级 P4 首轮反例与 P3 修订候选"
recorded_at = "2026-12-08T11:46:51+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["architecture", "design", "kernel-visibility", "verification"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "3ee59128df2a27f3c6d2545f77ad8dc71531ec517e62e991162e396719385066"
+++

# 内核过程升级 P4 首轮反例与 P3 修订候选

## Context and scope

维护者在了解链/网结构、契约影响、意图步骤及可视化之后批准进入下一阶段，按上下文进入P4。
继续FDP v1.1.0 A支线创作期检验，非B支线独立事后复核。
执行者当前AI，独立核验者和裁定者维护者，未宣称自查具有独立身份。
基准 `83e5806831068a8ad2e06ab599da65c134d3bb01`，main，保留既有未提交工作。
外部开发组织仅只读，本批不实施产品、提交、推送或发布。

## Work and observations

冻结7件P3输入字节，完成[首轮报告](../../../optimization/2026-12-kernel-process-upgrade/p4-review.md)
与[修订候选](../../../optimization/2026-12-kernel-process-upgrade/p4-revisions.md)。
R01–R15、K1–K8、T01–T14逐项有去向，确认7项设计缺口：
恢复分叉后的版本锚、确认控制新鲜度、排队操作的上下文前提、主动纠正与问题结束方式、
跨任务披露范围、常设用户选择来源、无客户端viewer退出。
原P3主体保留，修订尚未合入；没有把修后文本伪装成原候选。

新增model_check.py独立设计模型，不import产品。最终记录25项演算、960组合状态、
20,160次必要准入判断及64个偏好条件组合；8种故意削弱均被检出。
枚举不是全可达状态证明，也未覆盖实际全部权限/证据/GUI行为。
初步模型对ready的检查重复使用实现结果，预期不够独立；保留最后一版，改成场景轴预期表后重验。
模型Ruff首次检查有脚本/参数风格问题，修正局部声明与关键字参数后通过，未降低项目全局规则。
收尾mypy发现局部变量名先后用于状态与布尔值，改名并重跑模型/8个削弱变体及类型检查；
失败记录保留，未加ignore或修改产品。

对旧运行时合成100/1000/5000条反馈事件分别做3次全链核验/重放，
测量值及源码摘要在证据目录。首次夹具误把Store当上下文管理器，测量前失败已保留，
修正夹具显式关闭后成功；未修改产品。暖存储、单进程、同合成事务及tracemalloc条件明确，
不外推新版图、HTTP或原生窗口性能。

## Decisions and reasons

结构主线仍可保留，7项修订收紧共享引用/控制前提、既有输入/选择及载体生命周期，
无需增加万能图写入口或独立返工/诊断系统。
其中跨任务披露与常设选择属于接口/证据强度欠定义，不宣称已复现某个运行服务器漏洞。
没有把计划变化必全失效、有环必非法、子任务必无限循环等未成立疑点写成发现。

修订涉及定义/判据/结束方式与权力来源，按概念级回退受影响P3，
原P1范围不扩张，P2现有材料及限界保留。
用户裁定前只交可核验修订候选和模型自查，不宣称受影响门已过或P4整体收敛。

## Uncertainty and remaining work

P3修订待维护者重过，之后合入并重验影响域；P4出口未通过，P5未进入。
真实HTTP/DOM安全、实例鉴别、参数校准、新版备份/格式/消费链、原生宿主与多平台、
低负担体验及长期学习收益均未实测，不能以有限模型或旧运行时参考测量代替。
本批给有限工程参数候选，不当成外部标准或已证速度保证。
未刷新P2原11项回归或先前完整产品检查；原始失败与各自时点保留。

## Continuation

请维护者核验P4报告及逐项修订，裁定是否以修订候选重过受影响P3。
获准后将其合入对应章节，重新核验引用/控制/准入/输入/读取/Library选择及生命周期，
保留原反例和通过证据，再提请P4出口裁定；当前不进入P5或产品实施。

## References

- [阶段状态](../../../optimization/2026-12-kernel-process-upgrade/design.md)、[P4报告](../../../optimization/2026-12-kernel-process-upgrade/p4-review.md)。
- [修订候选](../../../optimization/2026-12-kernel-process-upgrade/p4-revisions.md)、[模型源](../../../optimization/2026-12-kernel-process-upgrade/model_check.py)。
- [证据目录](../../../optimization/2026-12-kernel-process-upgrade/evidence/README.md)、[输入冻结清单](../../../optimization/2026-12-kernel-process-upgrade/evidence/p4-input/manifest.json)。
- [审计](../../../audit/changes/2026-12-08_kernel-process-p4.md)、[当前状态](../../../../STATUS.md)、[P3笔记](../2026-12-08-kernel-process-p3/README.md)。
- [贡献与组织边界](../../../../CONTRIBUTING.md)、[笔记约定](../README.md)。
