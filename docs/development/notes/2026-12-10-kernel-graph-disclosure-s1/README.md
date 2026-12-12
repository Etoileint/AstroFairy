+++
id = "2026-12-10-kernel-graph-disclosure-s1"
title = "S4主线的披露机制S1回补"
recorded_at = "2026-12-10T21:49:27+00:00"
occurred_on = "2026-12-10"
kind = "checkpoint"
topics = ["awm", "kernel-process", "share-disclosure"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "31950f86c9d01deafe47035378c5ea94d3a7d68add1c6d8a2e7c98159d3ffc6c"
+++
# S4主线的披露机制S1回补

## Context and scope

维护者明确批准[实际S0组件接受及有限S1动作](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/user-approval.json)。原dev/kernel-process-graph-20261209/HEAD83e5806831068a8ad2e06ab599da65c134d3bb01与WIP保留；组织工作区只读，项目全部留在AstroFairy。主线仍完成S4，不从头重做七片。

## Work and observations

[实际交付回执](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/executor-receipt.json)记录闭合birth/原输入/Offer/Package/Bundle解析与前态、同owner跨三类/同批原id约束，通用new_occurrence头约束阻止旧allow重贴。Store/GraphRead/Library及领域codec复用同一读取Budget/期限，直接blob先保留预算并核hash，codec实际读取根进入同一备份清单。实际新历史、两连接竞争、撤回/重放、根缺失/索引丢失/重建、备份恢复及Task固定grant均有合成正反例；公开分享仍拒绝。

最终六目标103方法：披露19、图17、读23、维护15、契约18、治理11；Ruff/format及mypy43源通过，原未变锁/metadata检查通过。首次query issues投影漏budget参数、夹具清理/GraphRead构造/restore参数接口错误和格式问题已修，原回执保留。首次并行目标在图读夹具初始化触发5秒期限，相关未变设置串行再跑通过；并行负载可能影响但未测归因，不提高任何限值或添加skip。

一次新失败trace的公开投影漏替换标准库provider前缀，已[另版修正](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/projection-repair-r1.json)。完整raw与旧投影/旧快照原字节在获准本地私有根保留；当前公开投影准确标记PROJECT/STDLIB替换。本批旧投影快照作精确公开排除，旧174清单仍保留历史身份；不是重写原运行或全历史公开卫生认证。

独立核实际复现公开Library命令view预检与commit各创建一份Budget，初次103绿不能证明C04。保持原发现OPEN，先完成[执行修复](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/repair-r1/executor-repair-receipt.json)：命令最外层覆盖预检/提交，Store.get在载入前计费，维护全blob/archive同deadline。_documents.audit_archive只把新增关键字传给已有_Archive，是原owner清单未逐字点名的必要机械依赖，独立岗需判其影响，不冒称原表已列。四项新增实际回归使用fresh Budget工厂，防止固定mock对象掩盖reset。当前107项及静态/lock/metadata通过；修复源269件交独立实际回验。[失败尝试可得性](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/execution-attempts.json)区分完整runner原日志与未另存的编辑/只读查找工具回执，避免把会话摘要当作可移交raw。一次源码编辑buffer SyntaxError与随后Ruff import排序失败已留痕；最终排序仅改变import位置，原测试回执继续绑定其自身字节。

## Decisions and reasons

沿唯一Commit/领域codec/图与派生索引扩展。直接codec读取只从可信类型字段取得blob，不扫描用户文本中的hash；同一读上下文保留资源身份，嵌套/多reader不重置预算。d头的新发生限制用受信定义数据描述、通用头校验执行，避免为旧允许写旁路恢复逻辑。数值与所有布局保持；仅新披露机制声明/头约束令trusted model H改变，旧home不迁移或重标。

## Uncertainty and remaining work

当前[269件修复源](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/review-input-r1-v3/manifest.json)的[正式独立R1](../../../plans/2026-12-kernel-process-upgrade/artifacts/disclosure-s1-review-r1.md)已交付：8/8判据、7/7步骤得到支持，当前107方法及静态/锁/metadata实际独立通过；原中等F01另存独立closure，1闭合/open0，3观测带保留。[唯一记录岗已转录](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/recorder-postreview-receipt.json)：32对/三件绑定、五表旧前缀/唯一格式及74新增相对链接核同；用户组件门仍待确认。S4真实host/actual-user relay/当前隐私判断、独立source grant和完整转换/最终分享准入、文件出口仍未实施。原SOURCES写入者/构建隔离、真实宿主/模型/平台/长期效果与全局23/U01–U08/H职责保留；本轮不作N2或整版接受声明。

## Continuation

当前独立核和修复已交，完成唯一记录及本笔记最终捕获后，按[具体呈批](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/gate-request.md)请用户接受本次S1有限组件，并只在[未来有限S2请求v2](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/next-execution-request-v2.md)获明确授权后回验Task消费者；届时先处理原夹具固定.test-runs、CLI子进程字节码/期限、内嵌旧model的当前golden另版，保持历史oracle不盲改。本轮未执行S2或未来fixture改动，无提交/推送/发布。

## References

[当前S1入口](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/README.md)、[原S1v5](../../../plans/2026-12-kernel-process-upgrade/artifacts/mechanical-v5/S1.md)、[本次原始工具回执](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/executor-receipt.json)。完整执行/旧投影/镜像证据仍本地ignored根可得，公开176供料及标记投影不承诺独立checkout可自动重建原私有环境或全部raw。

本次正式核未将269件全称全文语义审读，实读层级/实际导入/同字节镜像逐项列出；父侧“先有私有披露后创建Task”提示已声明，不称干净新波。原首轮collector部分stderr/完整时间封套丢失不可复原，当前新label实际证据独立保存。对应[3项观测与后续义务](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s1/observations-followup.json)承接，不把有限源身份、-B或镜像当绝对ambient/真人身份证明。技术初判与用户组件接受、下一片动作放行保持分别记录。
