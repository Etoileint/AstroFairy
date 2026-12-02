# 缓存发布与原生交付路径根因修复候选

2026-12-02。维护者在两项根因查收后授权“推进修复工作”，随后要求继续。
实现基准`a4f268652a0e8f06c985bb12af567d6ae2d033b7`，仍在独立交接分支，不改兄弟仓。
设计为[ADR-0013](../../adr/0013-verified-model-files-and-native-delivery-io.md)，
供料及原失败保留在[调查记录](../../repairs/2026-12-cache-delivery/README.md)。

## 实现

模型消费改为产品自有的文件声明指纹目录，不再消费/修补SDK内部snapshot。
原生锁内逐文件核验、复用有效成员，官方hf_hub_download以force_download和私有local_dir只取得缺/坏文件；
位置、普通文件、大小和SHA256核验后同文件系统替换，完整重验才ready。不读旧布局、不增加迁移或后台下载。
快路径仍检查普通目录、声明集合及成员身份；主要故障与清理故障分开，已有加载模型与当前磁盘分开。

交付通过明确的drive/UNC原生路径适配，覆盖观察、锁、暂存、复制、原子写、全验、发布、隔离和清理。
公开返回逻辑路径；不将Store.home全局重写，也不声称其他数据库/模型库/Explorer支持任意长home。
直接生成产品的RFC8493 BagIt1.0 profile，保留独立上游全验及snapshot/receipt权威绑定；
两种payload/tag摘要、完整集合、空data和百分号编码均有回归，不再调用会切换cwd的上游writer/save。
文件写入失败分类为storage_failed，不再冒充内容摘要错误；提交事实、恢复控制保持。

锁定BagIt1.9.0对百分号的标准缺口由受控补丁修正：一次编码、一次限制解码、非法原始percent序列拒绝，
已解码的文件系统名字不再二次解码。新本地版本、原官方sdist、补丁及patched module、确定性wheel、
skill副本/锁/运行身份由vendor manifest和检查门连接。旧dev轮子只留历史原件；运行渠道只含新轮子。
构建补入原有记录中已钉定的两个开发工具，无模型或其他运行依赖升级。

## 取证与验证

- 先运行缓存红回归：真实产品prepare/锁定SDK缓存分支仍留下坏普通文件；改后仅重取config并保留其他mtime。
  先运行无cwd改变回归，旧writer失败；新实现通过。原生Windows旧失败原件继续作为待复验入口。
- 本机Linux aarch64完整检查已通过（当时263运行收集、真实模型默认1skip；44开发；格式/类型/锁/供料/
  metadata/skill及三制品独立构建与运行检查）。随后新增原生Windows专用与非法percent解析回归，最终正常钩子重验。
  最终完整检查已通过265项运行收集（263通过、2项为显式真实模型和原生Windows条件skip）＋44项开发，
  包括干净sdist中vendor来源/补丁校验与skill逐字重建；类型/格式/锁和文档引用均通过。
- 真实SDK官方716字节取件及同长损坏恢复成功；完整固定模型物理复制到自有目录、六文件核验后真实E5测试通过，
  该次推理10.791秒。另运行新verify_model_recovery工具，复核仅config进入真实SDK、有效成员和源模型未变。
  此为固定原件复用，不是全量冷下载，也不是Windows原生执行。
- wheel重复固定链构建可复现；来源＋补丁与wheel模块逐字核对。最终codec增强后按新hash重建并强制重装本机候选；
  wheel具体版本/摘要以vendor manifest及交付锁为准，不在此复制第二份可漂移值。
  临时Git仓库清除继承的hook环境；实际注入父GIT_DIR/GIT_INDEX_FILE后校验仍成功且父索引逐字未变，
  官方hook文档已收入供料登记。

原始自检/失效输出、SDK观察、模型身份与推理输出在忽略目录`.evaluation/repair-implementation-20261202/`。
早期并发测试的旧verify替身不再拦截新下载流程，曾触发真实SDK入口；随后校准有效小夹具并加禁止下载断言。
该次调校不作为冷下载或通过证据；不将默认测试与显式实测混写。

## 独立复核与限界

模型验证者`model_repair_review`读源码/运行11项定向测试与独立小反例，发现三项问题：
统计缓存绕过owned-tree、清理错误掩盖主错误、doctor暴露native表示。实现者修正并加回归后，
验证者复验三项关闭、无新的范围内阻断项。统计缓存不能排除时间戳粒度内的外部同长改写，不能描述为每次字节证明。

设计验证者`path_repair_design_review`比较三个选型，推荐native边界＋限定writer＋独立validator，并提出percent及SHA512要求；
这些进入ADR与实现。交付实现验证者`delivery_repair_review`指出UNC组件漏检及干净源码包缺临时父目录，两项均修正并有对应回归/
既有sdist实际重建检查；但其服务额度中断，**没有完整交付实现复核通过结论**，不得将初步检查冒称完整独立验收。

Windows新专用回归与原LongPathsEnabled=0深/短CLI对照、模型恢复/推理、交付侧独立源码复核，
按[候选任务](../../validation/2026-12-repair/windows.md)交回后另验。UNC/其他平台未取得原生结果就保留未检。
协议11/存储10/回执投影2语义不变；未发新版本、未改Release或用户Issue。
当前是实现与本机验证候选，非原技术实测整体通过、最终维护者接受或发布裁定。
