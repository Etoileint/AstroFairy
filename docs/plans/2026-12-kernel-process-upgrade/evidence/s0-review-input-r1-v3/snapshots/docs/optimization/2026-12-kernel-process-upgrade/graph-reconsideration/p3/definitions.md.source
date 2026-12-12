# P3：领域定义、值身份与头槽清单

日期：2026-12-08。P3及G01/G02修订已获准合入；为[结构](architecture.md)供应闭合的kind家族/角色和规则归属。
本件是语义清单，名称用于设计，不假装已经生成新协议schema；没有为每个kind要求一个类或一个模块。
共同定义由可信代码随模型格式固定，运行中不可由用户内容/资产/宿主临时添加规则。
定义同时登记允许写入者、命令及来源；通用描述追加不能生成Call/Review/用户控制/资产质量事实或改业务头。

## 1. 必要记录家族

| 家族/逻辑kind | 固定值与关系 | 独立领域规则 |
|---|---|---|
| task.created | 原始请求/来源/TaskKey；初始Agreement、输入、固定资产/策略来源关系 | TaskKey由运行时供应，原请求不覆盖；创建不能伪造本次用户确认 |
| agreement | 规范任务约定、revision标识、refined状态及修订依据；准则/治理来源 | 真实要求变化与context推进约定；纯确认不推进；受保护准则与资源策略保留 |
| criterion | 原准则id、fingerprint/checker/scope/目标定义；所属Agreement | 既有content/member/collection目标精度；同名跨版不代替身份 |
| plan | 展示次序/理由、Agreement、前Plan、Intent成员、Plan-local depends_on、basis | 当前头前提、完整成员/依赖校验、从属/确认；不调度、不设步骤完成状态 |
| intent | 本任务内逻辑key、意图原文/理由、可选前Intent版本 | 精确引用可跨Plan明确复用；同key不同版本不合并；不跨Task偷换身份 |
| call | 调用身份、能力/参数/合同及effect/counting、固定Agreement/Plan/epoch/Intent/回应依据 | invocation-first；同一准入/预算/权限/未知结果约束；reconciler固定原目标/合同 |
| observation / output | 原Call、producer/origin/status/result及实际产物描述符；输出来源关系 | 记录每次观测，不last-write-wins抹冲突；模型report不能冒充tool观察，正式输出按合同核验 |
| content / member / snapshot | 不可变字节地址/完整成员/快照值；来源/包含关系 | 值身份如下节，role/path/media/集合完整性保留，重复发布不抹失败 |
| review | 准则、精确目标、producer/checker contract、snapshot、evidence/replaces及判断 | 当前适用/失败处置只由共同Review规则判；图可达/新解释不结案 |
| question / user input / question control | 原文/来源/message_id、答复目标、确认对象/epoch、replace/withdraw理由 | 输入去重、主动纠正/历史答复、待答和task确认策略分别处理；来源仍在合作式信任边界 |
| feedback / learning decision / captured source | 原反馈、maintain/defer/no_change依据、固定源切面/文档及child | 不以沉默当成功；源决定与child原子，捕获源不授予未来历史 |
| delivery plan / progress / outcome | 原交付成员集合、成员进度、partial/failed/cancelled/complete发生 | 交付成员计划不同于意图Plan；关闭与导出观察分开；关闭后仍保留合法晚到事实 |
| asset package / validation / quality | 原包规范值、类型化证据/出处、base、验证Task及候选/trial/stable/retire发生 | Library质量规则不变，外部包引用由唯一编解码规范化并核对；采用不生成用户激活 |
| asset choice / standing activation | 实际用户来源、目标版本/家族/精确条目、future_tasks范围/值、控制前提及撤销 | selectable与质量分开；导入/新版本不继承激活；当前Task覆盖独立于未来选择 |

TaskView/LibraryView以这些kind/关系及头在固定cut解释当前含义，不再为各家族另建可变权威状态表。
单个普通诊断报告仍用Call/Observation/Output，不为了名字统一专造诊断状态家族。

## 2. 关系定义必须供应的字段

每个关系kind都登记：允许的anchor kind、source/target kind、同Task/同Library或明确跨范围条件、
每个anchor的允许基数/重复条件、来源类别、领域角色及默认安全呈现。
anchor必须新生于该Commit且完整封存。依赖关系可从旧Intent出发，但其新anchor只能是本批的新Plan。
可验证端点和可披露端点分开核，完整性关系不授予读取目标正文的权力。

Call的Agreement/Plan/epoch等上下文是有固定角色的关系集合，不能在任意parameters中藏一份平行上下文。
Report/Observation只引用原Call，不重写它的关系。
Review的criterion/target/evidence/replaces、Input的replies_to/decides_about及资产本地证据也都使用登记角色，
不能让图消费者从字符串猜它们。blob摘要、canonical descriptor、TaskKey/家族选择器按其值类型核验，
它们不是可随意当作RecordRef解引用的字符串。

plan.has_intent要求1..256个成员、同Task、成员key唯一，display order一一覆盖；
plan.depends_on的anchor必须为本版Plan、source/target均为成员、不自连、不重复，所选子图无环。
首版AND前置语义固定，不开放表达式、OR网关或自动步骤调度。
plan.agreement恰好1个当前精确Agreement；plan.revises仅在替换时恰好指向既有当前Plan，初次无前版。
intent.revises至多1个同Task旧版本，记录声明的修订，不能由它推导产物或检查自动复用。
其他角色由上述领域家族原契约供应，类型/基数/作用域变化需更新模型格式与影响域检验，不能在视图里特判。

## 3. 图记录身份与既有值身份

| 对象 | 值身份/适用规则 | RecordRef承担的不同职责 |
|---|---|---|
| 内容 | 精确不可变字节摘要及原读取范围 | 哪个任务/资产以什么来源持有该值，不证明唯一生产者或授予全库读取 |
| 成员 | 原完整descriptor：内容、path、role、media type、bytes等 | 哪次观测/发布选择了此成员，不能只用内容相同替代成员身份 |
| 快照 | 原规范完整成员集合及snapshot digest | 哪次发布发生；相同快照值可多次发布，旧失败不可因新包装记录而消失 |
| 资产包 | 原不可变canonical package ref/base/版本，外部传输身份显式 | 本地质量/选择/激活发生及其来源；导入声明不变成对方可核的本地事实 |
| Plan/Intent/Call/Input/Review等发生或声明 | 不以文本相等代替版本/发生身份 | commit digest＋local key精确指称，原上下文/版本/原话不能跨记录偷换 |

这避免“所有东西都是节点，所以所有东西只比较节点id”的错误。
Review适用仍由Agreement/准则fingerprint/精确值目标、模型snapshot及checker/evidence/失败处置共同决定；
同Intent或同Plan的图可达性不替代任何一项。

## 4. 头槽与改变权

共同存储只实施登记的条件头变更，领域命令决定何时允许。
head-change带owner/slot、expected原引用、新引用/空值及本次新记录依据。
每批(owner,slot)唯一，全部expected核同一准入前态；不能逐项消费本批临时结果，来源/允许命令/目标kind仍分别核对。
每个owner足迹唯一、标明read/write及原头；read不带下一序号且不改源流，只有write可以拥有本批新事实/头变更。
所有足迹和语义前提在同一事务校验，不能把实际依赖的只读当前状态藏到足迹之外。
没有消费者能直接改头，头值可从Commit重建。

| 头槽/选择范围 | 允许的领域动作 | 关键前提 |
|---|---|---|
| task.agreement | 创建/真实修订/context | 当前头/seq、原准则与权限；上下文新要求不能伪装纯确认 |
| task.plan | 初次声明/按当前base局部或整体修订 | 精确当前Agreement及原Plan、成员与依赖完整有效；新版本触发新的内容确认目标 |
| task.pending_question | ask open/replace、匹配答复、withdraw | replace/withdraw指向当前问题并给理由；晚答旧问题不清新头，撤回不冒称已答 |
| task.confirmation_policy | 创建的初始依据、task级skip/require | 明确用户来源/原epoch；新记录自身成为新epoch，普通accept/skip brief不推进此头 |
| task.confirmation_decision | accept/skip当前内容目标 | 精确Agreement/Plan与原epoch；消息幂等先辨历史事实再算当前效力 |
| task.outcome / delivery相关头 | 关闭或有依据的交付推进 | 完成所有既有/新增条件；部分/失败/取消诚实；导出失败不回滚已提交关闭 |
| library质量/头选择 | 候选、验证、采用、退役 | 验证质量与来源/base规则，变化不改旧Package或历史Task |
| library家族/版本选择与条目激活 | 有出处的enable/disable、明确future_tasks激活/撤销 | 当前控制前提、本地用户来源、精确已采用条目；导入/新版本/enable不重建已撤销激活 |

Call的未知/成功/冲突不靠“最后一次status头”裁决，保留全部Observation并由共同规则计算。
流程切面由拥有者流头固定，语义头由该cut内head-change固定。
同一状态cut须闭合共享写入、所见读取前提及已用Ref出生批依赖；显式头矛盾即拒绝，未显式范围只补所需最小前缀。
内部核验闭包不扩披露grant，缺失/分叉/预算耗尽不能冒称完整；历史比较保留各自cut，恢复须核管理范围头/Commit清单。
具体存储槽名、协议字段、格式编号在实现前由单源冻结，本表不是另一套运行时配置表。
