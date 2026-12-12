# P4实际观察与分层

用户已[采纳B01、放行P3并授权本P4范围](evidence/p3-gate-approval.json)。本轮检验的是已批准v2设计与其明确假设，不是新分享产品；产品/原MC/model/Limits/旧失败未改。正式F/F1/F2结果由独立岗及用户关口另判。

## 1. 实际执行

|执行件|实际动作/输出|能说明与不能说明|
|---|---|---|
|[模型原件](evidence/model_probe.py.source)、[完整输出](evidence/run-r1/model/stdout.txt)|20个具名案例；10符号字母表、深度0–4共11,111条序列/43,210步，独立轨迹性质检查未输出违例；6类人工故障均被观察器捕获|是有界模型对批准规则的实例化；不证明无界状态、真实用户/issuer或生产实现|
|[值原件](evidence/value_probe.py.source)、[完整输出](evidence/run-r1/value/stdout.txt)|现有机制7/7案例正常结束；完整Offer+Bundle审阅值4,384字节经23片重组；当前GraphRead越scope拒绝，既有导入/退役去重/profile/备份恢复实测|在当前源身份绑定的工作树环境中真实执行既有机制；local转换仅为遵原契约的content-record夹具原型，未来新kind/codec未实现|
|[文件原型](evidence/file_probe.py.source)、[完整输出](evidence/run-r1/file/stdout.txt)|9个案例含排他创建/0600、同值只读核、不同值/符号链接拒覆盖、三种unknown和实际两线程竞争；1个人工“有许可就写成”故障被文件证据否定|Linux aarch64私有合成目录；父目录预信任，不是完整路径防护/Windows ACL/断电或目录持久性证明|
|[补角S1](evidence/supplement_probe.py.source)、[实际输出](evidence/run-s1/stdout.txt)|19个实际传输叶字段逐一改值使whole Bundle摘要不同；既有控制被后来控制取代后旧输入重传不复活；截断Bundle不入图；错model备份拒恢复|新增角度而非重跑整轮；部分叶修改不是合法Package，只证明字节身份敏感性，结构另由Codec核|
|[补角S2](evidence/context_probe.py.source)、[实际输出](evidence/run-s2/stdout.txt)|命令自身restricted/unknown即便上下文clear仍拒；跨控制kind同message_id冲突的模型案例；现有普通Task无法读管理控制，管理入口可读|只AST选择已冻结模型定义，没有重跑全部搜索；管理隔离实际使用旧choice kind，不冒新disclosure实现|

[执行总回执](evidence/run-r1/receipt.json)在执行前保存6件源/输入副本和SHA、每进程argv/cwd/双UTC/exit/stdout-stderr，三独立进程并发后全exit0；S1/S2另有[source-bound回执](evidence/run-s1/receipt.json)和[回执](evidence/run-s2/receipt.json)，均exit0。每次36项产品源前后核同。原解释器3.12.13/SQLite3.53/Linux aarch64及导入30个项目模块实际路径/源SHA在原输出；ORT flag在SDK可能触及前设1，但本轮没有真实模型/SDK推理、服务或网络。文件与数据库均新合成home，保留实际样本，不触业务资料。

共44个具名案例，另列11,111条模型序列；不能相加冒运行时测试数量。期望的权限/冲突/坏输入拒绝不是工具失败；7个人工故障是检查器敏感性对照，不是新产品缺陷。本轮没有非零exit探针或源修正重跑。P2原r1失败、P3原接口缺口与旧S4两export错误仍保留原件。

## 2. 反例作用与模型解释

模型状态只含单个Offer的原命令历史/当前语义头及已准入的内存字节；源/隐私/时限由合成Context输入，前提是可信issuer和已验证记录。消息索引按全部登记用户控制使用同一id空间；S2以旧choice原命令作冲突角度，不建立新生产事实。`admit`/`emit`分拆只是观察撤回线性化点前后的手段，不新增可转让ticket接口。

轨迹观察器不调用Subject的权限方法：它从动作前历史/完整原命令、实际relay/context和动作后状态检查原事实纯重放、拒绝不变、CAS、allow所需来源/语义/预算及单次追加；值输出另核完整原始字节。人工故障分别绕grant、把模型当用户、重放复活、忽略CAS、逐项重置预算、只绑package，以及许可冒充文件成功，均构造了具体反例轨迹。它们说明检查器能察觉这些变差，不证明所有故障可见。

状态起点与删节：固定一个Offer/一个Library owner/单一store-model、有限消息id生成、10类动作和最大深度4；不枚举全部多Offer/多owner共享提交、全部任意JSON、真实SQLite跨进程或外部issuer并发。可信schema/角色/issuer来自既有前提，不由bool夹具认证。无永久TTL、权限可在当前ctx失效时拒；freshness/deadline在模型中是显式输入，不是时钟后端实证。完整未来根注册只做小型预期根集的缺失反例，没有实现新的LibraryCodec。

值层实际调用当前唯一PackageCodec/原始canonical/文档/GraphRead/Library导入及backup/restore；包转换仍是新策略原型且只取真实model声明的`content.ref`直接blob。额外看起来像hash的附件正文不进入直接blob集，输出descriptor只含指定RecordRef与直接根，不声称已遍历所有未来kind。Profile内容和evidence id/知识字段没有被此转换或导入重写。实际包可正好16,777,216字节，Bundle外层为16,777,392，验证了为什么必须另核外层预算；这个反例针对“只验包大小”的较弱办法，是v2已声明规则的依据，不是本轮新设计缺陷。

文件层允许部分/unknown，不能用全拒绝包装功能完成：实际新建成功、同值existing核验成功、响应丢失后只读核成功均有样本；部分写冲突保留私有半文件，未盲删/覆盖/发出。不存在路径的恢复只读返回unknown而不创建。两线程只有一个created，最终字节属于那个成功创建者。父目录安全/不重定向/私有ACL的完整实现和多平台还必须后续实证，不能从x文档或正例0600推为已证明。

旧备份只含allow、不含后续revoke的模型会恢复旧选择；这是已呈并接受的无外锚边界，不伪报新发现或反回滚能力。当前可信判断restricted仍阻断，并无恢复自动输出。实际原backup/restore也保留该限界；未来Offer/新根缺失/新model必须另实际检验。

## 3. 覆盖、发现和后续

逐T/R追踪见[覆盖表](coverage.md)，机器导航见[44案例索引](evidence/case-index.json)。各组区分模型、当前机制、文件原型和静态影响核读；不能写成18组新产品测试通过。特别T18只核当前同源性/错model拒绝及受影响职责，未来新model Task/学习/identity/CLI/备份完整回验尚未执行，属于P5采用后的具名实施义务。

在本次起点/模型与当前机制范围内，未构造出推翻已批准v2规则的新设计反例；不是全域无缺陷或真实效果保证。B01是已批准保证接口，不因此证明实际人类权利或宿主必正确。本轮未申请裁剪需求，也不以原型补丁掩盖设计问题；若独立复核发现映射/规则/证据缺口，按真实发现回补或回P3及影响重验。

P3-O01由实际B01批准证据承接；P3-O02的执行层材料现已产生，但独立F与用户出口仍未过，不能先宣称义务整体完成。P3-O03/04及原S4.05/.06/O13、两export错误、B-S3-R1-01/02继续。当前产品没有新分享出口可验收，未动原MC或进入S5/S6、安装/真实业务/模型/服务/外发/Git发布。

导入限界：`__file__`/模块源SHA与前后身份提供来源线索，不是对既存pyc、第三方闭包或OS全系统副作用的绝对认证。各回执均有实际退出/双UTC；源代码和实际工具双面保留，仍不追认历史原生环境零效果。
