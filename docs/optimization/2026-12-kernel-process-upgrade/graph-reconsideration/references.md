# 统一过程图：补充权威资料

日期：2026-12-08。六份官方原件实际取得，定向阅读下列位置；不声称逐条审查全文或符合外部规范。
URL、最终地址、时间、原始字节数和SHA256在[evidence/references.json](evidence/references.json)。
原件位于本机忽略的.reference目录；另一检出需按清单取得相同字节，滚动页面变化时须转交旧字节或重新核验。
本轮未安装TinkerPop、RDF、SHACL或新的数据库/图布局依赖。引用某模型不等于决定采用其技术栈。

| ID | 官方资料与实读位置 | 可核验事实 | 对本次设计的意义及限界 |
|---|---|---|---|
| B01 | [Apache TinkerPop current Reference](https://tinkerpop.apache.org/docs/current/reference/)，Graph Computing、The Graph Structure、Staying Agnostic、The Graph/Features；按本次字节身份冻结 | 属性图为有向、带属性的多重图；结构与遍历处理分别讨论；其接口不统一管理各提供者的schema/index，不同图实现的类型、事务等能力有差异 | 统一节点/边表示与算法/规则可以分开；选图API不会自动获得统一约束/事务。没有据此推荐引入Gremlin/server，也不把current例子当永久版本承诺 |
| B02 | [RDF 1.1 Concepts](https://www.w3.org/TR/2014/REC-rdf11-concepts-20140225/)，2014-02-25 Recommendation，§3/3.1、§4 | 图是三元组集合；subject/predicate/object有明确取值类别；dataset包含默认图与命名图，图名与图的语义关系没有由该名称自动限定 | 同一图可容纳不同类型的事实；集合本身不表示每次发生的次数/顺序，事件发生需显式身份；命名图不能直接充当权限或可信来源。并不要求本项目采用RDF序列化或语义网推理 |
| B03 | [SHACL](https://www.w3.org/TR/2017/REC-shacl-20170720/)，2017-07-20 Recommendation，Abstract、§3.4/3.4.3、§4.1.1/4.8.1及§5引言 | 以shapes graph验证data graph；可约束类、属性与封闭字段；验证期间输入图保持不变；递归shape的验证留给实现决定；另有SPARQL约束 | 声明式定义能承担一部分通用形状约束，但不自然等于写入授权/任务转移/外部效果恢复。shape递归与数据图有环是不同问题，不能把前者未定义误读成所有数据图禁止环 |
| B04 | [Python 3.12 graphlib](https://docs.python.org/3.12/library/graphlib.html)，本次页面显示3.12.16，TopologicalSorter、prepare/get_ready/done/CycleError | 完整拓扑排序要求DAG；输入值为前置节点；get_ready可给出多个可推进节点，done由调用方报告；环触发CycleError | 能用于比较步骤前置关系，但完成报告不认证成果质量；混合语义的过程图不必整体DAG。本次在实际本机解释器上执行其行为，并记录版本，未假称网页解释器与本机版本相同 |
| B05 | [SQLite Foreign Key Support](https://sqlite.org/foreignkeys.html)，Overview、§2/§4.2 | 外键保证指定父键存在，按连接显式启用；有立即/延迟约束 | 节点边可以用关系表表达并核端点存在；外键不等于端点领域类型正确，也不等于权限。本次小实验为内存夹具，未提出生产schema或图性能保证 |
| B06 | [SQLite Transactions](https://sqlite.org/lang_transaction.html)，§2/2.1/2.2 | 同时可以有多个读事务、一个写事务；读事务保留历史切面；BEGIN IMMEDIATE可因其他writer返回busy | 节点/边/提交记录的原子性可以在现有存储技术上论证；不意味着生产新格式已设计，亦不保证多进程吞吐、事件顺序或外部副作用与数据库原子提交 |

沿用的原资料：[A01/A02 PROV语义及约束](../references.md)、A03 Event Sourcing、A06 HTTP、A07/A08安全、A10执行引擎对照及A11/A12成本/人机效果。
其原始取得身份继续使用[原清单](../evidence/references.json)，本轮不改取得时间、不声称重新运行原检验。

本轮推导的边界：统一过程图、存储权威和调度能力是可分别选择的轴。
这是对上述资料及项目约束的综合判断，不冒称任一标准直接规定AstroFairy应该选哪条架构路线。
