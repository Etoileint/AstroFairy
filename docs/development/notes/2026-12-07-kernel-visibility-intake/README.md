+++
id = "2026-12-07-kernel-visibility-intake"
title = "项目现状与内核可见性 idea 接手核对"
recorded_at = "2026-12-07T20:58:52+00:00"
occurred_on = "2026-12-07"
kind = "checkpoint"
topics = ["handoff", "kernel-visibility", "learning"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "9a18e3f5b36b4efedd174df5f6366e3078e12b1aa1e109b093336c6f4123374c"
+++

# 项目现状与内核可见性 idea 接手核对

## Context and scope

维护者要求先梳理 AstroFairy 现状，再阅读 2026-12-07 的下版本 idea。本批限于接手调查、
源码定向核对和基础检查，不形成正式设计、不实施新功能、不提交、推送或发布。
开发组织参考工作区仅作只读使用；本项目的命令、Issue、布局和记录仍以本项目为准。
已读取组织参考的原始 Router，但未启动或声称完成正式设计、流水线或独立复核方法。

起始分支 main，HEAD 为 `83e5806831068a8ad2e06ab599da65c134d3bb01`。
接手时已有 STATUS.md、笔记索引改动，以及未跟踪的 12-04 交接和 12-07 idea 目录；全部保留。
用户所给目录名中的 kerne1 实际对应仓库现有的 kernel，本批阅读后者。

## Work and observations

已读项目规则、贡献指南、当前状态、架构、主 skill、学习协议和两份交接笔记，
定向核对任务契约、State/replay、next/inspect、回执和资产种类。

- 产品为可移植 Agent Skill 加 Python 本地运行时；宿主承担语义推理与工具能力。
  SQLite 事件链和内容寻址字节是记录基础，状态、回执和检索为派生内容。
- GitHub 只读查询确认 v0.1.0a4 已于 2026-12-03 发布为预发布，非草稿。
  当前协议11、阶段包2、回执2、存储10；开发 HEAD 晚于发布冻结源。
- `gh issue list --repo Etoileint/AstroFairy --state open` 返回 #1—#4，
  其开放状态与 STATUS.md 记录一致；既有技术修复验收不等于 Issue 已关闭。
- `task_spec_value` 和 State 没有通用工作计划，`delivery_plan` 只计划交付成员。
  因此意图路线不是现成字段改名即可得到的能力。
- `asked/answered` 已在事件链中；`inspect --history` 可读取事件，
  `next.user_updates` 转发已记录答复，但默认 `_inspection` 及其回执未直接包含问答事件。
  不能把默认回执没有问答等同于历史未保存。
- replay 对每次 `answered` 均推进 revision；现有检查绑定 revision。
  计划更新、普通确认和实际约定修改的关系是后续需要论证的契约问题。
- 资产已有 workflow/guide/profile/case/constraint/tool-spec，以及独立验证、采用、
  退役、反馈和维护任务；检索已有 LanceDB、BM25/ICU、E5 和融合排序。
  这些基础不能直接视为新身份卡或双向学习需求已实现。

实际运行 `.venv/bin/python -B dev/check.py`，退出码0；开发测试72项通过，
运行时测试阶段成功后继续完成全部机械门，最终输出
`Tests, typing, style and document references passed.`。
本次没有开启真实 E5 条件测试，没有下载模型或执行原生宿主、Windows 或长期学习效果验证。
检查时产品与开发工具源码均未改动；本笔记及生成索引在检查完成后新增并单独做文档检查。
原始终端输出留在本次执行会话，未新增可移交的完整检查日志包；本记录不冒充独立验收回执。

## Decisions and reasons

按最新 idea 理解后续范围为“内核可见性”和“双向学习”。以该笔记明确的方向为输入：
约定是绑定契约，计划是从属且可修订的意图声明，实际调用、观测和交付是事实；
执行前默认等用户确认或纠正，允许一句话跳过；执行中视图从事实确定性派生。
低负担约束必须采取的动作，不限制用户按需可见的信息。

这些是维护者方向的接手理解，不是本批新作出的架构决定。
计划对象形态、确认机制、界面载体和身份卡结构保持未定；现阶段没有依据锁定技术栈。

## Uncertainty and remaining work

尚未做源码穷尽审计、权威行业资料比较或正式设计。
计划与约定修订的绑定、陈旧提示、确认/跳过的证据以及对检查有效性的影响仍待论证。
界面自动更新、生命周期、降级、渲染边界和身份卡来源/范围/停用机制亦待设计。
已有检查通过只说明当前检查范围，无新功能或真实用户效果验收结论。

## Continuation

若继续立项，先把最新 idea 的要求与上述源码入口对应，形成
“需求—现状—权威参考—拟改契约—验收依据”表，优先论证计划与约定/事实的关系。
先完成设计依据再选择展示载体；提交、推送和发布仍需具体授权。

## References

- [当前状态](../../../../STATUS.md)、[项目规则](../../../../AGENTS.md)、[贡献指南](../../../../CONTRIBUTING.md)。
- [最新 idea](../2026-12-07-kernel-visibility-idea/README.md)、[前次交接](../2026-12-04-assistant-evolution-handoff/README.md)。
- [架构](../../../guides/architecture.md)、[学习协议](../../../../skills/fairy/references/learning.md)。
- [任务契约](../../../../skills/fairy/scripts/astrofairy/_contracts.py)、[运行内核](../../../../skills/fairy/scripts/astrofairy/_kernel.py)、[运行组合](../../../../skills/fairy/scripts/astrofairy/_runtime.py)。
- [交付投影](../../../../skills/fairy/scripts/astrofairy/_delivery.py)、[资产库](../../../../skills/fairy/scripts/astrofairy/_library.py)。
- [笔记约定](../README.md)、[发布页](https://github.com/Etoileint/AstroFairy/releases/tag/v0.1.0a4)。
