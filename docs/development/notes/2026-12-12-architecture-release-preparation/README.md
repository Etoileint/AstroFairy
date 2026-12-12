+++
id = "2026-12-12-architecture-release-preparation"
title = "Architecture release preparation: version and immutable candidate"
recorded_at = "2026-12-12T01:50:04+00:00"
occurred_on = "2026-12-12"
kind = "checkpoint"
topics = ["kernel-process", "release"]
baseline_commit = "83e5806831068a8ad2e06ab599da65c134d3bb01"
state_sha256 = "bca3f80bb3887958f644233764a43709c3c08f31c478f62822175ddec8c8b33d"
+++

# Architecture release preparation: version and immutable candidate

## Context and scope

维护者在原S6技术接受后要求高质量完成正式发布前全部准备，并询问架构升级是否应开启新版本系列。
组织工作区保持只读；修改和新证据只在AstroFairy。任务不授权推送、标签、附件上传或公开发布。
原root执行、原R1复核及sole recorder接续；没有新增复核波次或代用户签批。

## Work and observations

实查远端main仍为基线提交，公开最新为0.1.0a4，未见0.2.0a1标签或同名Release。
随后只读重查四条开放Issue的元数据，仍为既有#1–#4，没有更改Issue、标签或评论；回执单独落盘。
全候选初始29587文件约678MB（大量逐阶段冻结.source与状态清单）；私组织路径、常见凭据和私钥内容扫描未命中。
关键新runtime/dev源尚未跟踪，不能用commit-am或旧HEAD构建冒充本次架构。
发布清单必须逐件冻结并与Git blob/归档/制品映射核对，原始历史证据不能删除或重写。

O-S6-DOC01已到触发时点：在既有SURFACES表增加operation声明，四字段逐个错值、缺失、重复和正确恢复
均有实际反例测试。第一次静态检查检出测试assert规则和格式问题，按既有风格修正，不新增忽略或降低门槛。
两方法及定向Ruff/格式复核通过；完整规范链和冻结候选验证仍待取得本轮回执。

原R1反向全集核252执行/资源/依赖/配置，248同H、仅版本/生成plugin/guard及owner四项变化，无增删。
随后为发布工具补实际安装身份守卫：三种制品都核实际导入路径/版本，wheel和sdist还核安装metadata，
便携skill的项目安装metadata明确不适用。原R1静态发现第一稿直接比原串会错拒ADR0007允许的等价版本写法，
改用既有packaging规范化且保留三段发行身份；owner增加等价正控、错版本/类型/来源和portable边界负控。
这两dev文件是发布准备的新增影响面，不冒此前四项diff或旧规范结果覆盖。

首轮canonical实际完成512运行时（510过、2原条件skip）及101开发；新增守卫与owner通过，开发仅一项失败：
prepared环境安装metadata仍为a4，与0.2源不符，因而未进入后续静态链，整轮exit1保留。
重核66已供本地wheel后，用隔离源码构建仅供环境准备的0.2 bootstrap wheel；按锁离线准备现有两个
项目内venv（验证工具和提交hook），均实际报告metadata/runtime0.2。未改live SOURCES或冻结stage；
bootstrap wheel不是最终Git冻结制品，不冒已完成最终发行构建。当前需要受影响重验、静态及完整hook。

环境对齐后4项受影响owner实际通过，现有全部非测试门至最终类型检查时检出SURFACES异长tuple推断为object。
为既有声明表补精确dict/list/tuple类型，不改变值或降低类型门；保留本次失败原回执，随后重跑受影响与静态链。
第二轮4项owner和全部现有非测试规范门exit0，752文件格式及58源类型通过，源前后无变化。

原R1独占回验收到265冻结件后首组13方法为9PASS/4ERROR；4项metadata在setUp复制根LICENSE前失败。
root的准读源闭包未供根LICENSE，复核侧预检也漏报该已读前提，均如实保留；没有把它记成四个产品失败。
另供单件只读LICENSE annex，只重跑这4项，不重跑已过的doc2/identity1/独立6。
复核文案建议另以两件新annex承接：r13期限数明确HTTP11+直接1/等待12；旧a4讲解的新版入口改为中性状态。

原R1正式回验支持两项修复有限闭合：13不同方法最终通过、17次framework调用保留原4次setup错误；
文案新annex已核，未把组件通过升级成最终Git/制品/发布接受。root另重核Node24.22.1、skills1.7.4、
8锁包/578成员及原archive，全部同原供应，无新采购。

最终源范围核到最长相对路径256字符、66件超过230；Windows checkout默认无法从已读配置保证长路径。
只读取得当前pin的checkout三份官方源码，确认auth helper复制现global config后才临时override HOME，
且没有longpaths设置；新增仅Windows runner检出前的core.longpaths准备3行。准备好的actionlint1.7.12
经官方Release API digest/原checksum/归档成员重新核过，实际lint exit0。原R1另核精确新旧diff只有3行，
没有改变核心、pin或支持承诺；真实Windows CI仍在获准推送后执行，不能以本机静态通过替代。

首次精确暂存又实际拦住表示问题：全index/blob比对得7件CRLF原件被现text=auto/eol=lf转成LF，
不是成功冻结。7工作区原件前后H同，原失败清单/脚本/路径清单已单独保留；旧LF索引值也从实际Git对象取出。
修复采用语义面恒等属性（任意.source、冻结记录、已登记上游目录），保普通编写文本默认LF，
不把原件转换成LF。既有structural_checks新增独立重发现与五项实际生效Git属性检查，防删规则、后置及info覆写；
两owner用真实Git证明CRLF原样入index/普通文本仍LF，以及空覆盖与各覆写应红。mypy包含此维护入口。
6受影响owner及全部非测试规范链r3 exit0（753格式/59类型），源码前后同；实际整个index重新冻结仍需后继核。
此修复不改变运行时、模型、预算或架构。新21条冻结annex供原R1有限回验，不以此前13方法冒新面通过。
原R1随后5方法（2owner+3独立）全部通过，7真实原件/坏索引对象、7语义根、近似命名空间、
5trait高优先级覆盖及NUL异常均有有限反例；正式源表示修复报告支持RP-SOURCE-F01有限组件闭合。
实际根index逐件对账、完整hook、最终Git制品/安装仍分别取后继回执。

## Decisions and reasons

执行侧建议0.2.0a1，表达新架构系列而保留Alpha。可选偏好提问等待后未答，已明确以可逆准备选择采用该值，
没有宣称用户批准具体版本。版本只改_version.py，sync_metadata生成0.2.0-alpha.1。
双语README候选区与追加版本史、新双语发布说明及host版本已更新。
初稿保留a4主安装示例，随后识别正式0.2源码若保持该命令会引导使用者安装旧架构，故将顶部及固定主命令
改为目标0.2，并明确标签公开后才可使用、发布前选择a4或本地；不宣称新标签已经存在。
Alpha4逻辑讲解保留自身版本范围并新增新版入口，避免旧格式被误当当前开发契约。

宽路径扫描240件已逐类处理：上游公开示例93、项目原执行/解释器/缓存117、相对句误中18、检测字面值12。
外部组织材料约束不扩张成全项目路径禁令，原R1已明确其条款适用域；公开Git源码含非敏感本机技术足迹，
在发布面决定中明示。原件不因匹配而删改，检查规则不被降低。

## Uncertainty and remaining work

当前仅准备中，不宣称制品、安装或CI已通过。既有512运行时/99开发、browser与r13结果各保留原冻结源；
新版必须另取最终源码、制品和安装身份。仅版本、文档及守卫变化不自动要求重跑约33分钟的联合资源样本，
影响域和复用边界由原复核岗独立核定。真实用户N0/长期T0、native宿主、真实E5和其他平台限界保留。

## Continuation

完成可发布精确清单和独立入口审查，跑当前规范检查，以钩子形成仅本地Git候选，再用仓库自带release工具
执行build/verify/smoke/install/report。固定标签安装、远端CI和附件实下载属于后续获准的远端步骤。
所有结果必须记录实际输入、命令、返回码及限界；失败保留，用新候选重试。

## References

- [发布准备任务与RP-1判据](../../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/task.md)
- [发布工作流](../../../guides/releasing.md)
- [本版说明](../../../releases/v0.2.0a1.md)
- [发布内容与路径保管决定](../../../plans/2026-12-kernel-process-upgrade/evidence/release-preparation/publication-surface.md)
- [原S6有限技术接受](../../../plans/2026-12-kernel-process-upgrade/evidence/disclosure-s6/technical-acceptance.md)
