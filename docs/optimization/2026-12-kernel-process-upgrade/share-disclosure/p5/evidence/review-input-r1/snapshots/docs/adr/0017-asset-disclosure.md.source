# ADR-0017：同图资产披露控制

状态：Proposed，等待本次局部P5用户G/采用；不是已生效产品规范。隶属[ADR-0016统一过程图](0016-unified-process-graph.md)。

问题：S4分享出口缺少能够绑定完整输出与实际用户决定的可信输入，当前不能完成分享。不能借质量评分、激活状态或知道hash推得披露权限。

方案：沿用现有图/Store.commit/内容库/领域Codec，在同图登记一个asset.disclosure事实kind；先冻结全部Bundle与用途、完整审阅，接收真实用户决定，再以当前许可、独立读权限及可信上下文重新核验后交出精确字节。宿主文件效果另有权限和失败恢复边界。已采纳B01的可信判断接口保持，restricted/unknown拒绝，不宣称机器证明人已读或第三方权利。

精确语义唯一见[局部定稿入口](../optimization/2026-12-kernel-process-upgrade/share-disclosure/p5/README.md)及其contract.json，不在ADR复制字段。原P3/P4和反例作为历史来源。代价为新受信模型/根/消费者必须全链复验；不新增并行批准服务。替代比较见[P2备选](../optimization/2026-12-kernel-process-upgrade/share-disclosure/p2/alternatives.md)。

后续按同一AWM先修订受影响规范/机械片/汇合，独立复核及用户门之后才实施。既有接受历史、失败、平台和长期效果未知保留。
