# 设计工作证据

本目录保留P2取证、P3自查与P4检验，阶段范围分别说明。调查结论见[供料工作件](../research.md)，
官方资料解释见[权威资料核对](../references.md)，P3候选见[内核结构](../architecture.md)，
P4范围/发现/回边见[首轮报告](../p4-review.md)，修订后的检验见[重验报告](../p4-recheck.md)。
P4出口已获维护者批准，当前P5候选见[定稿入口](../README.md)；旧回执中的待裁定状态保留为当时事实。

| 文件 | 身份与范围 |
|---|---|
| p5-final-input/manifest.json及.source | 最终候选的设计/ADR及相关输入字节；不含清单自身，不随最终裁定改写 |
| p5-verification.json | P5输入、原证据及源身份、当前文档/笔记机械检查；非新版产品验收，P5门待用户 |
| observations.json | 基准、实际读取的源码/锁/JSON 字节清单、四项探针观察值、定向测试选择器和日志摘要；不含真实业务数据 |
| focused-tests.log | 本批11项现有回归的原始 stdout/stderr 合并输出；退出码0，未证明新功能已存在 |
| references.json | 12份官方原件的 URL、取得时间、实际字节身份与本机原件位置；未把网络取件当全文解释 |
| verification.json | 执行者对来源字节、日志与需求/场景集合的机械自查，明确不代表独立核验 |
| p3-structure-check.json | P3候选文档字节、15项需求映射与8项不变量标识、产品源码未变的自查；未执行P4或新功能测试 |
| p4-input/manifest.json及.source | 进入P4时7件原候选的字节身份，供逐项反例回查；不是当前指导文件 |
| p4-model.json | 25项演算及960组合状态/20,160必要准入判断/64个偏好条件；不import产品，不是产品通过 |
| p4-model-mutations.json | 故意削弱8种模型条件，均被场景预期检出；不是独立复核或产品mutation testing |
| p4-model-before-oracle.json / .py.source | 早期预期检查不够独立的模型最后一版，保留后改成场景轴预期表重验 |
| p4-model-typecheck-attempt-1.json | 模型局部变量名复用导致的mypy失败；改名后重跑模型、变异及类型检查，未使用ignore |
| p4-replay-attempt-1.json | 夹具误用Store上下文管理器，测量前失败，未填造测量结果 |
| p4-replay-baseline.json | 修正夹具后当前运行时的100/1000/5000合成事件3次样本及源摘要；不代表新图性能 |
| p4-coverage.json | R01–R15到本轮场景、发现和实际核对范围的映射，未测范围不填成通过 |
| p4-recheck-input/manifest.json及.source | 获准合入后的5件主体/修订记录字节，不覆盖首轮7件冻结输入 |
| p4-recheck-model.json | 原模型复跑及新增34项跨规则演算，绑定两个程序与合入输入清单；非产品/独立验证 |
| p4-recheck-lint-attempt-1.json | 重验程序首轮样式失败及处理范围，修正后检查/重跑，不改产品配置 |
| p4-recheck-verification.json | 两轮输入、产品源/模型/报告身份和本轮机械检查；P4门仍待用户 |
| p4-verification.json | 冻结输入、原主体未改、源/模型摘要和发现清单的执行者机械核对，P4门明确未通过 |

源码/原始测试输出已在本目录保存。官方原件在忽略目录，本机之外可重新取得记录 URL 并校验 SHA256；
如果滚动页面变化，需传递原字节或明确重做资料核验。清单不假设另一个检出具有本机缓存。
源码清单不包含未捕获的解释器环境；同一源代码在其他平台的实际行为仍需分别验证。

## 核验与复现

先用 observations.json 的 source_inventory 对照实际文件，再按 unittest.selectors 选择定向回归。
在项目已准备的 Python 环境下，例如：

```sh
.venv/bin/python -B - <<'PY'
import hashlib
import json
from pathlib import Path
import subprocess
import sys

folder = Path('docs/optimization/2026-12-kernel-process-upgrade/evidence')
receipt = json.loads((folder / 'observations.json').read_text(encoding='utf-8'))
for item in receipt['source_inventory']:
    data = Path(item['path']).read_bytes()
    assert len(data) == item['bytes']
    assert hashlib.sha256(data).hexdigest() == item['sha256']
log = (folder / 'focused-tests.log').read_bytes()
assert hashlib.sha256(log).hexdigest() == receipt['unittest']['log_sha256']
result = subprocess.run([sys.executable, '-B', '-m', 'unittest', *receipt['unittest']['selectors'], '-v'], check=False)
raise SystemExit(result.returncode)
PY
```

以下为 O01–O04 的可复现探针，使用新的合成目录，不访问用户真实 home。
实际本批观察值以 observations.json 为准；下列说明不是另一份已执行回执。

```sh
.venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from astrofairy import Workshop
from astrofairy._contracts import schema

Path('.test-runs').mkdir(exist_ok=True)
with TemporaryDirectory(dir='.test-runs') as folder:
    with Workshop(Path(folder) / 'state') as workshop:
        task = workshop.start('Synthetic P2 confirmation probe', spec={'criteria': [
            {'id': 'goal', 'description': 'Synthetic usable response', 'checker': 'semantic', 'scope': 'collection'}
        ]})
        workshop.submit(task, {'op': 'ask', 'question': 'Review the proposed approach', 'recommendation': 'Proceed'})
        print('O01 next:', workshop.next(task)['action'])
        call = workshop.submit(task, {'op': 'request', 'purpose': 'Synthetic request while question is pending'})
        print('O01 admitted:', call['call'] in workshop.state(task).calls)
        print('O01 pending:', workshop.state(task).question is not None)
        other = workshop.start('Synthetic unsolicited answer probe')
        print('O02 before:', workshop.state(other).question, workshop.state(other).revision)
        workshop.submit(other, {'op': 'answer', 'text': 'Synthetic new user instruction'})
        print('O02 after:', workshop.state(other).revision, workshop.store.events(other)[-1]['payload'])
        print('O03 default events:', 'events' in workshop.inspect(task))
        print('O03 history asked:', any(event['kind'] == 'asked' for event in workshop.inspect(task, history=True)['events']))
        print('O04 commands:', sorted(schema()['commands']))
PY
```

本批没有进行模型下载、真实模型推理、原生宿主调用、动态窗口或长期学习评价。
文档链接/JSON/哈希检查只证明对应机械范围，不代替维护者核验资料解释和阶段裁定。
