# S0组件呈批与S1具体实施请求

2026-12-09。当前G-AFKG-EX-S0，技术初判已具备，维护者裁定尚未发生。此件请求两项实际决定：

1. 基于下列真实源码/独立原报告和已声明限界，放行AFKG-EX-S0 v1组件门。
2. 按已批准[机械S1七步](mechanical-v4/S1.md)，授权实施S1.01–07（O04–06：共同事实/事务/GraphRead及机制备份恢复），之后仍须独立复核及用户S1组件门。

## 当前可核原件

- [独立R1原报告](s0-review-r1.md)：S0-E01–09初判9/9、七步7/7，六发现已闭合（3中等3轻微）、两观测保留。MD SHA256 `9b96514c99ae731d0436377985f9bab4d618ed008c5adbeac330b408d77740ab`。
- [结构化原件](s0-review-r1.json)：SHA256 `6292a19e21ffb668e579cca075c9eca65df6e837f82a472be72b0fde4f90a1b3`；[原工具账](s0-review-r1-tools.json)：SHA256 `f7c70d629e42bbc85903f8bc068669ca3ed3e1c6cc78c67c60b9aa0c182d2c90`。
- [最终输入R1-v4](../evidence/s0-review-input-r1-v4/manifest.json)：496源/992双面＋60原始附件绑定，SHA256 `1fb2cc366e49137cad2c822331068e089e4987006887a28eebf066c2691271e5`。原v1–v3、修订old/new SHA和188份实施前源码保留。
- [执行侧最终回执](s0/executor-receipt-r2.json)及[R6实际检查](../evidence/s0-executor-checks-r6/receipt.json)：17运行/11开发owner测试和9组检查通过，源库存与当前执行源匹配。执行自检不替代独立原报告。
- [唯一recorder原回执](recorder-s0-postreview-receipt.json)已交付，SHA256 `3c57355592375e5d4ccd4cd6caeab192041474aa533df79083d684b6e5dbe258`；五表旧前缀/新SHA及各自唯一格式标记实际核齐，当前用户门明确待裁定。

## 已完成与修复

S0建立统一Owner/Ref/Commit及26kind/66role/12slot可信定义、协议12/packet3/receipt3和预算单源；业务入口在旧库初始化前not_ready，store仍10，未冒标新schema11。
官方锁/完整静态通知/纯离线门、新隔离候选及固定浏览器准备已落实；完整官方许可载体已补，不运行browser/HTTP/model。
六项真实修订为Review正整数下界、完整通知来源、coverage整段/自缩集旁路、UTC类型、生成metadata版本遮蔽、Frame负例假绿。
旧根metadata五文件完整保全隔离，未删除原字节/改旧环境/做版本override；新守卫和真实红绿验证均有原件。
本轮代码仍未提交或发布，已发布a4标签/制品不变；这里不是整版任务产品可用结论。

## 随门审读的过程与供应限界

独立报告READ-TIMING-01如实记一次暂停期间接读取live model；当时确切字节未单独留存，不能倒推合规。该次未用于v2产品通过判断，已按准读新源重新核验，未读他路意见/执行自查正文；这不等于全过程零差错。此项须随用户裁定保留，不请求删除或追改原过程。
同AI视角/历史上下文和主体真实性、方法理解没有独立绝对保证；三岗分离及工具回执不是对此的认证。
实际OS不在Playwright官方支持范围，安装用了ubuntu24.04-arm64 fallback；ZIP/缓存与ldd只是准备证据，S5/S6真实browser/DOM/CSP/lease/退出及平台验证仍必需。
Python发行1.61.0与官方随包driver内部beta身份分列。完整上游通知载体不是整源码/链接SBOM法律审计，不声称上游从无漏项。
原始环境、wheel/ZIP/cache和部分诊断保留在本机忽略态并以hash绑定；新checkout须按库存重取，不能仅凭清单声称已有实际供应。

## S1授权的具体边界

放行后保留当前分支/已核源及隔离环境，只在本项目全新S1合成目录（本轮实验根的s1子域，创建前拒绝已存在目标）推进原七步：
替换_store为store11及唯一graph_commits/可重建索引；落实封存/精确Ref、同事务read/write前态与头合成；
实现依赖闭合且grant裁剪的GraphRead、显式cut/coverage/游标/预算与索引核重建；接format2机制备份恢复，补实际并发/故障/恢复/图读owner测试。
store11与schema同次替换，删除旧事件/资产权威写接口，不迁移真实旧库。旧格式拒绝反例只用新合成旧格式fixture，不动旧业务home。
准许为此必要的本项目代码/规格消费者/测试/实验文件写入、真实SQLite事务及新目录备份恢复；复用S0已核环境/依赖，不改原.venv/全局或系统包。
不授S2–S6实际领域/可视化实现、HTTP服务、browser launch、模型/外部AI、实际业务数据、提交/推送/发布或兄弟仓写入。
若实际切法/字段/权限/一致性含义需变，按原失败分支回对应门或FDP，不静默扩域。

未收到维护者本门明确裁定，不开始S1。原方法“未过门不进下一段”的要求由原AWM/PROTOCOL承接；本呈批不替用户签字。

[本次呈批字节快照清单](../evidence/s0-ready-input/manifest.json)在全部原件/记录和当前说明齐备后生成；它不是Git提交锚或用户签批。
