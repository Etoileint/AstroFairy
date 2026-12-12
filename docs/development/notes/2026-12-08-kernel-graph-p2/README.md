+++
id = "2026-12-08-kernel-graph-p2"
title = "统一过程图：架构回边与P2补充供料"
recorded_at = "2026-12-08T15:01:07+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["design", "graph", "kernel"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "e1d7ab809c096ab6d39e653a45bcb45545a659ef135a9d189758a4f8c4292e2b"
+++

# 统一过程图：架构回边与P2补充供料

## Context and scope

维护者澄清计划步骤/事件等可统一成有类型节点，强调简洁统一与未来扩展成本，并批准P5候选回退补P2、重做P3比较和P4后再收口。
本轮只执行补充P2。外部开发组织只读，执行者AI、独立核验及裁定者维护者；R01–R15及既有授权边界保持。
源码起点见front matter，原P5未最终接受或终止。

## Work and observations

取得六份官方原件并定向阅读，记录原URL/实际字节和忽略目录原件的转移限制。
记录18件源码/旧候选身份，AST定位14个replay kind比较分支，未把计数当成本评分。
独立stdlib探针运行六项graphlib/SQLite观察；首次Ruff一条E501留痕，拆分字符串后重跑，格式/类型/观察一致。
本轮新产物见回边目录；原14件P5候选及P4主体字节不改，旧模型/产品回归不重标成本轮执行。

## Decisions and reasons

把共同语言、写入/历史权威及物理存储拆成独立比较轴，展开G1/G2/G3及X01–X06。
统一过程图不必换图数据库或开放万能写图；有类型定义可减少重复，但领域授权/失效/未知效果不能由图形状自动保证。
原比较粒度需要补充，不等于已经证实原方案错误；尚未选择新架构或完成P3。

## Uncertainty and remaining work

没有两个竞争内核的实现/性能/实际改动成本证据；六个小实验不证明新图架构正确。
步骤版本复用、统一图写入模型、提交历史/当前头与权威、通用定义与领域规则边界留给P3。
图存储/HTTP/布局采购、真实安全/平台/宿主/体验及长期收益仍未执行。
补充P2出口待裁定；原P5签批/后续义务接收/终止草案均未生效。

## Continuation

维护者核验补充P2供料并裁定是否进入P3。
若获准，构造同边界候选与X01–X06的具体扩展改动清单，给出最小机制/领域语义及计划/局部返工选择，再过P3及影响域P4。
不要改写原冻结候选或把已批准回退误读为已批准统一图方案/产品实施。

## References

- [当前回边入口](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/README.md)
- [补充供料](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/research.md)
- [官方资料](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/references.md)
- [机制实验](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/evidence/probes.json)
- [机械核验](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/evidence/verification.json)
- [本批审计](../../../audit/changes/2026-12-08_kernel-graph-p2-supplement.md)
