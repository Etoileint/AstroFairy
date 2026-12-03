# 当前开发状态

核对日期：2026-12-03。本页只保留当前接手需要的信息；实时 Issue 状态以 GitHub 为准，
版本事实以标签与对应源码为准，历史过程在[历史导航](docs/development/history/README.md)。

## 从这里接手

1. 读 [AGENTS.md](AGENTS.md)、[CONTRIBUTING.md](CONTRIBUTING.md)，准备环境和提交钩子。
2. 运行 `python -B dev/check.py`。检出须含完整 Git 历史；普通检查不下载模型或执行证据。
3. 从[项目 Issues](https://github.com/Etoileint/AstroFairy/issues)或维护者指令选定获授权的工作。
4. 按[证据目录](docs/development/evidence-catalog.md)和[开发者笔记主题](docs/development/notes/INDEX.md)取所需材料。
   使用维护者外部开发组织时，加载其原件并遵循[组织边界](CONTRIBUTING.md#external-development-organization)。

## 已发布基准

- [0.1.0a4 Alpha](https://github.com/Etoileint/AstroFairy/releases/tag/v0.1.0a4)，2026-12-03公开。
- 冻结源码 `2c2829d01dff487ea590dd54b3a7485d6ddad748`；目录／调用名为 fairy。
- 协议11、阶段包2、回执2、存储10、归档1；开发期无旧库兼容承诺，使用获准的新 home。
- [双语发布说明](docs/releases/v0.1.0a4.md)、[项目逻辑讲解](docs/guides/understanding-astrofairy.md)。
- [发布原记录](docs/audit/changes/2026-12-03_v0.1.0a4-published.md)：冻结源的 main/tag
  两平台 CI、三制品隔离安装、固定标签五目标复制、公开四附件下载已核验。
  这些结果各自保留执行范围，不认证所有原生宿主或长期产品效果。

## 当前收到的问题

本页最近核对时四条用户 Issue 保持开放，状态／评论不随发布自动变更。
[Windows a4修复验收](docs/audit/changes/2026-12-03_windows-repair-acceptance.md)
已通过指定技术范围，无已知产品返工阻断。此前失败及取证缺口保留原记录。

| 入口 | 已修复的根因 | 尚保留的验证边界 |
|---|---|---|
| [#1](https://github.com/Etoileint/AstroFairy/issues/1) | Windows 条件依赖因宿主 marker 求值遗漏 | 已有原生条件依赖／导入／任务和 CI；不等于全平台认证 |
| [#2](https://github.com/Etoileint/AstroFairy/issues/2) | 空库准备跳过、检查弱于实际消费，以及损坏自有缓存发布问题 | 已有真实 E5、冷准备、中断和锁观察；a4 自有目录新布局的全量冷权重未重新执行 |
| [#3](https://github.com/Etoileint/AstroFairy/issues/3) | 原生路径与 POSIX 分类、临时文件深路径、BagIt codec 边界 | 已有深／短路径、junction、repair、三制品；UNC、极端路径、ACL及其他重解析点未穷尽 |
| [#4](https://github.com/Etoileint/AstroFairy/issues/4) | 状态提交后导出失败仍被推断为交付成功 | owner 关闭／导出／恢复回归已过；T34 真实宿主接续仍待观察 |

真实团队易用性、模型遵循率、长期收益、更多宿主／平台及断电级故障验证仍按原范围保留。
不把尚未执行的验证记成通过，也不因此自动重开已验收技术修复。

## 本轮开发

证据入口、发布验证工具、当前状态导航和逐批开发者笔记已补齐；定向独立复核无剩余实质发现，
完整检查通过266运行（2条件skip）、72开发及类型／机械门。
设计见 [ADR-0014](docs/adr/0014-development-continuity.md)，实施／验收记录见
[本批记录](docs/audit/changes/2026-12-03_development-continuity.md)。
这批只涉及开发自足性，不改变产品协议、已发布标签／附件或兄弟仓。
后续提交、推送及发布按具体授权执行；本轮准备本身不触发新版本发布。
