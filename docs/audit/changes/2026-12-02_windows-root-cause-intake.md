# Windows深路径定向根因取证查收

2026-12-02。维护者通知Windows执行端完成[定向任务](../../validation/2026-12-root-cause/README.md)。
本端从[PR #6报告](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7332977724)及
[第1片](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7332978271)、
[第2片](https://github.com/Etoileint/AstroFairy/pull/6#issuecomment-7332978905)实际取得原件。
这是根因取证查收，不是产品修复验收。

## 身份与完整性

- ZIP 30,241字节，SHA256 `a6d51d8bb9d4de41d4a2cab26dfc8c2108574fc0b9e8c8d67a0542a83ea66b69`。
  两片严格重组，路径/重复/链接检查后安全解包；17成员包含16件清单原件及清单本身。
  16件文件的集合、大小、完整SHA256全部复算一致。没有执行包内程序。
- 产品68件与`b31b1cc5266178f43785dc157538d72757863100`的Git blob逐件一致；
  开发输入97件与`59833e7e608d1ff2a69c49eaf9dedbbbdc5f5a8c`逐件一致。
  两组根目录覆盖集合均由本端Git重发现，不只复读执行者的match字段。
- 回交诊断程序与Git原件逐字相同，SHA256
  `e91bade6b96050fde790803ad0684c75c7215118706900b31896f5e2d80899be`。
- 原生Windows11 24H2/AMD64、Anaconda CPython3.12.7、SQLite3.45.3、Node22.20.0、skills1.7.4。
  LongPathsEnabled=0及相同提权级别来自环境记录；本端未重跑或修改该环境。

## 原件支持的结论

| 观察 | 深路径 | 短路径对照 |
|---|---|---|
| close子进程 | 完成，exit1 | 完成，exit0 |
| 实际记录的staging目录长度 | 245 | 183 |
| 失败位置 | `_build_staging` → `Store.copy_to_file` → `tempfile.mkstemp` → `os.open` | 无该失败，完成后续阶段 |
| 原生异常 | `FileNotFoundError`、errno2，未提供winerror | 无 |
| 实际失败文件名长度 | 260 | 无失败文件名记录 |
| 产品交付观察 | failed，committed=true、committed_seq=10 | validated，上游BagIt检查valid、成员1 |

本端重新解析原始阶段日志、计算全部记录路径长度；失败文件的父目录确为已成功创建的staging。
basename为`.copy-g8zhpxb7`，14字符，加分隔符为15：245+15=260。
短组的198是按相同命名开销计算的推导值，不将其描述为原始日志中实际记录的临时文件路径。
短组results与原始close响应相同，实际调用以Python `-I`进入安装副本，cwd在checkout外。
两条外层命令使用同一解释器/工具/驱动，只指定不同夹具与日志位置；随机任务标识/临时目录各自生成。

结合冻结源码和[Microsoft官方路径限制](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation)，
**本环境的失败已定位为内部暂存/临时路径展开触及经典Windows路径长度边界**。
MAX_PATH=260的定义包含终止NUL，不能将260个可见字符当作可成功访问的承诺。
errno2不是“父目录确实缺失”的充分依据，也没有原件支持把它写成WinError206。
该失败发生在BagIt生成调用之前；没有依据将其归为Copilot宿主、BagIt校验或模型问题。

产品层根因是：许可/使用的home和逻辑成员没有与实际生成的staging、临时文件、BagIt层次及平台I/O约束
形成完整的路径可用性契约。缩短`.copy-`或一个UUID只移动边界；其他临时写入和后续层次仍须统一设计。
最终采用何种原生路径适配、布局及许可策略，留给正式方案对照权威实现后决定。

## 归档限界

commands.json引用的四件`raw/rootcause-{deep,short}.{stdout,stderr}.txt`不在ZIP内；
两组close子进程的原始stdout/stderr及calls均已取得，外层起止/退出码只能按命令记录受理其范围。
source-identity.json记录于02:32:25，为两组执行后的单份清单，不冒称本轮分别取得了前后两份清单，
也不把仓库输入清单扩大为已独立取得每个安装副本的完整摘要。
此前01:33的产品原件清单已在上一轮查收；它不是本次新生成的运行前清单。

analysis.json中“13 characters plus separator”是派生说明的计数错误；本端依原始basename复算为14+1。
不改写原件。未测试严格阈值、其他解释器/令牌、UNC、路径前缀或实际修复效果，不能声称普遍平台认证。

上述限界不否定已保存的操作级失败与对照结果；本轮定位目标达成，不因缺失归档而重跑整套或再次下载。
修复后验收仍须保留完整命令原件、清晰的前后/副本身份以及新路径机制的原生验证。

## 结论与后续

受理本轮用于F-INSTALL-01根因定位的取证；归档完整性带上述限界。两项新失败的根因输入已具备，
正式修复方案仍由维护端完成，覆盖缓存消费发布与完整路径生命周期；此查收不授权执行者自行修复产品。
Windows本轮不再追加实测，后续按正式修复后的验收任务执行。产品仍未修复，原技术实测总体不通过。

本机收到的评论/ZIP/原件、独立核验程序及`independent-verification.json`位于忽略目录
`.evaluation/postrelease-acceptance/20261202-windows-root-cause/`；GitHub分片为其他机器的实际获取通道。
本次只更新查收和导航；产品、锁、发布物和兄弟仓均未改动。
