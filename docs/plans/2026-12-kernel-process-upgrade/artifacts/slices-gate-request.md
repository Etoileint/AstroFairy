# 七片机械计划用户门呈批

请求维护者分别裁定以下七个明确的机械计划门。可以一次“批准”明确覆盖本表七门，或指定需返工的片。
当前请求只从机械计划进入执行前全片汇合核验；不包含产品编码或安装、服务、模型、浏览器、提交、推送、发布。

## 当前候选与审查范围

上游总计划v2已由维护者批准；本批沿高风险/完整深度、四岗分离。
[共享入口](mechanical-v4/README.md)、[MC4契约](mechanical-v4/contracts.md)、
[RC2读取接口](mechanical-v4/read-contract.json)和TT1供应边界为当前共同面。
7片/45步骤/18输出，全部仍围绕唯一Commit事实、统一GraphRead和纯TaskView/LibraryView；
没有旧事件转图双轨、可写State、计划步骤调度器或第二资产事实源。

| 用户门 | 当前对象 | 职责 | 步骤 |
|---|---|---|---|
| G-AFKG-MS-S0 | [S0 v4](mechanical-v4/S0.md) | 契约、采购与证据准备 | 7 |
| G-AFKG-MS-S1 | [S1 v4](mechanical-v4/S1.md) | Commit、完整性与只读图 | 7 |
| G-AFKG-MS-S2 | [S2 v4](mechanical-v4/S2.md) | 任务计划、交互和工作准入 | 7 |
| G-AFKG-MS-S3 | [S3 v4](mechanical-v4/S3.md) | 来源、诊断与学习 | 5 |
| G-AFKG-MS-S4 | [S4 v4](mechanical-v4/S4.md) | 资产质量、选择、激活与分享 | 6 |
| G-AFKG-MS-S5 | [S5 v4](mechanical-v4/S5.md) | 只读窗口、安全与生命周期 | 6 |
| G-AFKG-MS-S6 | [S6 v4](mechanical-v4/S6.md) | 全链验收、分发与交接 | 7 |

每门共同判据MS-C01–12 v1及本片检查点，具体版本/产出摘要由当前slice-index与producer回执绑定。
所有七片用户门通过后，再提交独立的五面接口清单/正反承接/零待决执行前全片汇合，另请用户裁定。

## 独立核验与修订

[正式独立R1](slices-review-r1.md)、[逐片原JSON](slices-review-r1.json)及[97条工具账](slices-review-r1-tools.json)
已冻结交回：七片各12/12，共84判据与45步骤初判通过，4中等/1轻微缺口在当前计划范围闭合，未闭合0。
142件主输入和6官方附件身份匹配；108件有正文或定向增量核面，34件仅身份，未完整审计产品实现。
16项方法谱系及当前三岗供给核到，原AI视角/历史延续、合作式隔离和真实身份限界如报告。
这只是机械计划初判，尚无产品测试/用户七门/执行前汇合结论。[独立记录原回执](recorder-slices-postreview-receipt.json)已完成五表追加，旧前缀保留；
七门仍均待用户裁定。[转录完成交接](slices-postreview-handoff.md)及[呈批冻结清单](../evidence/slices-ready-input/manifest.json)固定本次请求。
原v1/v2/v3及各次冻结输入保留，五项缺陷（4中等/1轻微）另版修正，不回写旧证据。
F-MS-01补便携证据/原传输本地包身份，F-MS-02补原reconciler合同/目标，F-MS-03冻结公开读取边界，
F-MS-04补Review snapshot/checker，F-MS-05统一HEAD总则与例外；正式独立侧已在v4计划范围核闭，具体证据及限界见原报告。
[执行侧承接](slices-review-response.md)将五项机械化B-MS-01–05落具体片/检查，未冒称实施完毕。

## 后续责任与范围

U01–U08、B-IN/B-PL、TS-B及两观察和本轮发现机械化承接保留；计划通过不将这些实施/后验义务记为完成。
实际执行权限供应、候选隔离env、browser/loopback/模型/平台资源和异常停止路径都在共同面/TT1中，
当前未执行。产品仍在原基准，未安装依赖或改变现有环境，没有业务home访问/提交/推送/发布。
用户为唯一arbiter，尚无本表门结论；独立初判、用户放行、全片汇合、实际产出与技术接受分别留痕。
