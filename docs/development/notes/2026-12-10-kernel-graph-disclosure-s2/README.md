+++
id = "2026-12-10-kernel-graph-disclosure-s2"
title = "S4主线的任务消费者S2回验"
recorded_at = "2026-12-10T23:08:00+00:00"
occurred_on = "2026-12-10"
kind = "checkpoint"
topics = ["awm", "kernel-process", "share-disclosure"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "8ba0b14887d4e0e4b071aa6867d29e945e7f59d6b8e057f8fc68d581f9f1ba97"
+++

# S4主线的任务消费者S2回验

## Context and scope

维护者明确[接受实际S1有限组件并放行S2精确动作](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/user-approval.json)。继续原dev/kernel-process-graph-20261209/HEAD83e5806831068a8ad2e06ab599da65c134d3bb01与既有WIP；组织工作区只读，所有项目改动留AstroFairy，五表仍由唯一记录岗写。主线完成S4，已有S2保留并按影响回验。

## Work and observations

[执行交付](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/executor-receipt-v2.json)记录十一目标120个unittest方法及Ruff/format3文件、mypy43源、离线core11/search41锁和metadata通过。当前未改任何产品runtime/model/limits；_support从固定.test-runs改标准TemporaryDirectory，六个既有CLI子进程明确-B/timeout30，仅属批准的测试运行隔离。旧golden实际2ERROR，初稿v4又因raw定义hash与物化模型身份混淆而3ERROR，均按原回执保留。更正调用权威model_identity取受信身份后，新v4的三条golden回归通过，原两条历史receipt/活跃checker负例保留。首次源码反向恢复多一个newline，被SHA守卫拒绝；精确恢复后与已观测旧源SHA一致，原字节保存。CLI一处新增timeout导致E501，按AST等价换行修正、静态重跑通过；父native在换行前执行，各自源绑定明确。

新v4不是按当前projector输出重录期待；由原v3预期body作typed Ref/Head、一个原输入blob和model/proof身份重绑定，独立逆向断言将11个Commit、5块内容和expected receipt全部恢复为原语义oracle。原v3逐字保留，错误v4/原执行源码和原native流本地独占ignored根保留，公开输出明确PROJECT/STDLIB投影。工具输出未另存者只保留真实会话回执摘要，不假装可复原完整raw。

## Decisions and reasons

复用唯一TaskView、原Call、固定grant及既有图读取/提交机制，当前回验未发现需要改动任务调度的已知产品偏差。模型身份由权威accessor取得；原始JSON规范化摘要ac587…与注入26项LIMITS绑定后的运行时受信H674589…不同。[独立澄清](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/model-identity-clarification.json)承认旧S1报告C01元数据混称并另件订正，旧三件/用户有限接受/产品一律不改写；不添加旧home兼容或迁移。

## Uncertainty and remaining work

[253件实际S2送检](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/review-input-r1/manifest.json)交原独立岗。明确派读review-task未计入253，已另作[单件绑定补面](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/review-task-supplement-r1/manifest.json)，不冒旧清单已含。另发现原生CLI190字节包装入口不在253/父执行前完整源闭包，已[追加真实源](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/review-cli-entry-supplement-r1/manifest.json)供独立当轮复跑；不追认父原先已全文读/核该入口。[正式独立R1](../../../plans/2026-12-kernel-process-upgrade/artifacts/disclosure-s2-review-r1.md)已交：8/8判据、7/7步骤得到支持，独立120方法、两补核与静态通过，产品发现0、3观测保留；[唯一记录已完成](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/recorder-postreview-receipt.json)：34对/三件报告核同、五表旧前缀/唯一格式/标记及74新增相对链接保全；用户组件门尚待。单R1不称N2/采样收敛；原23/U01–U08/H、SOURCES/构建隔离、真实host/用户relay/隐私/转换/最终分享与安全文件、跨平台/真实模型/默认大规模/长期/整段回滚无外锚等边界保持。

## Continuation

当前独立核已交，完成唯一记录与最终源捕获/索引/离线核后，按[具体呈批](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/gate-request.md)请用户接受S2有限组件。其后仅在[有限S3具体请求](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/next-execution-request-v2.md)获批准后回验既有来源/文档/学习消费者；当前只静态准备了四个未来owner及相关helper，未创建S3运行根或执行那些目标，无新S4业务/提交/推送/发布。

## References

[当前S2入口](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/README.md)、[原S2v5](../../../plans/2026-12-kernel-process-upgrade/artifacts/mechanical-v5/S2.md)、[当前任务](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/task.md)、[夹具重绑定记录](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/golden-rebase-receipt.json)。完整原native流/错误夹具/字节复原脚本在本地ignored独占根，公开供料与投影不承诺另一checkout自动重建私有环境或首次遗失raw。

执行侧后续确认runner遗漏显式事前ORT1，旧runner和原native/metadata/note启动不追认为已设置；当前shell探针为空也不倒推每个旧进程。保留原件后只补child环境ORT_DISABLE_TELEMETRY="1"、重跑同120与16检查全通过，当前所有native准确绑定最终字节。独立侧此前120本已正确设置，无需再跑。此为执行疏漏补正，非新增产品缺陷/新波；[补面原数据](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/review-environment-supplement-r1/manifest.json)已供原独立岗。下一请求v2只将这项既有约束完整写明，不授新效果。

当前父envelope的source_files仍未逐件重复列190字节fairy.py；该入口已在补正重跑前由单件源补面固定、现件保持，独立同源CLI18另已执行。此限界保留为来源观测，不声称逐父envelope完整依赖闭包，也不再重复120。

独立实际补核从nonce推导11发生映射，逆向检查5块内容/完整expected receipt，并拒绝revision变更但自洽SHA的mutant。真实非空profile采用/激活加披露allow/revoke组合中，3Task保留合法固定激活、36私有Ref请求not_found、4帧无私有节点/标记。当前没有产品缺陷；[三项来源/身份/环境观测](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s2/observations-followup.json)与原采样/现实验证限界保留。
