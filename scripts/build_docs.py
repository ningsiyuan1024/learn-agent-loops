"""Build navigable source/implementation/case maps from audited metadata."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCOPES = {
    "pi": ("内外层循环、动态 steering/follow-up 队列、并行工具完成与消息保存顺序、截断、结束边界、顺序覆盖和边界取消", "finish_turn 是可观察的教学边界与结束配置，不是上游完整 callback/hook 系统；未实现 token 流、动态工具声明、完整 Agent 类与在途网络 abort。"),
    "claude_code": ("公开文档指导的模型/工具/结果循环、allow/deny/ask 权限边界、教学 stop gate 与边界取消", "仅行为参考。stop gate 是明确的教学策略；不声称是原版内部实现。未执行原生 Claude Code 对照，不含未公开或泄露源码。"),
    "opencode": ("Completed/Retry/Compacted/OutputLimit 的选定结果分支、模型失败重试、简化溢出恢复、工具结果与事件记录", "事件和 checkpoint 摘要仅在内存；未实现 Effect、Location、原生 durable store、完整流式重叠执行或全部 outcome 分支。"),
    "codex": ("活动轮次、工具后继续、pending input 阻止自然结束、显式完成/取消、可选并行工具", "归一化 pending input 不包含 Rust mailbox 的完整因果语义；没有 stop-hook 调度、Responses 协议、进程/权限环境。"),
    "gemini_cli": ("相同调用重复检测、首次检测的一次恢复、再次检测结束、AfterAgent 阻止停止", "使用可配置 exact-call 连续重复计数；生产检测器含文本/循环/模型辅助等更多策略，恢复提示也为教学格式。"),
    "aider": ("唯一文本编辑应用、失败反馈的有界反思、可选自动检查、成功后停止、直接编辑前取消", "仅 literal replacement，没有完整 edit parser、模糊匹配、仓库地图、git 提交或 provider 集成。通用 calls 只是受控环境适配。"),
    "mini_swe_agent": ("query→归一化环境动作→观察、格式错误连续预算、查询前步数限制、显式退出", "fixture calls 对应模型适配器的 actions；stop=exit 映射退出观察，是本地适配约定。没有实际 shell/container、原生解析器、成本或墙钟预算。"),
    "openhands": ("未匹配动作优先恢复、审批暂停/拒绝、finish 截断后续动作、动作/观察配对", "恢复测试序列化本仓库动作与消息；没有远端 conversation event tree、critic、condensation 或安全分析器有效性证明。"),
    "deepseek_harness": ("追加式消息日志投影、每步输入与自然轮次后的输入、记录 turn.end", "内存 journal 只覆盖选定消息/结束记录；未实现 Cordis、原生 assistant attempts、dense stream、失败恢复或完整事件存储。"),
    "smolagents": ("真实执行可信代码动作、跨步骤变量、工具观察、执行错误反馈、显式 final_answer", "执行器是注入的 fixture 适配器；未移植完整 Python interpreter、隔离环境或周期规划。达到上限返回 turn_limit，上游可生成 fallback answer。"),
    "pydantic_ai": ("最终输出校验、run-wide 输出重试、各工具重试预算和成功重置", "只验证 {answer:number} 小契约；没有 Pydantic 的完整类型、coercion、union、流式验证或 provider fallback。"),
    "openai_agents": ("当前 agent handoff、工具执行、审批中断、序列化快照恢复未完成调用", "只兼容本仓库 RunState 数据格式；不兼容 SDK 原生序列化、托管工具/MCP 审批、完整 guardrails 或 tracing。"),
    "letta": ("已提交记忆快照投影、追加 transcript 后按 step-count/compaction-event 触发注入的反思 worker", "用内存字典模拟 committed MemFS；没有 git/Cloud 同步、实际反思模型或真实自我学习。ProviderTurnExecutor 是单次适配器，未误作整轮循环。"),
    "rlm": ("REPL context、真实父子模型调用栈、子环境隔离、深度边界退化普通调用、answer.ready 终止", "代码执行只接可信 fixture；未实现完整沙箱/环境。迭代耗尽返回 turn_limit，上游还会请求 fallback answer。原始长上下文不直接塞入根模型消息。"),
    "google_adk": ("当前 Workflow 的 ready-node/FIRST_COMPLETED 调度、显式/default 路由、分叉/汇合、循环 join 静态前缀", "限单模型节点与本仓库节点类型，多个模型节点会明确拒绝；没有完整 replay barrier、跨进程恢复或所有 ADK 节点 API。未选择已弃用 LoopAgent。"),
    "ag2": ("当前 Network channel 的 substantive envelope、context-only 更新、包内上下文先更新后路由、发言者校验、finish 优先", "简化的扁平 set 映射，无完整删除/嵌套更新协议；没有 Hub 传输、认证、WAL 存储与 ack 超时。未混用 Classic GroupChat。"),
    "metagpt": ("历史 SOP 的 cause 订阅、每角色消息去重、无消息时 idle、动作后环境发布", "确定性顺序 SOP，未实现并发角色执行、完整 model-driven think/plan 模式或软件公司产品。参考提交最后更新 2026-01-21。"),
    "langgraph": ("LangChain model/tools/END 图、全部工具 direct 才直接结束、next-node 检查点与恢复", "只实现三节点教学图；没有 Pregel reducer、完整 pending-write replay、任意图、原生 checkpointer 或 exactly-once 外部副作用。"),
    "llamaindex": ("事件分发、工具 fan-out、按预期数量 fan-in、任一成功 direct 结果结束、上限时清理任务", "内存事件队列，未实现完整 Workflows runtime、异步流中的每个中间事件、存储/部署或多 agent 交接。"),
    "mastra": ("model/tools/mapping/background/signals/complete/goal 阶段、外层继续判断、tripwire 优先、阶段游标恢复", "background/mapping 是明确的阶段观察点；快照仅为教学内存/JSON 状态，不提供数据库持久化、崩溃恢复或原生 durable engine 兼容。"),
}


def main():
    a = json.loads((ROOT / "docs/sources-coding.json").read_text(encoding="utf-8"))["entries"]
    b = json.loads((ROOT / "docs/sources-frameworks.json").read_text(encoding="utf-8"))["targets"]
    entries = {e["id"]: e for e in a + b}
    cases = json.loads((ROOT / "fixtures/scenarios.json").read_text(encoding="utf-8"))
    report = json.loads((ROOT / "reports/verification.json").read_text(encoding="utf-8"))
    counts = Counter(c["id"] for c in cases)
    loops_dir = ROOT / "docs/loops"
    loops_dir.mkdir(exist_ok=True)
    overview = ["# 当前复现草稿范围", "", "原版一致性是首要验收条件。以下仅描述已有教学草稿，不能当作与原版一致的证明。pi 原生探针已发现差异；其他对象尚未执行原生差分。见 [native-fidelity.md](native-fidelity.md)。", "", "源码审计中的 mechanisms / proposed_mock_cases 是阅读发现和候选验证项，并不自动成为已实现清单。", "", "19 项固定源码提交；CC 为公开文档行为参考。40 份实现共享 IO doubles 与数据契约，各自拥有调度/继续/停止代码。", ""]
    table = ["| 对标对象 | 本次研究机制 | 实现与逐项对照 | 场景/语言 |", "|---|---|---|---:|"]
    for ident, (implemented, excluded) in SCOPES.items():
        e = entries[ident]
        local_cases = [c for c in cases if c["id"] == ident]
        source_links = "\n".join(f"- [{f['path']}]({f['url']})" for f in e["files"])
        content = f"# {e['name']}\n\n[Python](../../python/loop_lab/{ident}.py) · [TypeScript](../../typescript/{ident}.ts) · [场景数据](../../fixtures/scenarios.json)\n\n## 源码依据\n\n固定提交：`{e['commit'] or '无：公开文档行为参考'}`\n\n{source_links}\n\n## 当前实现\n\n{implemented}。\n\n## 省略与改写\n\n{excluded}\n\n## 本地验证\n\n"
        for case in local_cases:
            content += f"- `{case['name']}`：期望 `{case['expect']['reason']}`；详见 fixture 的 expect。\n"
        content += f"\n```sh\npython run.py {ident} --case repair\nnode typescript/cli.ts {ident} --case repair\n```\n\n调度/恢复等额外回归见 [Python](../../tests/test_python.py) / [TS](../../tests/typescript.test.ts)。测试结果见 [verification.json](../../reports/verification.json)。\n\n仅验证以上教学契约；未执行原生上游套件或真实模型对照。\n"
        (loops_dir / f"{ident}.md").write_text(content, encoding="utf-8")
        overview += [f"## {e['name']}", "", f"**实现：** {implemented}。", "", f"**边界：** {excluded}", "", f"[源码、双语言实现与测试入口](loops/{ident}.md)", ""]
        table.append(f"| {e['name']} | {implemented} | [逐项对照](docs/loops/{ident}.md) | {counts[ident]} |")
    (ROOT / "docs/implemented-scopes.md").write_text("\n".join(overview), encoding="utf-8")
    readme = f"""# Learn Agent Loops / Agent Loop 学习与复现

**第一优先级是与固定版本原框架一致。当前40份Python/TS实现是待校准的复现草稿，尚无对象通过完整原生一致性验收。**

[![Native fidelity](https://github.com/ningsiyuan1024/learn-agent-loops/actions/workflows/native-fidelity.yml/badge.svg)](https://github.com/ningsiyuan1024/learn-agent-loops/actions/workflows/native-fidelity.yml)
[![Teaching regression](https://github.com/ningsiyuan1024/learn-agent-loops/actions/workflows/verify.yml/badge.svg)](https://github.com/ningsiyuan1024/learn-agent-loops/actions/workflows/verify.yml)

pi已实际运行未经修改的原版Agent与loop，6 组受控探针的逐项结果见报告。[原版优先的验证设计](docs/native-fidelity.md) · [原始记录与差异](reports/fidelity-pi-probe.json)。native门禁当前应失败，教学回归的绿灯不能覆盖它。

19 个对象有固定源码 commit 与 Git blob hash；Claude Code 单独标为官方文档指导的行为参考。原版对照将分别比较原框架→Python、原框架→TS；双语言彼此一致只作为辅助信号。

## 当前维护顺序

学习笔记由作者撰写。助手可在 [artifacts/](artifacts/) 中补充可独立使用的学习产物，按具体问题选择形式，例如逐步回放、可操作的实验或框架对照表。

Pi → DeepSeek Harness → Claude Code（Stanford CS146S 课堂完成版）→ Codex → 上游 Hermes → OpenHands Software Agent SDK。Pi 首个读文件场景为 `read_hello`。Stanford 课程基线和 Hermes 待接入；既有 Claude Code 草稿仍按公开文档建模。

## 仓库演进

| 里程碑 | 可以核对的变化 |
| --- | --- |
| [双语言草稿](https://github.com/ningsiyuan1024/learn-agent-loops/commit/b8a401c) | 用共享场景运行 20 个对象。 |
| [引入原版对照](https://github.com/ningsiyuan1024/learn-agent-loops/commit/e7a1080) | Pi 探针记录了原版与草稿在队列、继续和截断上的分叉。 |
| [修正继续条件](https://github.com/ningsiyuan1024/learn-agent-loops/commit/29c95eb) | 两份实现从提前停止改为再次请求模型，并检查请求中保留了第一条回复。 |
| [交互式回放与路线图](https://github.com/ningsiyuan1024/learn-agent-loops/commit/22f02ec) | 可下载 HTML 在浏览器中查看读文件轨迹和 L4 验收范围。 |

[查看完整提交历史](https://github.com/ningsiyuan1024/learn-agent-loops/commits/main/)

## 阅读路线

- **第一次访问**：先运行下面的 `pi --case repair`，观察一次模型—工具—反馈循环。
- **研究机制**：从 [20 个对象](#20-个对象) 进入逐项对照，再查看固定源码与场景。
- **判断可信范围**：先读 [原版一致性设计](docs/native-fidelity.md)，再看 [pi 原始差异报告](reports/fidelity-pi-probe.json)。
- **贡献修复**：同时提交上游固定版本、最小失败场景、预期轨迹和回归结果。修正原版差异时保留失败证据，不通过放宽预期让门禁变绿。

这是一个可运行的机制研究实验室。教学回归、原版一致性与真实模型任务是三种不同的验证，本页分别报告。

## 先运行

需要 Python 3.11+、Node.js 24+。运行示例无需安装第三方运行时包、配置 API key 或连接模型服务。

```sh
git clone https://github.com/ningsiyuan1024/learn-agent-loops.git
cd learn-agent-loops
python run.py pi --case repair
node typescript/cli.ts pi --case repair

# 所有对象处理同一个修复目标
python run.py --all --case repair

# 查看每个对象的实验
python run.py --list
```

终端显示模型请求、工具开始/完成、队列输入和停止原因。`--json` 输出完整消息历史、请求快照、事件、副作用与结果。

修复目标是把内存项目 calculator.json 的 subtract 改成 add，然后检查 2+3=5。模型按剧本回答，因此该任务验证 loop 的执行路径与工具检查，不表示模型自主推理能力。Aider 通过编辑加自动检查完成；CodeAgent/RLM 通过真实 fixture 代码动作完成，其他对象保留各自调度方式。

## 一眼看到行为差异

```sh
python run.py pi --case queues
node typescript/cli.ts gemini_cli --case first_detection_recovers_once
node typescript/cli.ts langgraph --case mixed_direct_continues
node typescript/cli.ts llamaindex --case mixed_direct_stops
```

最后两个实验输入相同的 direct/非 direct 混合工具批次：LangChain 教学版继续请求模型，LlamaIndex 教学版在收齐工具结果后直接结束。两个结论分别对照固定源码，并有独立预期；不是拿两个实现相等作为唯一标准。

## 原版一致性验证

```sh
npm ci --prefix fidelity --ignore-scripts
python fidelity/bootstrap.py
python fidelity/compare_pi.py
python fidelity/compare_pi.py --strict
```

首次取依赖/源码需要联网；模型IO为本地剧本，执行前阻止模型网络请求。bootstrap和native runner逐份校验原始源码Git blob。严格模式当前返回失败，报告不同与尚未观察的必需维度。[验证设计与20项原生接入表](docs/native-fidelity.md)。

## 保留的教学回归

```sh
python scripts/verify.py

# 可选：安装固定开发工具，同时检查严格 TS 类型
npm ci --ignore-scripts
python scripts/verify.py
```

已记录的本地结果：**{report['shared_cases']} 个显式场景 × 2 种语言 = {report['language_case_runs']} 次场景执行；{report['full_trace_parity_cases']} 次完整轨迹对照；{report['python_regressions']} 个 Python + {report['typescript_regressions']} 个 TS 并发/取消/恢复回归测试；{report['oracle_negative_checks']} 个失败结果负向检查；严格 TS 类型检查通过。**

教学回归清单：[verification.json](reports/verification.json)；完整修复轨迹：[repair-traces.json](reports/repair-traces.json)。这些验证在 Windows 和 Ubuntu 运行。pi之外尚未执行原生差分；原版离线套件和真实模型任务均未执行。当前教学契约中与原版相反的预期不作为native判据。

## 20 个对象

""" + "\n".join(table) + """

## 怎样选，怎样读

- [选择指标与组合覆盖](docs/selection.md)：机制增量、源码证据、mock 可验证性、提取难度、双语言表达、读者相关性与版本状态。
- [实际实现和省略项](docs/implemented-scopes.md)：每一项具体承诺什么。
- [验证方法与证明边界](docs/testing.md)：显式预期、双语言轨迹、异步 gate、审批/检查点恢复。
- [原版优先的验收标准](docs/native-fidelity.md)：原版作为裁判、完整观察、适配器资格、生成式差分、变异测试与发布门禁。
- [编码 agent 源码锁定](docs/sources-coding.json) / [框架源码锁定](docs/sources-frameworks.json)：19 项完整 commit、源码 blob、上游测试与文档行为例外。
- [编码 agent 源码说明](docs/coding-source-notes.md) / [框架源码说明](docs/framework-source-notes.md)：当前实现与历史版本、迁移和范围陷阱。
- [编码审查](docs/review-coding.json) / [框架审查](docs/review-frameworks.json)：独立复查发现、修复与边界。

pi 测试参考包括：工具完成事件与历史顺序不同、批次结束后注入 steering、截断调用不执行、finishTurn 边界、硬退出和队列保留。源测试位置与本地对应项见 [测试说明](docs/testing.md#参考-pi-的无模型验证)。

20 个对象位于不同运行层，共享部分技术谱系；本仓库用同一任务和实验观察它们，不将其包装为 20 种互斥算法或框架性能排行榜。MetaGPT 是标明日期的历史 SOP 参考；ADK 对标当前 Workflow，AG2 对标当前 Network，Letta 使用迁移后的 letta-code。

## 项目结构

```text
python/loop_lab/       20 个 Python 控制流 + 共用 IO doubles
typescript/           20 个 TS 控制流 + 共用 IO doubles + CLI
fixtures/             带独立 expect 的确定性输入
tests/                gate、取消、恢复、独立结果检查
docs/loops/           每个对象的源码 → 实现 → 场景入口
docs/sources-*.json    固定上游提交和 blob 证据
reports/              本次验证清单与可读轨迹
```

## 许可与来源

本仓库独立编写的代码采用 MIT，见 [LICENSE](LICENSE)。对标项目保留各自的许可证；源码仅用于阅读和定位，仓库不发布本地检查缓存，也不含 Claude Code 私有或泄露源码。上游链接、版本和许可证记录在源码锁定清单。
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("Built README, implementation scopes, and 20 source-to-test guides")


if __name__ == "__main__":
    main()
