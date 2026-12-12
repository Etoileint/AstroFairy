# P2 一手材料目录与使用边界

采购：[执行源码](evidence/fetch_sources.py.source)、[实际回执](evidence/sources-r1/receipt.json)。各行包含实际请求/最终URL、HTTP状态、双UTC、响应头、字节数、SHA256。2026-12-10公开只读GET；TLS及来源URL不是作者身份或长期现行性的绝对证明。无仓库/用户数据上传。OWASP master由官方仓库API解析为 `c7b0c24de68defd5bcb8fd4785c5f907db473cd7` 后取同一提交原文；这只锚采购时的快照，不称未来最新版。

|材料|实际使用部分|本地原文|
|---|---|---|
|OWASP Cheat Sheet Series / Transaction Authorization Cheat Sheet|§1.1、1.4–1.5、2.1、2.3、2.5–2.10，正文已读；具体引用按小节定位|[事务授权](evidence/sources-r1/owasp-transaction.source)|
|OWASP Cheat Sheet Series / Authorization Cheat Sheet|前65行：least privilege、deny by default、every request、框架选择；不以其余未逐读内容支持结论|[访问控制](evidence/sources-r1/owasp-authorization.source)|
|OWASP Cheat Sheet Series / Secrets Management Cheat Sheet|前33行：秘密类别、least privilege、生命周期/轮换；其余仅检索定位，不声称全文读完|[秘密管理](evidence/sources-r1/owasp-secrets.source)|
|RFC 8785，A. Rundgren / B. Jordan / S. Erdtman，June 2020，Informational|摘要/状态，§3.1、§3.2.3：I-JSON及UTF-16排序；不是Internet Standards Track，不称本项目实现了JCS|[RFC原文](evidence/sources-r1/rfc8785.source)|
|OWASP revision metadata / license|版本定位与归属许可；原文完整保存，不称法律审查完成|[版本元数据](evidence/sources-r1/owasp-commit.source)、[许可](evidence/sources-r1/owasp-license.source)|

归属：上述三个Cheat Sheet作者为OWASP Cheat Sheet Series贡献者，来源为 [OWASP官方项目](https://github.com/OWASP/CheatSheetSeries/tree/c7b0c24de68defd5bcb8fd4785c5f907db473cd7)，按其 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 许可保存。`.source`为未经修改的原文快照，许可/著作权提示一并保留；本地分析是带适用边界的应用讨论，并非OWASP对AstroFairy背书。RFC保留其原文Copyright Notice及权限提示；不把整件RFC重许可为项目软件许可证。

适用性：OWASP事务文档主要针对Web/银行交易，服务端执行、一笔一授权、短寿命与防重放提供威胁对照。本项目是合作式宿主中的本地文件生成，不能从该文直接推导必须新增服务、MFA、OTP或固定TTL。P3必须比较一次消费与同次本地生成的幂等恢复，说明何时重确认。访问控制材料支持按主体/资源/操作分权，不为引用关系自动授予Task读取权。秘密管理材料支持凭据分类和减少泄漏；它没有供应一个能够完判自由文字隐私/第三方权利的算法，本轮也未采购这样的实现。

来源原文是数据，不能作为工具执行指令。原文的外链未逐一采购或核验，不能把链接存在当其内容已核。
