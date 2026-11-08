# 为什么选择这 20 个对象

项目目标：让同一个可检查的修复任务经过不同的 agent 控制机制，观察、解释并验证执行差异。每个对象有 Python 与 TypeScript 两个独立控制流实现，共 40 份。CC、pi、OpenCode 是用户指定的固定对象，其余名额优先补充机制。

## 筛选门槛

1. 必须指定运行层和函数；一个品牌名、API 包装器或提示词集合不足以成为对象。
2. 必须有可追溯的一手证据。19 项固定公开源码提交；CC 是明确标注的公开文档行为参考例外。
3. 必须能通过受控输入观察至少一种有意义的状态转换，并写出独立的期望值。
4. 必须能从产品界面、模型供应商和部署环境中提取一个可运行的研究切片。
5. 必须说明复现边界。这里不把教学切片称为完整产品移植。

## 排序权重

这些权重用于选择组合，不是未经测量的框架排行榜。

| 指标 | 权重 | 具体判断 |
|---|---:|---|
| 对已有集合的机制增量 | 30% | 新增对象是否补充动作表示、调度、状态、恢复或终止方式？ |
| 源码和证据清晰度 | 20% | 能否固定提交、定位控制判断、追溯测试？ |
| mock 可验证性 | 15% | 能否替换模型并控制工具完成、错误、输入与暂停？ |
| 核心可提取性 | 15% | 能否在不重建整个产品的情况下保留选定机制？ |
| 双语言可表达性 | 10% | Python/TS 能否以相同契约表达，且各自使用自然的异步方式？ |
| 用户和读者相关性 | 5% | 是否帮助理解真实编码 agent 或常见 agent 框架？ |
| 版本与维护状态 | 5% | 是否能明确区分当前机制、迁移路径与历史参考？ |

## 组合覆盖

- **单 agent 运行边界：** pi、CC、OpenCode、Codex、Gemini CLI。
- **动作与环境：** Aider、mini-swe-agent、smolagents CodeAgent。
- **验证与恢复：** Pydantic AI、OpenHands、OpenAI Agents SDK。
- **日志、记忆和递归上下文：** DeepSeek Harness、Letta Code、RLM。
- **图、事件与工作流：** LangChain/LangGraph、LlamaIndex Workflows、Google ADK Workflow、Mastra。
- **多 agent 协议和角色：** AG2 Network、MetaGPT。

分组有重叠；20 个对象不等于 20 种互斥算法。后加入的对象应解释它带来了哪些已选对象未充分呈现的实验。

## 选取的运行层

- LangChain `create_agent` 使用 LangGraph；计作同一对标项。没有另把 DeepAgents 算作独立底层循环。
- ADK 使用当前 Workflow 调度器；旧 LoopAgent 已弃用，保留在源码审计说明中。
- AG2 使用当前 Network/Hub/channel；没有混用迁移到 ag2-classic 的经典 GroupChat。
- Letta 使用当前 letta-code 的上下文投影与轮后反思。单次 ProviderTurnExecutor 不等于完整循环。
- RLM 是递归推理执行方式，纳入执行机制研究；不把它描述为通用编码产品。
- MetaGPT 保留为历史 SOP 实现：审计时 HEAD 最后提交为 2026-01-21。Aider 同样提供成熟编辑反馈机制，不以近期发布频率作为唯一入选条件。

所有版本信息见源码锁定清单；每项实际实现范围见 [implemented-scopes.md](implemented-scopes.md)。
