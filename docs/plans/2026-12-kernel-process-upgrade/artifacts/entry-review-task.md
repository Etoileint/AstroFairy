# AFKG-IN-001入口独立复核任务 R1

受理主体＝/root/awm_intake_verifier；执行者/root；独立recorder=/root/awm_recorder；用户arbiter。
用户已批准四岗安排和入口复核启动，未批准本门或任何后续门。复核者仅初判，不修对象、不代裁定。

对象＝artifacts/intake-v2.md及recorder当前初始声明/分派/待门记录，版本锚由evidence/entry-r1-input/manifest.json供应。
判据＝intake-v2 §4 IN-C01–IN-C10 v1；按AWM原协议/格式/岗位规则核验，任一真实缺口如实报告。
当前请求只核意图接入，禁止把未来技术选型/机械片的未定细节直接伪装成本入口已解决或要求提前写产品。
对阶段归属本身有异议时列具体依据/影响和闭合路径，不默认接受执行者给出的归属。

## 材料与隔离

除已授权实读的方法/岗位/外部Router和目标项目AGENTS、CONTRIBUTING外，
只读manifest的allowed_read_files中逐项列出的当前文件及对应snapshot；可读取manifest本身并核SHA。
上游最终清单允许作为身份元数据读取，清单内未列入allowed_read_files的旧报告不得跟读。
需额外材料先申报路径/原因，不自行扩面；不以工具递归搜索把禁读内容带入输出。

禁止读取：本次或既有他路复核原件/结果、所有docs/audit和docs/development/notes、旧FDP/P4复核报告/模型结果、
当前或历史执行者自查回执（含evidence/intake-check.json及当前producer/verification类结果）、
records/reviews.md，以及未列入允许面的STATUS/README/current-run导航。
原设计的architecture/definitions/consumers/comparison、需求范围及S0–S6是明确允许的上游语义材料，不要求复核旧设计全过程。
当前gates/trace只允许核本次复核前的待门/令派状态，不得借此读取其他复核观点。

## 必须完成的动作和产物

1. 先保存报告骨架到artifacts/entry-review-r1.md，记录独立上下文、信息隔离、同AI视角和实际允许/禁读面。
2. 核输入当前字节与snapshot及SHA，读取所需允许材料，记录实际读取轨迹；逐条核IN-C01–10和入口四项/八项部署。
3. 独立核实际三单元加载和令派、规范记录字段/来源/相位，不把格式齐全当充分性，不把待用户门当已放行。
4. 必要机械项以自己的命令/原回执核对；不要运行产品、模型、SQL或性能测试，不安装、写业务数据、服务或Git提交。
5. 逐发现给位置/行号、描述、分级、攻击起点、闭合路径、闭合状态和机械化转化判断/去向或不转理由。
6. 报告包含实际禁读反向扫、施压/暗示面、改结论与改错误分离、不可判定/处置、核面/盲区、计数及结论行。
7. 原回执落artifacts/entry-review-r1.json，含源manifest SHA、对象SHA、实际命令/退出码/输出、实读路径及报告SHA。

无发现可以明列无发现和核面；有概念或来源缺口不得用预期进度压成通过。
读角色任命和已接受设计是授权源核验，不构成预先要求本次入口通过。
报告与JSON不携规范记录format标记，只由recorder据原件转录。
完成后将结果/真实限制和产物SHA交回，不写用户门；若输入或角色独立性不满足则停止申报。
