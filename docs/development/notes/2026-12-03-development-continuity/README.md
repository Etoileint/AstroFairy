+++
id = "2026-12-03-development-continuity"
title = "开发连续性、证据获取与发布验证工具"
recorded_at = "2026-12-03T10:37:13+00:00"
occurred_on = "2026-12-03"
kind = "checkpoint"
topics = ["development", "evidence", "handoff", "release"]
baseline_commit = "51caed8acfb89ad9c73124e077c91599bd8e3a42"
state_sha256 = "37f1c1b09ce45c496b95170809ae2ef122e3024e8944005f06b8de4c38b6856d"
+++

# 开发连续性、证据获取与发布验证工具

## Context and scope

维护者希望下一会话或其他贡献者不用依赖本次对话也能开发，同时继续使用其授权的外部开发组织。
本批补齐四个缺口：当前证据入口、仓库自有发布验证工具、简洁当前状态、可按主题发现的开发者笔记。
起始提交为 51caed8acfb89ad9c73124e077c91599bd8e3a42；开发方法原件在授权的外部组织加载，
其文本与私有路径没有复制进本仓。产品 runtime、协议、存储、a4 已发布标签和附件均不在变更范围。
仓库独立，兄弟仓只读。本批没有合并、推送、发布、改 Issue 或操作真实业务数据。

## Work and observations

先核对现有源码、贡献指南、状态、发布报告和忽略目录的实际原件。旧证据页仍只有 a2 单包，
a4 发布过程依赖忽略目录中的一次性脚本；两者会导致新接手者找到结论却无法定位原件或复用验证。
旧入口的字节保留为历史索引，当前目录按来源、源码、范围、可得性、摘要和限界登记 a2/a3/a4 共十项。
公开 Release 与固定评论分片可以直接取得，维护者转交件明确标为未公开；缺原件不返回成功。
新 a4 发布胶囊从原 seal 的 208 件逐项读回和核对，并加入原 seal 与内部清单；没有重造历史执行结果。

发布工具从完整 Git 提交冻结源码，使用 PyPA build 和已锁定 setuptools 的 MANIFEST 实现，
校验精确成员全集、源码字节、生成元数据、许可证、入口、wheel RECORD 和 SHA256SUMS。
每个执行阶段保留 argv、cwd、原始输出和退出值，绑定源清单及实际候选制品摘要。
不把新的重构建当成原发布件：本次 wheel 和 ZIP 与原件一致，sdist 的重新打包字节不同，
所以原公开附件与新候选分别验证，不混用校验和或安装结论。

新工具已实际取得 a4 公开四附件、a3 第二轮及 a4 修复的公开评论包、以及维护者持有的 a4 胶囊。
这些操作只核字节身份，不执行归档程序，也不扩大原报告的结论。
执行材料位于忽略目录 .evaluation/development-continuity-20261203/；本批已封装 529 件执行与最终工具快照，登记为 development-continuity-transfer，按获准通道转交。
普通 clone 不会自动取得；其他检出也可运行仓库工具复现，但重跑不冒充历史原件。
胶囊明确区分最终工具快照和较早失败时的工具，不声称所有历史命令使用最终代码。
完整结果和命令入口由本批审计记录承载；最终完整检查通过266运行（2条件skip）、72开发及类型／机械门。

实测暴露了加载冻结安装探针时 Python 会写入源码 __pycache__ 的问题。
保留 release-rehearsal 的失败记录，从加载动作禁止字节码写入，并在 release-rehearsal-2 全新目录重跑。
没有通过删除异物或放宽冻结源码检查来使失败变绿。

## Decisions and reasons

采用独立目录和主题索引，不向 AGENTS.md 累加会话经验；状态、设计、检查、证据、工作上下文各有权威。
机器检查可以证明结构和引用闭合，不能证明自由文本所述事实真实。
笔记采用标准 tomllib 解析的 TOML 头，索引派生生成，不增加新的数据库、依赖或后台服务。

独立设计复核指出：历史引用不能依赖当前文件名；HEAD 也不能冒充带未提交改动的测试源码。
因此历史源码引用固定完整提交，工作区 checkpoint 另记原始字节、Git mode、种类和删除项。
显式排除笔记子树避免自指，测试执行仍有自己的身份。最终提交存在后才可 verify-state，
本批尚未提交时绝不声称已经完成该比对。

独立机制复核还覆盖 Git replace／graft、链接输出目录、外跳报告、文件改成目录、过期回执等情况。
对应修正采用共享边界和语义规则，而非按某个路径或文件名添加例外。
发布 build 自身在工具执行后重新核对冻结源码，避免构建钩子改写源码后仍生成 passed 结论。
详细决策及行业原始规范入口见 ADR-0014；本批不声称完成外部方法全部正式门裁定。

## Uncertainty and remaining work

新工具本批在 Linux aarch64 / Python 3.12 上实测；Windows/macOS 的新开发工具未原生执行。
现有 a4 Windows 产品验收是其原基准，不冒称本批新工具已经跨平台认证。
证据 verified 仅为登记字节身份；没有验证所有外部 URL 长久有效，或替原执行报告补足缺失原件。

笔记捕获不含 Git 忽略的模型、环境和执行目录；也不含笔记子树自身。
正常会话结束需要主动收束；进程崩溃或模型不遵守时不能保证自动生成笔记。
长期易用性、T34 真实宿主、a4 新布局全量冷权重、UNC／极端路径等原观察边界未因本批改变。

## Continuation

先读本批审计记录，确认 canonical check 和独立复核的实际结果，再检查工作区 diff。
如维护者授权提交：正常 hooks 提交，随后用 dev.notes verify-state 将新提交与本笔记 sidecar 对比；
若提交前又改了非笔记文件，先 capture 并重跑相关检查。没有新增发布需要；未来发布直接使用仓库工具。
未来会话在相同主题继续时，从主题索引读本批即可，不应把整个笔记库塞入常驻提示。

## References

- [起始状态](https://github.com/Etoileint/AstroFairy/blob/51caed8acfb89ad9c73124e077c91599bd8e3a42/STATUS.md)。
- [a4冻结源](https://github.com/Etoileint/AstroFairy/blob/2c2829d01dff487ea590dd54b3a7485d6ddad748/pyproject.toml)。
- [本批决策](../../../adr/0014-development-continuity.md)。
- [本批检查与复核](../../../audit/changes/2026-12-03_development-continuity.md)。
- [当前证据目录](../../evidence-catalog.md)：release-a4、windows-a3-round2、windows-a4-repair、publication-a4-transfer、development-continuity-transfer。
- [a4发布原记录](../../../audit/changes/2026-12-03_v0.1.0a4-published.md)。
- [当前状态](../../../../STATUS.md)与[笔记约定](../README.md)。
