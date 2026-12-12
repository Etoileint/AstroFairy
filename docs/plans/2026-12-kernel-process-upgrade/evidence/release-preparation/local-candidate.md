# 0.2.0a1 本地发布候选

记录：2026-12-12T04:11:50.638250+00:00。本地验证及原R1有限独立复核完成；尚未发布。

## 版本与来源

建议并按`0.2.0a1`准备，插件由唯一版本源生成`0.2.0-alpha.1`。
0.2开启统一过程图架构系列；a1保留首次Alpha预发行定位，不将架构升级冒充稳定成熟度。
具体版本采用与公开发布仍待维护者对本候选的最终决定。

冻结源提交：`feccac8dd5263b20b093aad3b8a07ade29a2576c`；树：`d15b708396af9fbd7e24643c093e028ad21f1ec1`。
源代码及30k级记录来自同一已审字节树；实际29615文件/4798唯一blob，前后与工作区原件等值。
当前候选代码已仅本地提交，完整hook没有绕过；维护者仅授权发布前准备，未执行push/tag/upload/publish。

## 实际完成的本地验证

- 完整提交hook：512运行收集，510通过、2条件skip（原生Windows深路径、显式真实E5）；103开发全部通过。
- 规范/静态门：源码与文档结构、有效Git字节属性、锁/供应/模型profile、元数据、skill规范、753文件格式、59源mypy。
- 最新准备检查点用仓库`dev.notes verify-state`实际绑定上述完整Git提交。
- 仓库自有`dev.release build / verify / smoke / install / report`已执行，最终三制品、SHA256SUMS及3802映射复验。
- wheel/sdist/skill三种各用全新、检出目录外的离线环境完成实际任务及BagIt交付；实际运行版本均0.2.0a1，
  wheel/sdist的安装metadata同版本，便携skill明确无适用的自身安装metadata。
- 五布局codex/claude-code/cursor/github-copilot/gemini-cli，实际每布局118文件均核对源码并完成CLI/BagIt交付。
  76条命令均成功（75条布局探针及1条Node版本读数）；这不证明各原生应用发现、插件管理、模型遵循率或长期效果。

## 制品身份

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `astrofairy-0.2.0a1-py3-none-any.whl` | 343464 | `a0c1224713a9f3b451ad8c8f52048d2e492f34df243697eba00b4e9e055462d3` |
| `astrofairy-0.2.0a1.tar.gz` | 35202202 | `b9089da4e5f4e20a9fa0ba75db73e8927f79682da14ffff5c966d96f171e96b6` |
| `fairy.zip` | 443610 | `2ee3d572e26881e8de887630c4bb273e139ca2a627e271beebf1d626f6266f99` |
| `SHA256SUMS` | 270 | `b87798aa0649a7a08fd59fccaf90c9fd898a4a2051ba706c7e20724035cfc20d` |

本地目录为`.evaluation/release-0.2.0a1-20261212/artifacts/`，原件回执与准备草稿在
`.evaluation/release-preparation-20261212/`。这些路径不是公开下载，发布附件最终可得性尚未验证。
仓库源导出包含完整历史证据，体量不同于约35MB三制品总量；参见[发布面决定](publication-surface.md)。

## 修复及保留的失败

O-S6-DOC01和RP-INTAKE-F01的守卫/版本归一化/portable身份修复已有原R1有限组件回核。
RP-SOURCE-F01的7份原CRLF数据未改，原错误索引与清单保留；语义恒等属性和永久有效属性守卫已接入规范，
原R1另5方法有限回核通过，最终根index逐件与Git/制品的后继对账单独成立。

原metadata a4导致首canonical失败、wheel工具环境不带tests导致首hook失败、首次安装器临时域在检出内被拒绝，
均保留原exit/streams；分别正常配置editable0.2、回验原owner、重新完整hook和选择自有外部临时域后通过。
没有改旧失败为绿、向发行wheel添测试辅助模块或修改产品预算。

## 发布放行后仍需实际执行

推批准源并核实际两平台CI；在同一源建annotated `v0.2.0a1`并核tag CI；真实固定tag URL安装；
草稿上传精确四附件，实际下载核对；按Alpha/prerelease且不标latest stable公开，再做公开下载/可见性复验。
已准备双语release正文及具体步骤；它们不代表动作已发生或获得出版许可。

当前本地参考平台Linux aarch64。原S6的N=0/T=0、真实宿主/其他平台/真实E5、权益/身份/ambient/
无外锚回滚与资源SLO限界仍按原范围保留。不要将本地准备等同远端CI或后验认证。

原R1[最终简明报告](final-review-r1.md)及[正式JSON](final-review-r1.json)有限支持RP-1八项，
当前本地准备范围未发现阻断；这是可呈维护者裁定的技术初判，版本采用和发布确认仍由维护者决定。
[唯一转录](recorder-final-review-receipt.json)已完成，本次末尾增补均属fecc后行政记录；
证据归档另留封存身份。本文件不替代原始证据或维护者门结论。
最终JSON为34389字节，SHA256 `22165550c305d849f64a4034966d178204004e1edae6a5ab14fbdfe60670f58b`。

## 证据封存与接续

原始回执、保留的失败、原R1独立报告、唯一转录、四附件、发布正文/步骤和可离线恢复的Git包已封存。
证据ZIP：`121889121`字节，SHA256 `474101676c4f5ec0940beb680eb5f0481e776b44254d74d3499c8d081cc93381`；
包含1732成员，1731份输入已逐件核对归档字节与清单哈希。
[封存回执](transfer-seal.json)与[证据目录](../../../../development/evidence-catalog.md)提供精确身份及维护者移交入口。
未公开上传；环境/缓存/模型、历史S6大体量实验及两份重复源码导出未打包，具体排除在封存清单。
Git包及源码清单保留源码重建输入，包含的旧文档按封存时身份保存；封存后本节、目录/审计/笔记等
行政增补单独留在工作区，避免把证据包自身哈希循环纳入自身。当前公开版本仍为a4。
