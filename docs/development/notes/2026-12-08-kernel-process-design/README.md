+++
id = "2026-12-08-kernel-process-design"
title = "下一版内核过程升级设计启动与 P1 范围草案"
recorded_at = "2026-12-08T09:13:30+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["architecture", "design", "kernel-visibility", "learning"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "6329bb9c12b4c0bd1214bc34260adb27bc6d5aabdff641b7abf3d376f4bb8e6b"
+++

# 下一版内核过程升级设计启动与 P1 范围草案

## Context and scope

维护者在阅读 idea 和现状后，进一步提出以图联系计划、推进节点、交互纠正和返工，
支持问题追踪与 AI 诊断；随后明确升级重心为内核架构，可视化和学习依赖其过程数据，
并要求启动 FDP 设计下一版升级方案。

本批进入新设计的 P1 定形，产出可核验范围，不实施产品。
起始 HEAD 为 `83e5806831068a8ad2e06ab599da65c134d3bb01`，main 分支；
已有 STATUS.md、笔记索引、12-04 交接、12-07 idea 和接手核对均保留。
开发组织参考工作区保持只读，所有项目记录留在 AstroFairy。

## Work and observations

实际加载原始 FDP 执行入口、METHOD 全文、CHANGELOG 和 REFERENCES，版本 v1.1.0。
实读件 SHA256 与方法适用范围记录在[设计工作件](../../../optimization/2026-12-kernel-process-upgrade/design.md)，
未向公开项目复制私有方法正文或路径。分支 A，主体为维护者与 AI；
执行者为当前 AI，独立核验者与裁定者为维护者，未把自查等同于独立核验。

重新核对 Git 状态、项目规则与当前状态、最新 idea、现有 State 和任务约定字段。
设计工作件包含范围、前提与威胁、15 条需求及来源、覆盖起点和限界、后续调查与阶段状态。
更新优化目录入口及 STATUS.md 的设计启动段，保留原有历史说明。

本批只做文档检查：笔记/索引、结构和 Markdown 本地链接、`git diff --check`。
不刷新前次完整产品检查结论，不声称运行了新功能测试、外部权威资料核验或独立设计复核。

## Decisions and reasons

建议把内核过程对象与关系、派生可视化和问题追踪、双向学习与身份消费纳入统一升级设计，
以内核为依赖起点，具体交付切片和技术路线后定。该建议待维护者作 P1 范围裁定。
图的存储形态、关系编码、确认操作、界面载体和身份实现保持未决。

用户最新表述作为需求输入归纳，AI 的补充推导单独标识。
呈现方案属于投影，确认/纠正影响协议事实；诊断建议需要与机械事实及因果证明区分。
这些区分用于避免提前把方向锁成实现，并非本批已经采纳的完整协议。

## Uncertainty and remaining work

P1 尚未通过，维护者仍需核验范围是否忠实、是否漏项或误把建议写成要求。
需求完备性尚无独立结论，P2–P5 未进入。
后续须核对当前实现与消费者、采购一手资料、比较合理备选并建立验收依据。
设计未定稿，未进行产品实现、提交、推送或发布。

## Continuation

下一步由维护者核验设计工作件第1–2节和第4.3节的推荐范围，裁定是否进入 P2 供料。
收到裁定后记录真实结论，再展开源码和权威参考调查；当前等待保留为 P1 过程内待决。
若跨会话接续，新增紧凑的跨会话台账以保存原始裁定与恢复位置；不改写本次尚待裁定的历史。

## References

- [设计工作件](../../../optimization/2026-12-kernel-process-upgrade/design.md)、[优化导航](../../../optimization/README.md)。
- [当前状态](../../../../STATUS.md)、[项目规则](../../../../AGENTS.md)、[贡献与组织边界](../../../../CONTRIBUTING.md)。
- [12-07 idea](../2026-12-07-kernel-visibility-idea/README.md)、[前次接手核对](../2026-12-07-kernel-visibility-intake/README.md)。
- [12-04 交接](../2026-12-04-assistant-evolution-handoff/README.md)、[笔记约定](../README.md)。
