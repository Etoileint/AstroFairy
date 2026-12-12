+++
id = "2026-12-08-kernel-graph-p4-recheck"
title = "统一过程图：批准修订合入与P4重验"
recorded_at = "2026-12-08T17:16:47+00:00"
occurred_on = "2026-12-08"
kind = "checkpoint"
topics = ["design", "graph", "kernel", "verification"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "12e461de7c596048c7186c125ac0334eb9502d9059dddfbe23452a9084e87b1a"
+++

# 统一过程图：批准修订合入与P4重验

## Context and scope

维护者批准新P4提出的G01/G02及资源起点，合入P3后继续影响域重验。
工作限于AstroFairy设计、合成模型与记录；组织原件只读，执行者AI、独立核验及裁定者维护者。
基准仍为main的完整提交，未执行产品实施、提交或发布。

## Work and observations

当前P3七件包括读写足迹、同批槽唯一/同一前态、依赖闭合切面及11项资源起点。
示例仍为两批9记录/19关系，增加空Library只读依据并更新摘要/引用；只读不会推进源流。
新增模型26项观测、36完整切面、80部分选择与11状态独立oracle相符。
旧记录引用不核目标最新头，内部闭包只补必要前缀且不扩grant；64/65层边界有实际模型例。
六次新增SQLite事务观察成功和五修改点回滚；首轮30项/4096图/13削弱/8SQL及原guard亦重跑。
准确源与输入见下列报告和回执；不是新版内核运行报告。

首版脚本运行18项但Ruff报4项、mypy报4项；扩展后运行26项，Ruff报2项、mypy报6项。
保留当时脚本和结果；改为显式类型收窄、固定SQL查询，并将历史工作计数置于逐项遍历前。
最终代码Ruff/格式/mypy通过，没有用ignore或降级检查消除类型错误。
未误用旧模型的当前P3路径：临时目录供首轮冻结示例，原输出/失败记录均未覆盖。

## Decisions and reasons

修订落在原有Commit和GraphRead，不增加平行事实层、图数据库或调度系统。
可变当前状态前提与不可变历史Ref分开，避免为了统一而强行把每次引用变成目标当前状态依赖。
新P3单独冻结，保留旧六件P3、首轮七件输出和旧P5十四件身份；历史待批准文字不倒写。
G01/G02在所列起点内设计处置闭合，执行者未见新增结构性返工项；P4通过由维护者另行裁定。

## Uncertainty and remaining work

有限模型只覆盖元数据/引用/头/闭包子集和既有必要guard，不是完整schema/权限或一般闭包证明。
oracle描述记录依赖下合法逻辑状态，不认证物理时刻的全局快照；SQLite夹具不是断电/并发恢复测试。
资源样本未重测，只核批准数值与源身份，不证明真实性能或运行时预算保护。
完整实现、消费者集成、窗口/宿主、安全、故障恢复、用户成本与长期收益仍需后续承接。

## Continuation

下一动作：维护者核验本轮报告并裁定P4出口，获准后进入新P5，重建统一图方案的实施切片和义务台账。
尚未进入新P5，也未接受旧P5或签批设计终止；不从本批记录推导产品实施/提交/发布授权。

## References

- [当前状态](../../../../STATUS.md)及[优化入口](../../../optimization/README.md)。
- [重验入口](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/README.md)、[报告](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/report.md)。
- [输入身份](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/evidence/input/manifest.json)、[实际模型](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/evidence/model.json)、[机械回执](../../../optimization/2026-12-kernel-process-upgrade/graph-reconsideration/p4/recheck/evidence/verification.json)。
- [批次审计](../../../audit/changes/2026-12-08_kernel-graph-p4-recheck.md)；state.json捕获本批后续工作区身份，单项检验仍以自身源绑定为准。
