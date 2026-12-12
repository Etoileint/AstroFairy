+++
id = "2026-12-08-kernel-graph-p4"
title = "统一过程图：新P4检验与共同判据补充"
recorded_at = "2026-12-08T16:26:18+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["design", "graph", "kernel", "verification"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "955509be2ef50e6e698e13dba08c07ceb419cd0c455c4dc27c3258fc46073348"
+++

# 统一过程图：新P4检验与共同判据补充

## Context and scope

维护者批准本次统一过程图P3候选进入新P4。执行者AI、独立核验及裁定者维护者，继续FDP A支线创作期检验。
起点见front matter；外部开发组织只读，产品实施/提交/发布不在范围内。原6件P3及继承候选保持冻结。

## Work and observations

完成结构/领域/消费者纸面回链，有限模型30项观测、16＋9种双范围切面、4096种四节点有向图（543个DAG）、13项削弱敏感性。
SQLite内存事务一次成功＋7个修改点异常回滚；原必要guard模型复跑25观测、960组合/20,160判断和64偏好组合，不解析G2。
3组JSON/哈希/解析/graphlib样本各3次，给11项独立资源候选；不是完整G2或实际GUI/存储性能。
四批样式/类型失败及关键旧模型/结果快照保留，修正后Ruff/格式/mypy和最终源绑定重跑，不用ignore或改门。
其余文档/笔记/冻结/源/diff核对结果以本轮verification为准。

## Decisions and reasons

确认两项判据欠明确：G01跨范围读取前提/历史切面/恢复依赖闭合，G02同批每owner-slot唯一并核同一前态。
提出read/write足迹（只读不推进源流）、内部最小核验闭包且不扩grant、同批头最终变更规则；它们仍落原Commit/GraphRead机制。
不声称正确SQLite实时事务会半提交或现有产品漏洞；原文不足以唯一约束弱实现，与已明确错误不同。
统一图主线在声明起点未被推翻，没有新增图数据库、执行器或平行状态。

## Uncertainty and remaining work

两项定义/判据补充和资源起点尚待维护者裁定，未合入冻结P3；P4未整体通过，新P5未进入。
模型只是kind/role子集和必要条件，无完整注册表/权限或三个以上范围一般闭包实现。
真实并发/断电/恢复、索引/预算中断、HTTP/DOM/窗口/宿主/平台及长期收益均未测。
资源候选可能形成显式新格式接纳上限，不是已执行隔离或SLO，必须后续验证。

## Continuation

维护者审阅review与revisions，裁定G01/G02和资源候选、重过受影响P3。
若获准，合入新P3结构/定义/消费与示例，重新冻结，再重验切面/头/披露/原子性及全影响域。
不能把当前30项符合预期或原P4旧通过当作新P4出口，也不自动进入实施。

## References

- [当前新P4入口](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/README.md)
- [检验报告](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/review.md)
- [修订候选](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/revisions.md)
- [模型回执](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/evidence/model.json)
- [机械核对](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/evidence/verification.json)
- [本批审计](../../../audit/changes/2026-12-08_kernel-graph-p4.md)
