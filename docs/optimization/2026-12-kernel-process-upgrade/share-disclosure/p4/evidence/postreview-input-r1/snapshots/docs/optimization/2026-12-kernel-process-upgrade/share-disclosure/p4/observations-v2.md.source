# P4当前观察v2：检验修正后的证据

当前批准设计仍为P3 v2，B01已采纳。P4原132件含初轮观察/coverage/脚本/原输出，全部保留为历史；它们当时未检出后来的两个检验产物缺口，不能继续作为“已充分检验”的单独结论。当前模型/文件检验源为model_probe_v2及file_probe_v2；原value/S1/S2实测沿其原范围有效，未改产品/原MC或P3结构。

## 原发现和修正

- **F-SH-P4-01（中等，检查器/覆盖）**：独立岗把自有AST副本的export grant检查删掉，原脚本仍20案例/11111序列/6人工故障全绿，甚至allow→grant失效→export输出3844字节、原observer failures为空。这是真实检查器缺口，不是产品或P3设计漏洞。[修正说明](evidence/revision-r1.md)保留发现来源；原独立工具与坏副本证据由正式独立报告绑定。
- 新[模型v2](evidence/model_probe_v2.py.source)增加独立export前态/context/当前头/全值观察性质，并核基准合格读取不被全部拒绝。新增9类export负例；坏Subject仍有意接受被绕过的export guard、交出原字节，再由oracle检出。原grant失效轨迹在[实际输出](evidence/run-model-r2/stdout.txt)中仍有emitted_sha256，同时failures为export-without-independent-current-head-context-value。没有把坏模型“修好”来藏反例。
- **F-SH-P4-02（中等，文件原型有界拒绝）**：执行侧先识别FIFO疑义，隔离自建子进程运行原inspect出现2秒超时、随后仅回收该活且未回收的直接子进程（-9），[原始反例](evidence/run-file-r2/counterexample/stdout.txt)保留。独立岗另以before-original-inspect标记和0.75秒超时确认同一问题，不双计。父harness exit0表示记录成功，不是孩子没有失败；本方基准孩子仅相对耗时/父时间窗，不能补造其单独UTC或栈定位。
- 新[文件原型v2](evidence/file_probe_v2.py.source)在打开前lstat拒绝非普通/非私有对象，用NOFOLLOW/NONBLOCK及打开前路径与fd身份对账，再保留原完整值/事后身份核。原9案例因源改变回验，增加FIFO/目录/同值非私有对象3案例，[12例完整输出](evidence/run-file-r2/file-v2/stdout.txt)。已批准结构本来就要求安全普通文件/未知拒绝，故未改变保证界面或P3机制。独立是否闭合以正式报告为准，不由root自签。

## 当前实际执行层

|层|当前证据/数量|限界|
|---|---|---|
|模型v2|[29具名案例及同一有限搜索](evidence/run-model-r2/stdout.txt)：10符号、深度0–4、11111序列/43210步、基准无违例；15项人工故障敏感性检查|包括一项原grant轨迹的重复对照；不是15独立故障类，不是无界/多owner/真实host证明|
|现有值/文档/导入/备份|[原7案例](evidence/run-r1/value/stdout.txt)，完整审阅值4384B经23片重组、实际grant隔离、Profile不激活、退役导入不重置、原backup/restore|转换仅content-record夹具；新Offer/新kind/未来根与新model未实施|
|文件v2|[12案例](evidence/run-file-r2/file-v2/stdout.txt)，含实际两线程、新建/同值核/异值与redirect拒/partial或pre-fsync/响应未知、FIFO和非私有文件拒|Linux可信私有父目录；不是完整父路径/任意设备/Windows ACL/断电/硬实时证明|
|S1/S2新角度|[S1](evidence/run-s1/stdout.txt)4案例含19传输叶敏感性/真实旧控制不复活/坏import/错model；[S2](evidence/run-s2/stdout.txt)4案例含命令privacy/cross-kind id模型/实际管理隔离|S2只AST选原基准Subject定义，不重跑搜索；基准规则未因oracle修正改变，不将旧choice冒新kind实现|

当前共56具名案例，另列新版11111序列；不能把旧版同域重跑加成22222个独立起点。模型15敏感性项＋文件1项＝16个检查，独立坏规则类别15（export grant原轨迹是复核重复）。[机器案例导航](evidence/case-index-v2.json)只绑定实际源/结果，不是F成绩。

[模型回执](evidence/run-model-r2/receipt.json)、[文件/反例回执](evidence/run-file-r2/receipt.json)在执行前固定源码摘要/副本，保留argv/起止UTC/exit/stdout-stderr/36源前后身份。新版两主probe均exit0，另有基准FIFO子进程超时/kill明确非零；所有当前产品源不变。原r1/S1/S2回执同样保留。没有新安装/联网/真实模型/HTTP/browser/业务home/外发/Git操作。根/导入来源/pyc或系统级零效果不因file路径和SHA得到绝对认证。

## 模型解释、范围与未执行项

原[初轮观察](observations.md)中的状态解释/合成信任/限界仍适用于其部分，但其检查充分性被F01反例否定，当前应读本件。新oracle从动作前历史/原命令/本次ctx和实际返回值判断，不调用Subject自身的准入条件；故意坏策略仍能运行、但违反独立性质。正例读取、None下deny/revoke、同值恢复及新文件成功均存在，不能以全拒绝冒功能完成。

起点仍为单Offer/Library owner/store-model、有限id与10动作深度≤4；issuer/真实relay/语义privacy与新typed记录有效性属于明确假设。context freshness/期限和work计数是模型输入，不是当前新跨reader/OS时钟后端。普通Task/管理隔离是现有图机制的实际观察，新disclosure/HTTP投影须后续实施。T18是设计影响/当前源身份与错model拒绝的检查，新model Task/学习/identity/CLI/备份全链回验并未发生。

Package可恰好16777216B而Bundle外层多176B的真实样本，支持v2早已声明的外层预算义务；不是新设计漏洞。旧backup只含allow可回到旧许可选择仍是已接受无外锚边界，当前restricted gate仍阻断；不报反回滚能力或恢复自动发出。

F01/F02已由执行侧交回修正产物/实际回验，是否闭合与F覆盖够不够由独立岗初判、用户F门裁定。当前没有已确认需要改P3结构的反例，不表示全域无设计缺陷；不得用本次原型/检查器修正注销原S4两个export错误、S4.05/.06/O13或真实host/平台/历史native未知。
