# 实际探针索引

- [r1原脚本](probes-r1/probes.py.source)、[r1回执](probes-r1/receipt.json)、[完整stdout](probes-r1/stdout.txt)、[stderr](probes-r1/stderr.txt)：exit1，4/5。X03建立文档但未建Graph Store，错误码实际source_unavailable，预期permission不符。r1原脚本在纠正前原样保存，存盘时点晚于r1执行，不伪称执行前已存快照；其他探针成功也保留在原输出中。
- [r2脚本](probes-r2/probes.py.source)、[r2回执](probes-r2/receipt.json)、[完整stdout](probes-r2/stdout.txt)、[stderr](probes-r2/stderr.txt)：仅补空Store夹具前提，exit0，5/5；未改产品或放宽拒绝期望。运行源码[当前同内容](probes.py.source)。r2回执包含实际执行前源码hash。

输入在脚本和stdout首JSON内，所有数据均合成；例示敏感标记非真实秘密，example.invalid未发请求。运行新建隔离目录，已存在拒覆写。两轮均同一候选解释器-B、初始化前ORT_DISABLE_TELEMETRY=1，无SDK/模型初始化，无浏览器/HTTP服务/业务home访问。当前输出是fixture文件，未外发。

回执给出argv/cwd/起止UTC/exit/stdout/stderr身份、产品源码前后SHA。只覆盖列出的顶层py和_process_model；若SOURCES路径不在列，不能由此回执声称它已检查，另有final boundary check。脚本设计范围：已有Codec/文档/GraphRead/Library原命令/atomic_write，不实现新披露策略，也不完整测分享、崩溃、TTL或真实人交互。其5/5不等同产品或阶段自验通过。
