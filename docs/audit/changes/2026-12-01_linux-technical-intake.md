# Linux技术实测查收与Windows交接

2026-12-01。维护者授权推送任务书供Windows取件，并要求查收本地另一agent的Linux回交。
产品保持`v0.1.0a3`/`b31b1cc5266178f43785dc157538d72757863100`，不修改已发布物或main。

## 原件与结论

原Linux执行于2026-11-09，回交总体partial：11个Linux case声称pass，15个Windows case因执行端不可用而blocked。
本次核对回交ZIP134,012字节、SHA256
`e065d2e48198ba9ab29d2ee731e2416305690b4e7d69fd50043da3b364d0f80f`；
117件清单原件大小/hash及ZIP内容匹配。128件产品输入前后身份一致，并逐件复算对应Git blob及当前产品字节。

真实HF小文件冷下载及传输中断后重试原件成立：tokenizer下载在1,380,352字节时中断，
重试后17,082,756字节及声明hash匹配。原生跨进程等待、原300秒超时和持锁者退出后接续均有程序与PID/IPC原件；
超时实际300.013秒，返回search_busy；未修改限值或手工删锁。持锁者是原生锁探针，后继走真实prepare/verify，
结论不扩展为两个真实模型网络下载互相竞争；部分事件的entered记录位于prepare返回后，不当作精确入锁时刻。

Linux安装五目标的固定标签安装、63件复制源映射、协议11交付和上游BagIt原件均通过。
但原驱动cwd仍在源码checkout内部，与任务书的仓库外要求不一致。本次未改写旧报告：
对五个已复制launcher另在新系统临时目录、隔离解释器中执行完整任务和上游BagIt验证，五格均通过，补齐该缺口。
开发驱动同时改为仓库外任务cwd并记录runtime_cwd；另真实执行一次修正后Codex标签安装/完整任务通过。
因此Linux11格按“原件＋独立补证”受理；Windows15格仍待本端执行，无新增已确认产品缺陷。

验证工具修正仅为协议11嵌套delivery、固定source标签、实际launcher、上游BagIt及外部cwd；
产品runtime/skill/锁/模型声明未改。原始工具错误、解释器选择失败和重试记录保留，不伪称所有尝试均成功。

## 交接

[Windows执行入口](../../validation/2026-11-postrelease/windows.md)和原26格任务一同推送至
`handoff/postrelease-technical-20261201`及关联新草稿PR，只用于取件和证据回交。
Linux原件在本机忽略目录`.evaluation/postrelease-technical/20261109-linux-aarch64-01/`，
本次核验与外部cwd补证在`.evaluation/postrelease-acceptance/20261201/`；未宣称原始ZIP已上传GitHub。
Windows执行不依赖获取Linux权重、venv或原始大目录；后续独立验收仍由原会话执行。
