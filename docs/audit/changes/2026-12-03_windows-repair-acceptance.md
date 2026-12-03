# Windows修复候选独立验收查收

2026-12-03。受理[Windows任务](../../validation/2026-12-repair/windows.md)的A–D回交，
接续[根因修复实现](2026-12-02_cache-native-delivery-repair.md)及
[候选平台修正](2026-12-02_candidate-platform-followup.md)。
**指定技术验收通过，未发现需要产品返工的阻断项；尚未合并main或发布。**
结论绑定下述候选及本次观测范围，不扩大为全平台、任意路径或未来使用效果认证。

## 固定输入与原件

- 候选：`2903cf65fe14c296ff3e8aa06c895c8467e39ebc`；独立源码复核从
  `a4f268652a0e8f06c985bb12af567d6ae2d033b7`到该提交。
- [执行端报告](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7363272074)。
  ZIP四个Base64分片：[1](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7363285406)、
  [2](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7363286191)、
  [3](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7363286932)、
  [4](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7363287649)。
- `repair-candidate-evidence.zip`：80,709字节，SHA256
  `9740db533db8fd3e8d032438d7e399997179e6b2fd5ef55196f084c9dc2892d1`。
  本端重组、读回、ZIP完整性与安全路径核对通过；49件成员，其中48件原件全部按inventory核对大小与完整SHA256，
  共292,916字节；清单自身为第49件，不声称其自哈希。
- 产品72件、开发101件：本端从候选Git blob独立复算，全集合、大小和完整摘要与before/after两份清单一致。
  两套安装副本各67件映射也逐件复算，缺失/额外为0；解释器生成的缓存按执行端明示排除，不充作产品来源。
- 随包两个项目驱动`diagnose_postrelease.py`和`verify_model_recovery.py`逐字节匹配候选Git blob。
  未执行随包自编程序；本端用自己的只读核验程序复算证据。

环境记录为Windows 11 24H2 / AMD64、CPython3.12.7隔离venv、Node22.20.0、skills1.7.4、
BagIt1.9.0+astrofairy.1、LongPathsEnabled=0。依赖安装记录与完整门原始输出均在包内；
不把环境记录当成另一项独立的系统策略测量。

## 任务结果

| 项 | 本端核实的结果 | 结论 |
|---|---|---|
| A 独立源码复核 | 执行端逐项覆盖自有模型发布、并发与失败清理、原生路径、BagIt生成/验证和vendor链；本端复核其观察与相关源码，见下表 | 无阻断 |
| B 完整门 | 266项运行收集，259通过、7条件skip；44开发通过，类型/格式/锁/模型/供应链/制品/文档门通过 | 通过 |
| B 原生深路径 | `test_native_windows_deep_delivery_observation_and_repair`实际执行且通过，未skip | 通过 |
| C 安装深/短对照 | 固定干净worktree供真实skills安装器copy；两组外层exit0，close与后续交付均validated/full，独立Bag.validate有效 | 通过 |
| C 实际路径 | mkstemp原始审计深组265/269 UTF16单元，短组207/211；深组最大269含4单元原生前缀，逻辑路径265仍越过旧边界；公开返回无内部前缀 | 通过 |
| D 单成员恢复 | 物理复制旧六文件，只损坏副本config；实际SDK只有一次config.json调用，716字节恢复，六成员大小/摘要均匹配声明，旧源及有效成员未变 | 通过 |
| D 真实消费 | 新缓存真实E5测试10.720秒通过；正确home重跑的doctor为verified/sha256，prepare为downloaded=false、六文件核验成功 | 通过 |

7项skip：3项POSIX权限语义、2项文件symlink缺WinError1314权限、1项模型文件symlink权限不足、
1项默认真实模型测试。junction及原生深路径实际执行；真实模型另在D显式执行。
没有把skip等同于该平台能力已验证，也不要求为这些skip提权或改变策略。

C的子进程记录为checkout外cwd、exit0；原始close与results中的close一致，阶段日志无error事件。
本端复算mkstemp的字符数和UTF16单元数，核对安装副本身份及公开路径。
D的结果来自已核对同源的驱动，其中旧源复算与有效成员未变均有实际断言；
本次没有全量冷下载，也不声称捕获了系统级全部网络尝试或重跑了300秒锁超时。

候选此前的[push CI](https://github.com/Etoileint/AstroFairy/actions/runs/46852684153)和
[PR CI](https://github.com/Etoileint/AstroFairy/actions/runs/46852694834)均在Linux/Windows通过。
本次接受增加了指定Windows机的独立复核及LongPathsEnabled=0观测，未改写此前首候选失败历史。

## 独立复核观察的裁定

| 执行端观察 | 本端核实与处置 |
|---|---|
| vendor encoder不在产品生成链使用 | 描述成立。产品自身按RFC编码，BagIt用于独立读取/验证；不是遗漏生成步骤，也不需要为此删除vendor的完整codec修正 |
| 含反斜杠的manifest key走Windows分支 | 现行产品成员契约禁止反斜杠，规范化后仍有真实集合/碰撞/摘要核验；不新增外部任意bag接入承诺，未构成产品返工项 |
| 后续成员失败时已发布有效成员不回滚 | 有意的逐成员原子发布与重试复用；prepare只有在六文件全验后才返回就绪。整组事务回滚并非本缓存契约要求 |
| 孤立代理项产生UnicodeEncodeError而不被ValueError捕获 | 判断不成立。本端实测helper抛UnicodeEncodeError，且该类型属于ValueError；现行native_path的except ValueError会转为结构化invalid。无需补丁，也不采纳“正常文件系统不可达”的理由 |
| 模型目录拒绝未声明文件 | ADR-0013的封闭集合策略，属于契约，非缺陷 |

未因这些观察增加兼容路径、放宽校验或修改产品。UNC真实共享、设备命名空间实际访问、
备用数据流/8.3短名、超长极限及真实断电不在本轮已证明范围；
被拒输入的纯函数测试与真实设备/共享操作分别对待。

## 执行事故与证据限界

执行端披露两次误用PowerShell只读变量`$home`，使doctor/prepare指向真实用户目录，
并声明删除了新建的空数据库。这属于执行事故，不是产品自动选择home。

15条命令记录中，早期两条错误home与后续正确重跑共用了两组stdout/stderr文件名；
原件已被后者覆盖，不能声称15次调用各自都有独立原始输出。
本端剔除早期两次运行，只接受00:22的正确home重跑：doctor原始回包的home明确是本项目新夹具，
两条命令、环境、新模型路径和当前原始结果一致。13组不同输出的引用闭合；
没有把旧argv的exit0与新输出拼成旧运行成功证据。

报告提及的`incident-home-second.json`不在本ZIP内，因此本端**没有独立确认用户目录清理**。
原件若仍保留，可另补档；本次不要求重跑已通过的产品验证或再操作用户目录。
这一限界不改变正确重跑的技术结果，也不改写事故历史。

## 收口与恢复入口

本端原件及核验程序位于ignored目录`.evaluation/repair-acceptance/20261203-windows/`：
五条GitHub评论原始JSON、ZIP、解包原件、`verify_intake.py`、`verification.json`及日志。
普通clone从上述GitHub分片和固定Git提交恢复，不依赖维护端本机目录。

本记录只完成指定候选的技术验收。后续可进入正常发布准备；正式合并、标签、发布和用户Issue操作
仍按当前授权及发布流程执行，不因本次查收自动发生。AstroProject-private无写入。
