# 第一优先级：与固定版本原框架一致

用户要求原版一致性优先。原先的92个教学场景、双语言一致和30个回归测试继续保留，但不作为原生一致性的发布依据。所有20项重新进入原版对照验收；没有运行原版不能标记通过。

## 判定关系

```text
             同一份场景、初始环境、受控模型和调度事件
                         │
       ┌─────────────────┼─────────────────┐
       ▼                 ▼                 ▼
 固定版本的真实原框架    Python复现         TypeScript复现
       │                 │                 │
       └──── 原始记录 ────┴──── 原始记录 ────┘
                         │
            按该框架的契约逐维度比较
                         │
         原版 vs Python；原版 vs TS
```

原版是参考执行器。Python/TS互相相等只是辅助信号。原版有不理想的行为，也应先如实复现；如果要改进，应另行命名或升级参考版本。

有限测试无法证明所有输入上的普遍等价。通过结论必须绑定：版本、依赖、入口、配置、公开行为范围、用例、调度和观察维度。这个范围应在运行前确定，不能为消除失败而临时删减原版行为。

## 1. 固定真实执行物

每项需要记录Git commit、源码blob、所用发行包的integrity/构建来源、依赖锁文件、解释器/平台、原生入口、配置和原生模块实际加载路径。

发行版本号相同不等于源码相同。使用源码时检查下载字节的Git blob哈希；使用发行物时另外锁定integrity并核实来源。源码、依赖或原版入口被修改即让本次结果失效。

当前pi试验直接加载4份未编辑的原版源码：agent.ts、agent-loop.ts、types.ts、stream-fn.ts。启动时逐份重算Git blob哈希；依赖由fidelity/package-lock.json单独锁定。没有把复现的队列或循环替换进原版。

## 2. mock模型边界，保留真实控制逻辑

可替换：模型传输、工具外部业务IO、时钟/随机数来源、外部服务。

必须保留：原版loop/Runner、原版消息转换和工具声明、参数验证、重试预算、工具调度、消息队列、hook判断、上下文策略、状态机及停止/恢复判断。

例如pi测试默认队列时应实例化真正Agent并调用steer/followUp；自己编写getSteeringMessages回调只能证明底层循环如何消费该回调。Aider替换completion可以，替换send_message会绕过大量待验证逻辑。LlamaIndex保留collect_events和finalize。ADK保留真实Workflow调度器。

模型double还应检查实际输入后再给出响应：消息角色、内容、工具定义和调用关联。额外请求、缺失请求、脚本耗尽或未消费的必须响应都应显式失败。原框架可能捕获模型异常，因此harness还要在引擎之外记录并传播场景协议违例，避免异常被吞后假通过。

## 3. 同一场景，独立执行环境

场景DSL包含初始消息/状态、原生配置、模型响应或流式分块、工具行为、gate、用户输入/取消、hook结果、故障、暂停/恢复步骤。

三侧在隔离进程使用同一环境快照，不能共享可变文件、记忆或计数器。独立进程的脚本语言不同可以，但逻辑事件和输入必须相同。记录实际命令、退出码、版本和文件哈希。

取消在逻辑边界发生，例如tool.start(a)后发abort。网络流、工具和队列都要通过原版支持的接口接受事件。禁止把原版不支持的语义塞进一个假stop字段再由适配器代为实现。

## 4. 比较完整的可观察契约

| 观察维度 | 必须保留 |
|---|---|
| 模型请求 | 每轮完整消息、角色、文本/内容块、工具声明/schema、模型配置、重试反馈、上下文顺序 |
| 工具 | 名称、原始/验证后参数、调用ID、实际执行、输出、错误正文、外部副作用 |
| 生命周期 | 关键事件、hook可见上下文和决策、continue/end/terminate、订阅器等待语义 |
| 状态 | 最终transcript、队列、活跃agent、图/阶段游标、memory/scratchpad、错误状态 |
| 终止 | 正常结束、失败、取消、预算、暂停的原生区分与类型 |
| 恢复 | 序列化内容、恢复位置、哪些模型/工具动作重复或不重复 |
| 并发 | 原版承诺的顺序和因果关系，取消传播，结束后是否仍有副作用 |

先保存原始记录，再生成比较视图。允许的规范化必须有路径白名单和理由：注入固定时钟优先；无法固定时，只处理框架生成的时间戳/耗时/自动ID。脚本指定ID不可重写。用户数据中叫timestamp的字段仍是数据，不能全局按字段名删除。

字段缺失、未知事件、无法映射的内容块均记为unsupported/incomplete，不能丢弃后当作一致。不同错误正文会改变下一次模型输入，不能合并成同一个ERROR。单文本字符串与单text块可作明示编码映射；多内容块、thinking、图片和schema需要保留完整语义。

## 5. 并发验证采用受控调度和因果偏序

优先使用gate指定A/B的完成先后，分别验证A→B、B→A及取消发生在每个关键边界。结果写入历史的顺序按原版契约精确比较。

对于原版真正不承诺顺序的独立完成事件，比较因果偏序：调用先于对应结果；依赖先于后继；需要fan-in时整批结果先于下一次请求。不能对整个trace排序来消除差异。

测试调度器属于harness，只释放外部IO的gate；不能接管原版内部队列、重试或路由。

## 6. 四层验证组合

1. **原版离线测试**：先在固定版本执行真正可运行的原版测试。保留原断言移植到复现适配器。注释掉的测试文件、只比较图拓扑的快照，都不等于原生执行通过。
2. **三方差分**：原版、Python、TS执行同一场景，逐维度比较。自写expect只是帮助定位故障，不能覆盖原版结果。
3. **生成式差分**：从原版状态/分支生成多轮、混合工具、畸形参数、各类stop、队列、取消、错误与恢复序列；固定seed，缩减成最小反例并提交。
4. **变异检验**：故意修改适配器和复现：丢一条结果、改停止原因、排序消息、忽略错误、错误重置预算、把all-direct改成any-direct、提前消费队列、恢复后重跑已完成动作。测试必须变红。

先做原版两次自对照来确认场景稳定，再做原版适配器资格测试。单纯篡改输出字典只验证比较器的一小部分，不能替代执行真实错误变体的变异检验。

覆盖报告按原版公开能力和关键决策分支建立：每个分支列出源码位置、原版测试、自定义差分用例、适配器是否覆盖，以及Python/TS结果。不能用场景总数代替能力覆盖；unsupported和未执行分支保留在分母中。

## 7. 验收状态与门禁

| 状态 | 含义 |
|---|---|
| not_run | 尚未运行原版 |
| blocked | 缺少可执行原版或受控入口，附具体原因 |
| different | 已观测到原版与复现差异 |
| partial_match | 仅已比较维度一致，仍有必需维度未观察 |
| matched_for_contract | 固定契约全部必需用例和维度通过，适配器资格与变异检查也通过 |

发布一致性版本要求：原版可执行、身份可复核、必需离线测试通过、两种复现都通过原版差分、必需维度无遗漏、生成式反例已清零、规定的变异被检测。not_run/blocked/partial均不算通过。

教学回归与native fidelity使用不同的CI和徽章。native门禁失败不能因教学回归通过而被覆盖。所有20项完成正式契约前，本仓库保持复现草稿状态。

当前落地的是严格比较命令及失败的CI信号；尚未修改GitHub分支保护或强制发布配置。称为正式一致性版本之前，应将完整native检查设为发布前置条件。

CC单列：如果缺少支持的受控模型入口，不能靠文档推断获得开源对象同等级的通过结论。可以固定官方可执行版本做黑盒行为对照；依然不能宣称内部源码一致。

## Pi 当前探针结果

从[分级实验](pi-levels.md)进入。下表采用 [66b7fa6 的原版记录](https://github.com/ningsiyuan1024/learn-agent-loops/blob/66b7fa6b94af997df565079ad3efa94a506d79a2/reports/fidelity-pi-probe.json)和本次双语言重放结果。报告的 `replay` 字段标明来源。独立的 [GitHub 原版实跑](https://github.com/ningsiyuan1024/learn-agent-loops/actions/runs/50718447521/job/156504911926) 得到相同的逐项判定。整体 `incomplete` 表示已比较的字段一致，仍有必需维度未覆盖。

<!-- pi-probes:start -->
Pi `6e2222a` · 8 个探针，0 个存在差异。整体状态为 `incomplete`。

| 探针 | 原版请求数 | Python 请求数 | TS 请求数 | Python 判定 | TS 判定 |
|---|---:|---:|---:|---|---|
| `read_hello` | 2 | 2 | 2 | partial_match | partial_match |
| `plain_answer` | 1 | 1 | 1 | partial_match | partial_match |
| `default_steering_admission` | 2 | 2 | 2 | partial_match | partial_match |
| `steering_explicit_one` | 2 | 2 | 2 | partial_match | partial_match |
| `steering_all` | 1 | 1 | 1 | partial_match | partial_match |
| `followup_all_mode` | 2 | 2 | 2 | partial_match | partial_match |
| `finish_turn_continue` | 2 | 2 | 2 | partial_match | partial_match |
| `truncated_tool_payload` | 2 | 2 | 2 | partial_match | partial_match |
<!-- pi-probes:end -->

读表时要看每次请求的输入。以下三例说明了请求次数能告诉我们什么。

- `read_hello` 的第二次请求都收到了 `hello from fixture`。这只能确认已比较的字段一致，完整工具声明和生命周期仍未覆盖，判定为 `partial_match`。
- `followup_all_mode` 的第一次请求都只有 `task`。修复 #2 后，三侧在第二次请求同时读到两条消息。之前两种复现要到第三次才读齐。
- `truncated_tool_payload` 在修复 #3 前后都是两次请求。修复后第二次请求包含参数可能被截断、补全后重新调用的说明。只检查次数会漏掉旧版仅返回 `TRUNCATED_ARGUMENTS` 的问题。

只有完整契约和变异检查均通过，才能标为 `matched_for_contract`。运行 `python scripts/check_pi_docs.py` 可离线核对[已提交的报告](../reports/fidelity-pi-probe.json)与上表。重新跑探针后，用 `--write` 更新表格和统计，再人工复核案例说明。

## Pi 首轮探针记录（历史）

[首轮报告 e7a1080](https://github.com/ningsiyuan1024/learn-agent-loops/blob/e7a10802149b38d8ae28ff632c4d7086a02deb98/reports/fidelity-pi-probe.json) 有 5 个探针，其中 4 个存在差异。此后 [29c95eb](https://github.com/ningsiyuan1024/learn-agent-loops/commit/29c95eb) 修复了 finishTurn 续跑，[#5](https://github.com/ningsiyuan1024/learn-agent-loops/pull/5) 修复了默认 steering 的消息入场时机。可用 [steering 逐轮练习](testing.md#pi-steering) 核对每次请求。

执行方式：真实原版Agent+runAgentLoop、同一个有限模型剧本、真实原版队列和schema校验，阻断外网。原版每个场景重复两次。源码每次运行前校验原始字节。

| 探针 | 原版 | 首轮 Python/TS 草稿 |
|---|---|---|
| 普通回答 | 选定投影一致 | 仅partial_match，不能完整认证 |
| 默认两条steering | 2次请求，逐条进入上下文 | 1次请求，两条同时进入 |
| follow-up模式all | 2次请求 | 3次请求，未遵守all配置 |
| finishTurn首次continue | 2次请求 | 1次请求 |
| 截断工具调用 | 完整错误说明进入模型上下文 | 简化为TRUNCATED_ARGUMENTS |

这份探针只比较请求次数、用户消息入场、工具效果与工具错误记录。完整system/tool声明、原生生命周期、hook上下文、完整队列和并发/abort仍未全量比较。因此普通回答也只记partial_match。严格模式明确返回失败；它不是通过认证的suite。

```sh
# 首次安装/取源码需要网络，执行模型不需要API或密钥
npm ci --prefix fidelity --ignore-scripts
python fidelity/bootstrap.py
python fidelity/compare_pi.py

# 真正的门禁：当前应失败，不能把0退出码的实验记录当作通过
python fidelity/compare_pi.py --strict
```

报告：[fidelity-pi-probe.json](../reports/fidelity-pi-probe.json)。历史反例保留在 Git 记录中。

20 项当前状态见 [native-fidelity-status.json](../reports/native-fidelity-status.json)。Pi 为 incomplete，其余为 not_run，完整契约通过数为 0。比较器和网络拦截自检只验证探针基础设施。

## 20项原生入口设计

以下是经源码核查的接入设计，不表示都已执行。目前仅 Pi 做过原生对照。

| 对象 | 保留的真实引擎 | 可注入的外部边界 |
|---|---|---|
| pi | Agent+runAgentLoop+原生队列 | streamFn、原生schema工具的业务execute |
| CC | 固定官方可执行程序 | 需验证是否有支持的受控模型/协议入口；暂列黑盒参考 |
| OpenCode | SessionStep/runner/Effect服务 | 假LLM流与工具的Effect Layer |
| Codex | Rust turn/input queue | 本地假Responses协议服务；仅允许该loopback地址 |
| Gemini CLI | GeminiClient、LoopDetectionService | 模型client/流、外部IO配置 |
| Aider | Coder及反思/编辑应用路径 | completion、工具/检查命令和IO |
| mini-swe | DefaultAgent | 原版DeterministicModel和FakeEnvironment |
| OpenHands | Agent+LocalConversation | completion和测试ToolExecutor |
| DeepSeek Harness | ReactLoopAgent+session+inbox | 上游mock-adapter式LlmAdapter |
| smolagents | CodeAgent+原版parser/executor | Model.generate与业务工具 |
| Pydantic AI | Agent+原版图/校验器/预算 | FunctionModel callback |
| OpenAI Agents SDK | Runner及原生RunState | 公开agents.testing.ScriptedModel |
| Letta | 真正conversation/headless loop | ProviderStreamAdapter和外部业务IO |
| RLM | RLM.completion+LocalREPL+子调用栈 | provider客户端completion边界 |
| ADK | Workflow+Graph+NodeRunner | 节点业务callable/FakeLlm |
| AG2 | Hub+channel+WorkflowAdapter+状态fold | 原生TestConfig、MemoryKnowledgeStore |
| MetaGPT | Role.run/react+Environment.run | llm.aask和业务Action；保留观察/选动作 |
| LangChain/LangGraph | create_agent生成的真实compiled graph | 有限BaseChatModel、真实tool/checkpointer |
| LlamaIndex | FunctionAgent/BaseWorkflowAgent+Workflows | MockFunctionCallingLLM、真实FunctionTool |
| Mastra | loop/Agent+原版loop-builder | MockLanguageModelV2、模型流、业务createTool |

优先接入：pi完整契约 → mini-swe/OpenAI SDK/Pydantic AI → LangChain与LlamaIndex → 其余引擎。选择顺序依据原版可执行性和最早能证伪的机制，20项范围保持不变。

## 新发现的源码反例，待原生执行确认

- RLM原版的rlm_query是递归回调；llm_query刻意是普通LM查询。当前草稿把llm_query绑定成递归，与原版测试描述相反。不能在适配器里偷偷改名消除差异。
- Pydantic的非strict整数schema可能接受字符串数字；手写number检查改变了原版验证与RetryFeedbackPart。
- LlamaIndex direct结果还涉及assistant消息、scratchpad和memory提交；只比较工具次数不足以验证这条路径。
- pi串行工具中途abort不要求为所有未启动调用合成CANCELLED结果；旧的配对测试是教学约定，不能移作原版判据。

这些目前属于源码发现，不与已经实际运行的pi探针混记。应逐项转化为原生执行反例。
