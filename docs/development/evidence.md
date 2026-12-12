# 证据获取与复验

从[证据目录](evidence-catalog.md)选择对象，再按其源码、范围和限界复验。
机器权威为 [evidence-index.json](evidence-index.json)，结构由
[JSON Schema](../../dev/evidence.schema.json)约束。当前登记 0.1 系列和 0.2.0a1 的发布附件、
Windows 分轮回交，以及维护者持有的 Linux、历史验收、发布准备及发布执行记录。
旧的 a2 单包索引保存在[历史快照](history/2026-11-05-evidence-index.json)，不再充当当前目录。

## 三种取得方式

| 来源 | 可取得的内容 | 获取条件 |
|---|---|---|
| GitHub Release | 对应标签的 wheel、sdist、fairy.zip、SHA256SUMS | 公开 HTTPS，不要求凭据 |
| GitHub 结构化评论 | 原回交分片重组的 ZIP | 固定评论 ID、原封装格式及登记摘要全部匹配 |
| 维护者转交 | 未公开的历史执行原件包 | 通过获准通道取得指定原件，再显式指定文件 |

正常 Git 克隆包含源码、锁、检查、报告和目录；不包含忽略目录中的执行原件、模型、环境。
“需要转交”并不表示文件已经公开，也不承诺维护者永久保有原件。索引中的 local_hint
只是本机查找提示。材料失效时记录 unavailable；不要用今天的重跑冒充当时的观察。

## 使用仓库工具

以下命令在已按贡献指南准备的 Python 环境中运行；输出必须是本检出
`.evaluation/` 下的全新目录，已有目录拒绝覆盖。Windows 选用对应的 Python 路径。

```sh
python -m dev.evidence list
python -m dev.evidence check
python -m dev.evidence fetch release-02a1 --out .evaluation/evidence/release-02a1
python -m dev.evidence fetch windows-a4-repair --out .evaluation/evidence/windows-a4
python -m dev.evidence fetch publication-a4-transfer --from-file /received/a4-publication-records.zip --out .evaluation/evidence/a4-records
python -m dev.evidence verify windows-a4-repair --directory .evaluation/evidence/windows-a4
```

评论 API 若受公开请求限流，可显式传 `--gh /path/to/gh` 使用已准备的官方 CLI；
工具不读取或打印凭据。不指定转交文件时输出 unavailable 并退出 2；失败退出 1。
只有全部文件的集合、字节数和完整 SHA256 一致后才生成 verified 回执。
下载要求 HTTPS，拒绝降级、超长响应、缺分片、重复分片和错误身份。
失败留下的部分输出不是已验证材料；重试用新目录。

verified **只证明与登记原件的字节身份一致**。它不证明报告正确、平台覆盖完备，
也不运行、恢复或信任归档内的程序。需要原件级审计时，还要核对其内部清单与具体报告。
新增 a4 转交胶囊保留原发布 seal 登记的 208 件及 seal 本身，附内部 inventory；
其中记录文件的原位置，不包含完整环境、模型或未被原 seal 收录的临时目录。

普通 `dev/check.py` 仅做离线目录与导航检查，不下载证据。
增加或纠正登记后运行 `python -m dev.evidence index --write`，然后运行离线 check。
旧执行结果、失败和证据缺口保留在原报告，不由新目录覆盖。

## 复验层次

- 检查产品源码：准备环境后运行[贡献指南](../../CONTRIBUTING.md#validation-levels)中的规范入口。
- 检查发布制品：使用[发布流程](../guides/releasing.md)中的仓库工具，从完整提交冻结并验证。
- 检查历史原件：取得准确登记对象，核对原清单、执行位置、实际命令与报告限界。
- 检查真实模型或宿主：另行明确资源、数据和权限；不从脚本安装检查推断模型遵循率。

GitHub CI 日志有平台保留期限；目录没有将暂时可读的在线日志称为永久档案。
当前发布和报告入口在 [STATUS.md](../../STATUS.md)，逐批开发经验在
[开发者笔记](notes/README.md)中按主题查找。
