# P2 权威资料核对

查阅日期：2026-12-08。用途：为本轮升级供料，不声明产品符合某项外部规范。
取得12份官方原件，定向阅读以下章节；取得全文不等于逐条完成全文审查。
URL、最终地址、取得时间、原始字节数和 SHA256 见[采购清单](evidence/references.json)。
固定版本以其版本身份引用，滚动页面以本次原始字节身份引用，不宣称其后不会更新。
原件保留在本机忽略的 `.reference/2026-12-kernel-process-upgrade/`；
公开记录包含重取路径，页面若已变化需传递原始字节，不能把新字节冒充原观察。

## 1. 语义与来源

| ID | 官方原件与版本 | 实读位置及所得 | 采用边界 |
|---|---|---|---|
| A01 | [W3C PROV-DM](https://www.w3.org/TR/2013/REC-prov-dm-20130430/)，2013-04-30 Recommendation | §5.1 Entity/Activity/Usage/Generation；§5.2 Derivation/Revision；§5.3.3 Association/Plan；§5.4 Bundle；辅助阅读 §2.2.1.2 | 实体、活动、责任主体、计划和修订可建立有类型的关系；Plan 是意图步骤的实体且无规定的专属字段。它不提供本项目的确认准入、验收或诊断可靠性 |
| A02 | [W3C PROV-CONSTRAINTS](https://www.w3.org/TR/2013/REC-prov-constraints-20130430/)，2013-04-30 Recommendation | §2.4 检验概览；§6.2 Event Ordering Constraints，含严格/非严格先后关系 | 事件顺序与物理时间不同；在其约束图中禁止含严格先后边的循环。不能据此把任意任务关系图一概限制为 DAG，或以时间邻接推断因果 |
| A03 | [Microsoft Event Sourcing pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing)，本次页面 Last updated 2026-03-28 | Solution；Problems and considerations：事件意图、并发、投影、幂等、快照与个人数据 | 官方架构建议，可比较已有事件链与派生视图；队列、CQRS、快照是方案选择，并非必须照搬。文中版本迁移建议不覆盖本项目开发期无旧库兼容政策 |
| A04 | [OpenTelemetry Trace API](https://opentelemetry.io/docs/specs/otel/trace/api/)，本次页面显示 OTel 1.63.0，标为 Stable except where otherwise specified | Span creation/Specifying links、IsRecording、Set Status、End | 可比较单父关系、跨 trace links 与观测上下文。Span 允许非记录状态，Ok 优先于 Error；结束后普通修改受限。这套语义不能直接替代不可丢失证据、未处置失败及关闭后晚到事实 |

### 语义核对要点

A01 §5.3.3 明确："A plan is an entity that represents a set of actions or steps intended by one or more agents to achieve some goals."
同节说明不定义 plan 专属属性；§2.2.1.2 进一步解释计划可以演化并描述其来源。
因此可以借鉴“计划具有身份与来源、以关联表达其意图”的语义，不能从引用 Plan 名称推出宿主已经遵循计划。

A02 §6.2 明确不从记录的时间值推导事件先后，反向也不成立。
本项目若采用修订、返工和反馈关系，须逐类定义边的含义与允许的环；
不能把流程回访误认为历史被倒写，也不能把可达性直接定义为确定的失效传播。

A04 的直接核对值：每个 span 为零或一个父 span，可另有 links；
IsRecording 可以为 false；Set Status 中 "Ok > Error > Unset"，Ok 可压过此前/此后的错误状态。
这些是与本项目现有失败保留规则不同的事实，不构成 OTel 本身存在缺陷的判断。

## 2. 可视化、更新与访问

| ID | 官方原件与版本 | 实读位置及所得 | 采用边界 |
|---|---|---|---|
| A05 | [WHATWG HTML：Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html)，Living Standard，本次字节冻结 | §9.2.3–9.2.5：重连、Last-Event-ID、解析；§9.2.1 UTF-8 与停止重连 | SSE 是候选单向通知通道；UTF-8、事件ID和重连有明确协议。保存ID不自动提供本项目所需的补发、去重、数据源绑定、原子快照或恰好一次 |
| A06 | [RFC 9110 HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html)，2022-06，RFC编号固定 | §9.2.1–9.2.2 safe/idempotent；§8.8.3 ETag；§13.1.2 If-None-Match；§15.4.5 304 | 条件 GET 是轮询候选；重复请求的效果与请求新鲜度需区分。task seq 不自动成为完整表示的 ETag，确认写入也不因使用 HTTP 就获得幂等性 |
| A07 | [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)，滚动官方建议 | XSS Defense Philosophy、Output Encoding、HTML Sanitization、Safe Sinks | 不可信文本应进入合适的文本/编码上下文；确需 HTML 时清洗，URL/属性另判。任务、计划、诊断和图标签均不天然可信；引入图组件不能替代 sink 审查 |
| A08 | [OWASP CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)，滚动官方建议 | Introduction、Synchronizer Token Pattern、Origin/Referer 检查 | 不以 GET 承载状态变更；按会话和访问模型选择防护。如果窗口具有确认/纠正操作，就同时进入写入通道设计，不能只考虑读取展示 |
| A09 | [Agent Skills specification](https://agentskills.io/specification)，滚动官方规格 | Frontmatter、allowed-tools、Body content、scripts、Progressive disclosure | 规格给出 SKILL.md 与资源组织；脚本语言与 allowed-tools 支持依赖实现，后者是 Experimental。该文件格式没有提供可据此承诺通用宿主窗口的协议，需分别核对实际宿主能力 |
| A11 | [SQLite Write-Ahead Logging](https://sqlite.org/wal.html)，本次官方页面 | Concurrency/Checkpointing 及部署限制 | WAL 中可同时读写但仍只有一个 writer，长读事务可阻碍 checkpoint，网络文件系统有限制。它是新增读服务的比较材料，不能当作当前 Store 已启用 WAL 的证明 |

## 3. 执行与人机效果的对照

| ID | 官方原件与版本 | 实读位置及所得 | 采用边界 |
|---|---|---|---|
| A10 | [Temporal Workflow Execution](https://docs.temporal.io/workflow-execution)，滚动官方实现文档 | Replays、Commands and awaitables、Durability/Reliability、Workflow Cache | 其重放会核对代码产生的 Commands 与 Event History，存在 service/worker 与执行恢复职责。这是主动执行引擎的对照，不因本项目也有 replay 就推断两者同构；本轮已批准边界不把计划升级为执行代码 |
| A12 | [NIST AI RMF 1.0 / AI 100-1](https://doi.org/10.6028/NIST.AI.100-1)，2023-01 固定版本 | §3.4 透明与问责、§3.5 可解释与可理解、Appendix C Human-AI Interaction | 自愿风险框架，为用户角色、适当信息层次与实际效果评价提供参考。透明本身不证明准确、安全或公平；它没有替本项目指定身份卡结构、记忆存储或验证长期学习成效 |

## 4. 从资料到本轮设计的约束

1. A01/A02 支持比较有类型、有身份、有来源的过程关系；是否全面采用 PROV 格式留在 P3 比较。
2. A03 支持事件权威与可重建投影的分工；新增投影需说明失效、重建与成本。
3. A04 支持引入追踪参考，同时要求明确本项目证据与 telemetry 的区别。
4. A05/A06 支持比较通知与读取通道；更新协议不能代替数据一致性、授权或副作用恢复。
5. A07/A08 是实际选择 Web 载体时的安全供料；本批未启动本地服务或请求新权限。
6. A09/A10 划清可移植 Skill、宿主适配和执行引擎的能力边界。
7. A11/A12 为读取生命周期与人机效果提供检查问题，具体指标和验证仍需本项目供应。

材料交叉核对：A01 的语义与 A02 的约束分别读取；原文短引和本次摘要分开。
网络取件与后续解释是不同动作，取件成功不代替语义正确性的独立核验。
其余外部事实直接给出章节、原文路径和原始字节身份；本轮未另做所有规范的第三方实证。
这些资料未提供本项目全部产品决定，不能从当前资料集合推断不存在其他成熟方案。
