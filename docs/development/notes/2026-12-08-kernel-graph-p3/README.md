+++
id = "2026-12-08-kernel-graph-p3"
title = "统一过程图：P3结构候选与扩展比较"
recorded_at = "2026-12-08T15:44:52+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["design", "graph", "kernel"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "d8c4d0e1c269cff2410e83e66d9e7df2d069e389bceef19f609c56fc20a39662"
+++

# 统一过程图：P3结构候选与扩展比较

## Context and scope

维护者明确批准补充P2出口，授权重做P3架构比较。执行者AI，独立核验及裁定者维护者，继续FDP A支线。
R01–R15及统一/简洁/扩展成本目标保持，外部组织只读，产品实施/提交/发布不在范围内。
起始源码见front matter；原14件P5候选与补充P2输入保留。

## Work and observations

新增统一过程图结构、领域定义清单、G1/G2/G3同边界比较、消费者/资源/新P4输入及简明入口。
建议G2统一不可变记录/关系、领域命令和Commit事实历史，保留SQLite，尚待P3裁定。
两次提交的9记录/19关系示例已生成，机械核对封存摘要、引用/anchor、头前提、Plan成员/依赖及A/C/D复用。
首个生成器括号错误、fixture写入前失败；改分段语句后生成，失败留痕。早期文档检查缺尚未生成的两件最终回执，补齐后重验。
本批只执行P3结构/来源/文档检查，没有重新运行P2实验、旧P4模型或产品回归。

## Decisions and reasons

RecordRef采用提交摘要＋本地键避免哈希自指，关系anchor固定其声明范围，跨范围Commit/条件头变更保留原子性。
Intent独立版本和Plan-local依赖允许局部修改；意图复用不转移旧成果/检查。图发生身份与内容/成员/快照值身份分开。
G2初次建设和领域规则都有成本，不因名称统一就宣布更快/更少代码；普通新增记录能否只加定义取决于合法命令族，不能绕过写入者/权限。
没有采用图数据库、万能规则语言、自动步骤执行器、独立返工/诊断状态或第二记忆库。

## Uncertainty and remaining work

P3出口待维护者裁定，新P4未进入。当前示例只是正向结构自查，不是完整协议/领域校验或独立验收。
新P4须重验K1–K8、F01–F07、T01–T14、X01–X06，以及提交/anchor/共享Intent/索引漏项与跨范围裁剪。
新增资源扇出需独立有限候选/校准，真实原子/并发/恢复/HTTP/GUI/性能/平台/宿主和长期效果未证。
旧P4通过只覆盖旧冻结候选，不为新G2背书。

## Continuation

维护者核验P3简明入口、结构、同边界比较与检验义务，裁定是否接受G2结构候选并进入新P4。
若获准，按已列起点做影响域检验、保留反例并回退相应定义；不能直接进入新P5或产品实现。
继续保存原候选、当前输入冻结和实际检查身份，不倒写原阶段状态。

## References

- [P3入口](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/README.md)
- [内核结构](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/architecture.md)
- [同条件比较](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/comparison.md)
- [消费者及新P4输入](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/consumers-and-verification.md)
- [机械核对](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p3/evidence/verification.json)
- [本批审计](../../../audit/changes/2026-12-08_kernel-graph-p3.md)
