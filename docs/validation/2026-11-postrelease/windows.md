# Windows执行入口

2026-12-02接续提示：原15格与根因定向任务已回交。分支已进入产品修复候选阶段；
原任务仍绑定原标签/提交，不能以当前分支替代其输入。当前执行[修复候选独立复核与实测](../2026-12-repair/windows.md)。

2026-12-01更新。维护者已授权将本轮任务推送供Windows取件，并查收Linux回交。
交接分支：`handoff/postrelease-technical-20261201`，取该分支关联的**新草稿PR**；旧PR #5为已完成历史任务。

## 开工

```powershell
git -c core.autocrlf=false clone --branch handoff/postrelease-technical-20261201 https://github.com/Etoileint/AstroFairy.git AstroFairy-technical-validation
Set-Location AstroFairy-technical-validation
git config core.autocrlf false
git config core.hooksPath .githooks
git rev-parse HEAD
git rev-parse 'v0.1.0a3^{}'
```

保留完整历史；已有checkout先保护其改动/旧证据，不覆盖。tag解引用应为
`b31b1cc5266178f43785dc157538d72757863100`。
记录实际取件HEAD；产品仍固定于该发布提交，分支只增加任务、已校准开发驱动及查收记录。
按README准备项目venv和core/delivery/search哈希锁，实际解释器用`.venv\Scripts\python.exe`，
无需激活、更改ExecutionPolicy、提权或全局装包。不要假定旧venv、Node、模型缓存已存在。

读[完整任务书](assignment.md)、[用例清单](cases.json)、[回交模板](return.template.json)及
[Linux查收](../../audit/changes/2026-12-01_linux-technical-intake.md)。
用例清单SHA256应为`a1ef44a7c67661d2bf4bad0b4e5c692057d7ef660497a91c0b36519be227e172`。

## 本端只执行15格

`BASE-WINDOWS`，`DL-05`、`DL-03`、`DL-04`，`LOCK-WINDOWS-01/02/03`，`LOCK-NET-01`，
`E5-WINDOWS-01/02`，以及五个`INSTALL-WINDOWS-*`。
Linux11格已查收，原生缓存300秒超时已有原件，不要求Windows端重做Linux工作。
Windows部分仍需真实原生执行，不能将Linux成功或旧Windows安装验收作为这些新格通过。

执行顺序：先BASE和DL-05负例；**先就绪LOCK-NET观测，再启动DL-03真实冷下载**，共用该网络窗口；
复用完整缓存做锁/推理，DL-04只损坏独立物理副本。每个锁超时沿发布实现原300秒限值，不能改短。
固定模型身份/六文件大小和hash从仓库声明读取。网络、资源或代理问题保留准确观察，不换模型/镜像/锁。

安装五格用skills1.7.4和`v0.1.0a3`标签URL。`dev/check_installation.py`已校准协议11嵌套delivery，
支持`--source`，并使任务CLI的cwd在源checkout外、结果记录`runtime_cwd`。
准备好Node和skills包后可使用下列入口，替换工具路径和本轮新输出目录：

```powershell
& $fairyPython -B dev/check_installation.py --node PATH_TO_NODE --skills-cli PATH_TO_SKILLS_CLI --python $fairyPython --source https://github.com/Etoileint/AstroFairy/tree/v0.1.0a3 --out .evaluation/windows-technical/installation
```

驱动在原生Windows上的行为本身需要观察；发现驱动问题可按任务书权限修正并单列diff，不能改产品回包适配。
完整命令、逐CLI调用和实际cwd/来源要取证；五个安装器目标不代表五种原生应用已加载或调用技能。

## 本次授权与回交

本次维护者授权补充原任务书的跨机器限制：可从上述交接分支取件，并在**本分支关联的新草稿PR**
回交测试报告与原始证据。此授权仅用于验证通信，不包含main合并、tag/Release、四条用户Issue或旧PR #5变更。
可以在本项目独立夹具、venv、缓存及证据目录进行任务明确的安装/下载/实测；产品、锁、版本及已发布物不变。
无需先使完整检查变绿才能回交失败；不绕hooks、不隐藏失败、不擅自提交推送修复。

按任务书封装报告、逐case结果、程序/原始日志、前后产品身份及逐件清单；ZIP用POSIX成员路径，
公布整体bytes和SHA256。严禁把venv、模型权重、下载缓存或凭证打入回交包。
本端只声称15个Windows格；整合者保留Linux原回交及独立补证身份，不覆盖其历史结果。

GitHub CLI可查找回交PR：

```powershell
gh pr list --repo Etoileint/AstroFairy --head handoff/postrelease-technical-20261201 --state open
```

若附件通道不可用，可将ZIP Base64分片放入该PR评论；每片不超过32000个Base64字符，
标头`AF_TECHNICAL_EVIDENCE_V1`，JSON包含`name/bytes/sha256/part/parts/encoding/data`，
encoding为base64，整体身份必须一致。正文从UTF-8文件用`gh pr comment --body-file`发送。
发送失败保留已发片号，不删除原始证据；只报“上传完成”而没有另一端可取得的原件不算回交。
