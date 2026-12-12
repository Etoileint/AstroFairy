+++
id = "2026-12-09-kernel-graph-s1"
title = "Unified graph S1 mechanisms"
recorded_at = "2026-12-09T11:26:20+00:00"
occurred_on = "2026-12-09"
kind = "checkpoint"
topics = ["awm", "kernel", "process-graph"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "08aa497eacb83027ae1d64f4c8303118960457573802f6bc582689a7ff372e92"
+++

# Unified graph S1 mechanisms

## Context and scope

维护者放行S0并授权原S1七步；沿已接受统一过程图设计和AWM四岗实施。基准与分支见本件front matter及[当前运行入口](../../../plans/2026-12-kernel-process-upgrade/run.md)。持久产出只在AstroFairy，S2–S6业务/服务/模型/发布未获本轮执行授权。

## Work and observations

已实现Store11共同事实/事务、纯GraphRead与format2机制备份恢复；[执行原回执](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r1.json)绑定固定源码与实际工具。50过程及15维护组件测试通过，类型/样式/锁/元数据等通过。真实全量319项仍249个not_ready错误/1条件skip，83开发项仍2个发行副本业务start失败，不能声称整版绿。

独立进一步确认局部resolve遗漏scope/Ref预算。先暂停live读/工具，收到独立侧无存活工具确认后仅改_graph与读取测试，另版补面送回。修复后[执行R2](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r2.json)为51过程/15维护及类型样式通过；旧全量结果仍绑定旧源。局部认证补计数不转成全史查询，也不扩大grant；独立核闭尚待实际复验，不由root签。

F01随后获独立回核闭合。F02又发现SQL busy等待未按剩余期限钳制、健康锁误报完整性失败；主库/档案共用每execute读连接机制修正，原值算法/预算不改。影响回归还暴露备份测试全局clock注入会触及新reader；改为maintenance自身clock并增强真实部分目标断言，原失败保留，不改storage_busy预期。[当前执行R4](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r4.json)绑定生产53过程/R5维护15与类型样式，独立v5/289精确输入已送，F02核闭/正式报告尚待交付。

F02后续核闭。预算原单位补面确认F03：G05使用次数被去重，G10/G11字节/工作计量不足。按原规范使单操作共享Budget，blob/认证档案与历史足迹进入计量，封存批仅解码一次、对外仍给隔离值；不改102个Limits数值。_limits.py实现/单位说明已改，不能沿用R1时raw相同声称。[当前v7执行R5](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-executor-receipt-r5.json)58过程/15维护/11流程及类型样式锁等通过，独立305源回核三项均闭合；档案精确边界和缓存不掩盖索引损坏/修改返回值等均有实际证据，正式原件固定中。

来源检查也须限定：v3探针旧数量描述保留并以实际SHA/时序另澄清；Ruff早期默认缓存接触归属未捕获，最后无缓存实际补证；mypy原本已使用独立缓存，不因宽泛假设重复或误报。独立档案探针首版将全部档案payload当selected消费量的自有失败保留，按实际fetch校准，不冒作产品问题。

原生全开发检查先发现两处S0采购后未更新的依赖数量预期，保留原4失败后按真实锁11修正；业务start两项保留后片。维护探索暴露了只读blob句柄与DocumentHandle清单投影错误：按原API/schema修正，不通过改旧算法或放宽字段过门。原输入及失败限界均留存。

## Decisions and reasons

先用真实删除变体核旧接口接线，再交独立侧分类；结论是必要片内清理而非重开切法。旧消费者清理后保持明确not_ready，Store/GraphRead/管理备份必须真实实现，不能用同一个拒绝壳冒认S1完成。证明闭包和读取权限始终分开：共享批或依赖可参与认证，并不自动披露私人历史。

同一封存/历史验证机制服务提交、完整读、重建与恢复；不另造State或任意图写API。原维护12反例保留名称/原源并[映射机制与后片领域义务](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-maintenance-test-scope.json)。15机械规格和model/contracts保持S0 ready身份；Limits全部102字段数值不变，Budget实现/单位说明已按原规范修正，_limits.py原字节已变化。未因实现方便改设计。

## Uncertainty and remaining work

[正式独立报告](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1.md)已交付：12/12判据、7/7步骤、输出3/3，三中等闭合、0未闭合；[元数据澄清](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-review-r1-metadata-clarification.json)仅修正旧限界句53文字的解释，当前58项原回执和原三件均保留。用户S1组件门未过。TaskView/LibraryView/实际计划与交互生命周期、学习和可视化尚待后片，合成图事实不认证这些业务行为。大库资源校准/完整恢复/真实平台和浏览器义务继续由S6承接；原清单预算超限仍拒绝。无外部锚不能检测整库回滚。

原方法完整装载谱系与当前身份核分列，同AI视角/历史上下文和主体理解限界不被hash消除。开发测试还有原生项目本地.test-runs父目录，不能误称TMPDIR会改址；机制夹具均用新S1实验子域。未动业务home或原环境。

## Continuation

正式四原件已行政查收、源与原工具绑定已核；[唯一最终转录](../../../plans/2026-12-kernel-process-upgrade/artifacts/recorder-s1-postreview-receipt.json)承接实际结论。[具体呈批](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-gate-request.md)和[决策材料快照](../../../plans/2026-12-kernel-process-upgrade/evidence/s1-ready-input/manifest.json)供用户裁定S1门及S2七步授权。不得因执行自检通过自行进入S2，也不因全量中间态未绿删除原业务反例。

## References

[本批审计](../../../audit/changes/2026-12-09_kernel-graph-s1.md)、[S1任务](../../../plans/2026-12-kernel-process-upgrade/artifacts/s1-task.md)、[冻结输入](../../../plans/2026-12-kernel-process-upgrade/evidence/s1-review-input-r1-v7/manifest.json)、[当前R6原工具](../../../plans/2026-12-kernel-process-upgrade/evidence/s1-selfcheck-r6/summary.json)。基准提交不是未提交源码身份；测试以自身sources.json为准，note sidecar只作本批连续性记录。工作仍未提交/未锚，未发布。
