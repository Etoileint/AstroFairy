# 机械片工具/测试供应契约 TT v2

2026-12-08。这里固定将来新增/适配dev脚本的argv与结果，不在当前编制阶段实现/运行脚本或启动产品。
原脚本参数依据实际源码核对；新增参数在所属步骤实现，不能把当前不存在的--flag记作已能执行。

| 工具/owner | 确定接口及出口 |
|---|---|
| `dev/check_process_plan_evidence.py`（S0/O03） | `--input MANIFEST --role-loads ROLE_JSON --references REFS_JSON --out NEW_JSON`；正式AWM发送另传获准只读`--method-source ROOT --require-original`。校原输入/角色必读与当前/原加载/冻结收录、参考源节号/范围端点。公开常规check只可离线核已保存数据结构/字节，不把私有源可达作为普通检出/产品运行依赖；未给源不得声称原方法已读，正式发送缺源/缺项exit1。成功exit0、声明未核exit2；节号意义仍人工 |
| `dev/check_process_viewer.py`（S5/O14/15） | `--python CANDIDATE_PYTHON --browser-python BROWSER_TEST_PYTHON --browser-cache CACHE --home NEW_SYNTH_HOME --out NEW_DIR`；显式后续授权才运行背景/浏览器。helper创建合成Task和private会话，敏感control/client数据仅私有管道/0600文件，不在argv。输出源码/工具/浏览器身份、固定cut、用例/status/观测/限界；真实HTTP/DOM/CSP/lease/退出全必需项成功exit0，失败1/供应未执行2 |
| `dev/_process_viewer_browser.py`（S5/dev测试内部） | 由上项通过指定只读工具解释器调用；只收私有stdin配置和输出目录。禁止打印原始fragment/headers/异常URL，关闭HAR/trace等秘密录制；不得以mock代真实页面，失败只输出脱敏code和固定fixture身份 |
| `dev/check_process_integration.py`（S6/O16/17） | `--python CANDIDATE_PYTHON --root NEW_DIR --out NEW_JSON --browser-report VERIFIED_S5_JSON`；输出真实R/T/X/K/F/G对应、资源输入/计时/内存/锁/故障/恢复及source/artifact identities。缺必需S5报告/其他供应为incomplete/exit2，不能核心子集过就整体exit0；失败1。不默认下载模型/安装工具/用旧业务home |
| `dev/package_skill.py`（S6/O17适配） | 新增`--out NEW_ZIP`，给定路径必须新文件/受控父目录，不覆盖已有制品；仍按canonical skills/fairy目录打包。S6使用该显式参数，不能把旧dist/fairy.zip当本轮字节。默认旧文档入口若保留也不得暗中覆盖本轮之外对象 |
| 现有metadata/锁/恢复/安装 | `dev/sync_metadata.py`默认写，`--check`只核；`dev/lock_dependencies.py --update`/`--check`；`dev/verify_recovery.py --root NEW_DIR --out NEW_FILE`；`dev/check_installation.py --node NODE --skills-cli CLI --python CANDIDATE_PYTHON --source SOURCE --out NEW_DIR`；所有实际工具路径/版本和source绑定，不能凭help或SQL夹具称原生宿主已测 |

REFS_JSON逐条`{path:<项目内规范相对路径>,sections:[<明确节号>],phrase:<短语>}`，拒绝越界/重定向源路径，
只机械核实际Markdown标题节号存在；B-PL-01范围与语义仍独立审读。实际外部方法根只用于获准AWM数据核，不写进公开原回执。
所有新脚本测试归dev/tests/test_process_*.py，产品HTTP/lease/图读行为归运行包tests，不新建第三测试根/放宽规范。
Playwright为显式外部测试工具，不纳入产品runtime/delivery/search诊断必装依赖；其元数据/原件/闭包及浏览器license由S0核，
只用全新项目cache，不设置HOME/改全局包/用--with-deps装系统软件。无法满足条件就报告供应缺口并阻真实验证声称。

## 披露新增回归（未来实施，不在编制阶段运行）

新增运行包owner文件test_process_disclosure.py，沿既有dev.run_tests入口，不新建测试根、不新采购工具。用实际Library端口/真实Store和完整CLI适配测试：完整表示/所有合法字段/原始输入跨三控制id冲突、allow与deny/revoke context、同前态CAS/两连接、当前grant失效/隐私unknown/撤回重放、全字节绑定/组合Budget、多source kind直接blob及新的备份/导入闭包。新同源测试不得用旧403/模型绿替换。

F01必须独立从导出前态/context/头/全值判定输出合法性，保留坏策略仍输出的敏感性负例，不能仅核决定提交。F02必须在真实文件后端用受控新目录检验FIFO/非普通/非私有/符号链接/身份切换有界拒绝、正确private regular existing与exclusive created分开、partial/lostack只读恢复；父进程仅有界回收本方新建且仍活的未回收直接子进程，不按保存pid/组信号清场。所有输出/超时/未知保留；平台保护未建立阻对应正例，不以全拒绝完成分享。

实际新model的全消费者Task/learning/identity/CLI/root/backup必须真测（原T18/H03）；模型/文件原型只供反例。真实host/平台/OS效果按H05/H06另记，不把合成relay证明真人/披露权。依赖/dev/build/SOURCES写入隔离B-S3-R1-01仍需证据，不在live全dev/sdist中覆盖SOURCES而称无漂移。
