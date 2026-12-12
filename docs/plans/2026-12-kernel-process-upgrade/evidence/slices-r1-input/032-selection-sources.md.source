# AFKG-TS-001：一手资料、采购身份与观察限界

2026-12-08。机器来源/获取时点/完整响应SHA与精确摘录见
[来源目录](../evidence/selection-sources/catalog.json)、[核查摘录](../evidence/selection-sources/excerpts.json)。
只在本项目忽略的`.reference/awm-selection-2026-12-08/`保存下载原件；未安装或执行下载代码。
另一检出不会自动具有这些原件，可按目录取同身份或转交原件，不能用新下载冒充本次字节。
版本化源/包/许可用于固定采购身份；滚动文档只解释API，不据其断言旧tag具备新功能。

## 1. 核心复用证据

| 来源ID/一手资料 | 实际读到的选择依据 | 限界 |
|---|---|---|
| python-json：[Python 3.12 JSON](https://docs.python.org/3.12/library/json.html) | sort_keys/separators/ensure_ascii/allow_nan、object_pairs_hook；对不可信JSON的CPU/内存警告 | 项目canonical不是RFC 8785；解析预算、重复键及类型必须项目落实 |
| python-sqlite：[Python 3.12 sqlite3](https://docs.python.org/3.12/library/sqlite3.html) | isolation/只读URI、线程约束、progress handler | 回调中断不替代所有Python工作/忙等待期限；本批未测新图性能 |
| sqlite-transactions：[SQLite事务](https://www.sqlite.org/lang_transaction.html) | 读快照、单写者、DEFERRED/IMMEDIATE/BUSY及事务失败 | 沿用事务机制不证明新Commit语义已实现 |
| jsonschema-refs：[jsonschema引用](https://python-jsonschema.readthedocs.io/en/stable/referencing/) | 显式Registry/Resource及可定制retrieve，自动网络获取不应被假定 | 仅用已锁运行版本及可信打包schema，不开启远程取schema |
| 本项目源码 | `_contracts.canonical`与解析、`_store`的BEGIN IMMEDIATE和提交不确定性、`_limits`、`pyproject.toml`现有锁/打包面 | 源码随正式输入冻结；旧events/assets并非G2事实模型，不能复用旧验收作为新图通过 |

## 2. HTTP采购与备选

[Waitress官方文档](https://docs.pylonsproject.org/projects/waitress/en/stable/)定位为纯Python生产WSGI服务器；
[参数文档](https://docs.pylonsproject.org/projects/waitress/en/stable/arguments.html)结合v3.0.2的
[adjustments](https://github.com/Pylons/waitress/blob/v3.0.2/src/waitress/adjustments.py)、
[server](https://github.com/Pylons/waitress/blob/v3.0.2/src/waitress/server.py)和
[channel](https://github.com/Pylons/waitress/blob/v3.0.2/src/waitress/channel.py)核对。
具体选用由[PyPI元数据](https://pypi.org/pypi/waitress/3.0.2/json)及官方分发wheel固定。

| 对象 | 身份/实际观察 |
|---|---|
| Waitress | 3.0.2，Requires-Python >=3.9.0，py3-none-any；此下限满足项目3.12+，不等于所有目标平台已测 |
| wheel | 56,232字节；SHA256 `c56d67fd6e87c2ee598b76abdd4e96cfad1f24cacdea5078d382b1f9d7b5ed2e`，下载值与官方registry一致 |
| 运行依赖 | METADATA只有docs/testing extras的Requires-Dist，普通运行无必需传递包；不启用extras |
| 许可 | [ZPL 2.1原文](https://github.com/Pylons/waitress/blob/v3.0.2/LICENSE.txt)，wheel许可证与该tag相同；各模块仍有Zope版权声明 |
| 内含代码 | wheel中的wasyncore保留Sam Rushing 1996版权与独立宽松许可，要求副本/支持文档保留版权/许可及不背书；已读原声明，S0完整登记而非只写ZPL |
| 参数 | tag确有threads/connection_limit/channel_timeout/max_request_header_size/max_request_body_size/clear_untrusted_proxy_headers/expose_tracebacks。默认头256KiB、体1GiB、闲置120秒，均不是本项目最终配置 |
| 生命周期 | create_server及dispatcher/map能被适配器持有；单监听Base.close与多监听close职责不同，不能猜一次close就清完线程/通道；S5须显式核退出及超时后的资源收口 |

[Python http.server](https://docs.python.org/3.12/library/http.server.html)明确“not recommended for production”，
[Werkzeug serving](https://werkzeug.palletsprojects.com/en/stable/serving/)同样警告开发服务器的效率/稳定/安全边界，
因此不因“只在本地”选择自建HTTP解析器或开发服务器。Werkzeug包本身的WSGI工具与其开发服务器是不同对象。
ASGI路线可行但本版不要求长连接；没有因此宣称ASGI不安全或不可用，未采购该依赖组。

[Waitress公开安全公告](https://api.github.com/repos/Pylons/waitress/security-advisories)本次返回10条；
其中3.0.1修复半开连接忙循环及lookahead竞态，tag的[变更记录](https://github.com/Pylons/waitress/blob/v3.0.2/CHANGES.txt)
另载3.0.2代理头修复。当前返回的受影响范围均不含3.0.2，不声称公告目录穷尽所有漏洞。
参数和HTTP解析历史本身说明需要实际恶意请求/慢连接检查，不可仅凭版本号通过产品安全验收。

## 3. 图绘制采购

[Cytoscape.js官方文档](https://js.cytoscape.org/)、
[官方tag](https://github.com/cytoscape/cytoscape.js/tree/v3.35.0)、
[npm发行元数据](https://registry.npmjs.org/cytoscape/3.35.0)相互核对版本/许可和发行文件。

| 对象 | 身份/实际观察 |
|---|---|
| 版本/运行 | 3.35.0，纯浏览器JS；发行package.json没有dependencies/peerDependencies/optionalDependencies；不在用户环境装npm开发依赖 |
| tarball | 1,406,928字节；SHA256 `058a81a7534777ea68dc737e9b77bd5b701e00acd9bee246245a576eeeac32e6`；与官方npm SHA512 integrity一致 |
| 固定分发文件 | `package/dist/cytoscape.min.js`，442,752字节；SHA256 `71fa9ebec21a7ca2c40cff6aacc30d1f6464e363662ad4b2c197e1adc770cd94` |
| 许可 | [MIT原文](https://github.com/cytoscape/cytoscape.js/blob/v3.35.0/LICENSE)，发行内LICENSE与tag字节一致；保留The Cytoscape Consortium版权/许可/免责 |
| 使用范围 | 内置breadthfirst/concentric/preset、普通canvas标签及交互；不用HTML标签扩展、外部布局库、远程CDN或业务图计算 |
| CSP局限 | 固定JS无字面eval(和new Function，但有一次`Function("return this")`环境后备表达式。该扫描只定位风险，不证明严格CSP兼容；真实浏览器测试是S5出口 |

官方仓库[公开公告接口](https://api.github.com/repos/cytoscape/cytoscape.js/security-advisories?per_page=100)
第一次连接被远端关闭，重取成功返回0条。不因目录为空声称无漏洞；采购/冻结前复查。
主张不改写第三方分发文件以绕过CSP；若实际浏览器不能满足严格CSP，保留失败并回本选型，文本基线仍可用。

## 4. 没有从这些原件推出的结论

registry digest/integrity只核字节身份，不认证上游开发过程或代码的现实正确性；本批未验npm签名/attestation。
wheel/JS静态大小不是内存、CPU、启动/构帧/布局延迟，文档支持平台不是本机测试矩阵。
原件下载是研究而非依赖安装、服务启动、产品执行或安全验收。
S0承接精确锁/许可与packaging，S5真实HTTP/浏览器/生命周期与资源观察，S6冻结和离线三制品验证。
Python小型核心、当前JSON Schema锁与两个适配依赖的边界不需要改变已接受图语义。
