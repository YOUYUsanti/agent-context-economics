# 已有工具怎么用，这份数据和公开结果怎么比？

## 先辨认自己用的是哪一层

**Antigravity**　[官方 MCP 文档](https://antigravity.google/docs/mcp/)说明默认按需读取外部工具的定义，仍会列出名称和目录。单个工具设置 `eager: true` 后会常驻。缓存文件写入失败也可能导致整个服务回退为常驻。可先检查已有覆盖项及缓存写入情况。不要把磁盘文件数当成本轮全部加载的工具数。

**Codex**　[0.179.0 常规工具路径](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/tools/spec_plan.rs#L199-L223)取决于[模型能力与策略](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/tools/spec_plan.rs#L1195-L1200)。请区分日常客户端、App Server 动态函数和 [Responses API 的工具搜索](https://developers.openai.com/api/docs/guides/tools-tool-search)。不要把 API 参数直接抄进桌面配置。[配置参考](https://developers.openai.com/codex/config-reference/)也列出了已退役的工具搜索开关。

**为什么需要单独的评测框架**　这版 [App Server](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/app-server/src/request_processors/thread_processor.rs#L1774-L1781) 给显式隔离绑定固定目录。[核心检查](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/thread_manager.rs#L687-L705)只接受独立函数，[延迟校验](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/app-server/src/request_processors/thread_processor.rs#L495-L499)又要求命名空间。选择两个相同的独立入口可以保留隔离，再由自己的应用决定何时给出哪组说明。原生功能的实际节省仍需单独测。

## 把数字放回各自的分母

| 资料 | 对照范围 | 报告了什么 | 对使用者的意义 |
|---|---|---|---|
| [本次 20 次会话](README.md) | 同一模型，24 个合成函数，5 种任务 | 全程总量少 47.84%，输入少 48.38%，均时多 1.35 秒 | 可直接核对发现、回传和等待的代价 |
| [OpenAI · MCP Atlas](https://openai.com/index/introducing-gpt-5-4/) | GPT-5.4，250 个任务，36 个 MCP 服务 | 全程 token 少 47%，准确率持平 | 分母最接近。模型、样本和实现不同，不能拿小数点差异排名 |
| [NeoXider · 开源 MCP Hub](https://github.com/NeoXider/neoxider-mcp-hub) · [逐题数据](https://raw.githubusercontent.com/NeoXider/neoxider-mcp-hub/main/bench/accuracy.json) | classic 和 hub 两种条件，28 道工具选择题 | 两边都是 27/28。但需调用题 22/22 → 21/22，无需调用题 5/6 → 6/6 | 总分相同也可能漏查。项目所说的常驻说明缩减，与全程消耗分开看 |
| [Tool Recommendation for Multi-Step Agents，预印本 §4](https://arxiv.org/html/2610.23707v1#S4.SS2) | Codex 327 对，30 个工作流 | 输入合计少 17.2%。14 个小目录短查任务的输入中位数反增 22% | 频繁检索会吃掉节省。与本例跨组收益变小同向，未测出共同临界点 |
| [本仓前作](https://github.com/YOUYUsanti/agent-context-economics/tree/tool-context-v1/experiments/tool-context) | Antigravity 18 对纯文本，禁止调用 | 默认与极简环境的全程用量相差 42.38% | 工具、指令、继承一起变化，不能只归因于按需加载 |

## 附带的两个可选入口

- [lean-text.md](extras/lean-text.md) 只适合直接提供文本的工作。复制到独立空工作区的 `.agents/agents/` 后，按[官方自定义代理说明](https://antigravity.google/docs/subagents/)选择 `lean-text`。它会去掉默认组件与继承内容，不能当沙箱。需要查档时切回正常代理。移除该工作区里的副本即可撤销。
- [profiles.py](extras/profiles.py) 供自建 Codex App Server 客户端在常规模式中处理已授权的命名空间目录。用 `initial_tools(groups, eager=set())` 生成副本，可按需传入常用的 (组名, 函数名) 集合。它不改桌面端，不负责批准调用，不适用于上述固定隔离入口。两种示例均未自动安装或运行。

**建议**　保留原生按需机制，常用与低频工具分开看。高频串联任务先看时间和误调，再决定是否让少数高频函数常驻。这里没有验证任何一套混合配置最优。
