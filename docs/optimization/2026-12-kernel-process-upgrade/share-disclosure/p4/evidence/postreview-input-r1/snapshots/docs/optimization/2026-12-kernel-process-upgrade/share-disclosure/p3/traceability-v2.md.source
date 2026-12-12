# P3需求→机制→反例→影响

机制单源为[结构](architecture-v2.md)及[字段契约](contract-candidate-v2.json)；反例计划见[P4](p4-plan.md)。本表不把计划当实际结果。

|需求|机制与依据|必要正/反例|实际影响|
|---|---|---|---|
|R01|Offer固定单资产/purpose；输出值与宿主写文件/实际发送分权|同资产另一purpose/新Offer、未经授权发送不得借许可|新Offer/管理入口/host说明|
|R02|whole Bundle冻结、Codec转换后完整文档|仅正文相同但note/source_ref不同必须拒|PackageCodec、认证预览/CLI|
|R03|现有pointer/offset分页、完整对象身份/片段说明；不存已读|大包全字段可取；单pointer读完不能冒全已读|_presentation/_documents适配与预算|
|R04|可信实际用户入口、完整原输入/id、typed关系|模型自填clear/allow或旧skip/质量不得入权威|_library/control codec/host边界|
|R05|Offer store/model/nonce/发生/purpose/whole Bundle，当前头+最终准入|改来源、同内容新nonce、撤回前后竞争、旧allow重放|新kind/head/原输入/Store只读准入|
|R06|独立注入grant，精确Ref，只直接登记blob；重算转换|Library引用Task仍无grant；多嵌引用/缺源/未来流不得展开|GraphRead可信管理入口/共享Budget|
|R07|B01机械硬拒+可信上下文语义供给，restricted/unknown拒|实际clear来源不可得或后来已知禁令，allow仍不能通过|原MC5保证说明/宿主责任；须用户先采纳|
|R08|管理分享可candidate/retired，不改变Task selectable；披露独立|stable/activation代许可失败；导入无本地披露/激活|LibraryView/导入说明/Task创建回归|
|R09|唯一Codec不改Package/Bundle2值；新值身份分列|local转换保留id/profile/知识字段，记录/描述符不得混真证据|Codec闭包与导入回归|
|R10|先核原id，再CAS决定；最终当前读；exclusive文件创建/只读恢复|提交unknown、写半截、已有不同/同值、撤回后旧输入重传|Store/CLI导出适配，原替换primitive不改|
|R11|无分享无常驻步骤/服务；Offer值+1类事实；复用文档/批次|普通任务不新增确认；大包不重复逐字段问；不新增安装|组件边界/预算与可读说明|
|R12|一个图、一个提交、独立kind、typed根/关系、派生许可|造choice假批准/独立批准表/缓存替权威均拒|可信manifest、领域codec、LibraryView|
|R13|下述共享影响矩阵，原S4和跨片均承接|共享模型/权限变更不能仅跑export例即收口|机械契约/切片/汇合/正式S4复核|
|R14|既有P2实证和本轮静态推导分列，B01条件与限界保留|不能用设计D或计划例替产品/真人/平台接受|独立D/F2、P4/P5、S4/S6与评估|

反向：Offer→R01/02/05/09；grant/转换/共享计数→R06/09/11；全量预览→R02/03/04；新事实/原输入/head→R04/05/08/10/12；B01→R07/14；输出/恢复→R01/05/10；影响和验证分层→R11/13/14。新增机械码/安全显示/根扫描若无行承接须回本表，不称14行存在即完备。

## 拟共享契约变化（候选，不改原MC或产品）

|面|候选变化/保持|为何必要与重验落点|
|---|---|---|
|协议|建议protocol12→13；新Offer格式1/原命令类型；旧裸ref export不放行|入口/字段语义变化；S0 schema/parser/CLI/host及下游固定合同重验|
|可信模型|manifest格式1与图通用载体不变；新增asset.disclosure、disclosure_offer、d.head及writer/安全显示/typed根；model摘要必变|新kind不是旧模型合法字节；S0/S1结构/权限/模型一致、S2/S3引用消费者重验|
|Store|结构版本11保持，model不符直接拒绝，无旧库迁移/兼容|未加SQL事实表/metadata权限epoch；新库/恢复旧model诚实拒绝；S1/S6|
|值|Package2/Bundle2/Profile1/既有canonical/hash/member/snapshot算法不变；Offer另有值身份|避免为许可污染资产内容；S3/S4值/导入/来源身份回归|
|codec|PackageCodec唯一转换；Library控制codec新增typed Offer/原输入/三关系/出生头前态核；Bundle根与package Ref登记可重算|备份/根审计/局部读不能漏；S1/S3/S4/S6|
|Library|新增prepare/disclosure/精确许可export、原用户控制登记集合去重/纯View效力|选择/激活不串权；S4及S2非空策略/S3固定引用重验|
|读grant|普通Task固定上下文不扩大；受信管理入口可注入已授权home读面，普通参数不能变身份|授权来源必须独立；GraphRead/RC2安全显示/跨Task泄漏反例，S1/S3/S5|
|预算|沿原Limits的command/text/blob/response/文档/graph read工作/引用/期限；整次转换与重算共享，不逐证据重置；不增任意TTL数字|实现必须把已有Budget/期限传到消费点；S0资源表、S1读取、S4超限、S5展示重验|
|CLI/host|新审阅/实际用户决定/许可export；outfile排他创建、实际结果分态、只读核恢复；原atomic_write他用保持|拒覆盖竞争和假成功；CLI/平台/host遵循；S4/S6|
|导入/备份恢复|Bundle严格不含Offer/披露事实，导入不移植许可；backup格式2布局保持、current model及新typed根全核；恢复不自动执行/不承诺防回滚|新根不得漏，旧许可限界不可隐瞒；S4/S6|
|可视化/身份/学习|管理grant可显示披露事实与依据；普通Task来源不捕获整Library控制；披露不加质量分/常设skip，不自生成新经验|安全投影/身份区分，S2/S3/S4/S5|
|机械计划/汇合|P5采用后另存受影响MC/命令/领域/资源/RC/机械片/汇合新版本，不手改旧v4|影响至少S0/S1共享模型与读、S4.05/.06/O13、S6恢复和发布；S2/S3/S5由消费点证据判定，非执行侧自报零级联|

上述是设计影响候选，不能拿执行侧此表替独立影响裁定。原S4已实现部分不凭此全推翻，但模型改变后实际受影响消费者必须在新同源基线上复验；不能用旧403结果为新model背书。

## 断点、义务与边界

B01是具体待用户决策的保证接口，不记为已满足。若不接受，出口继续拒绝并回定形/供料，原分享义务保留。若接受，P3用户D门之后的P4才执行反例；P5采用后再回机械契约/汇合与实际S4工作。/root承接P2-O01/02/03和独立O-SH-P2-01/02，触发/证据沿原[接受件](../p2/evidence/obligations-acceptance.json)；本轮供结构映射，不注销原两export错误或S4.05/.06/O13。

同AI/P1-P2自身历史、无外部回滚锚、用户身份/理解/真实披露权未认证、历史native与平台/实际宿主未知仍然在册。新命令/模型/CLI原语尚未实现、无P4/产品成绩，S5/S6未获实施授权。

## v2修正

F-SH-P3-01：仅将决定端口的可信读取/披露判断/共享预算上下文显式列入，并区分allow必需与deny/revoke可缺；B01/寿命/数值/范围及P4计划均不改变。v1和其62件冻结保留，修正不是产品实施或新的复核波。
