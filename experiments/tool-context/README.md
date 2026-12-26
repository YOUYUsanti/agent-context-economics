# 少给工具定义，模型会更聪明吗？

[English summary](#english-summary) · [逐题数据](pairs.csv) · [28 秒短片《还差 32 个》](https://github.com/YOUYUsanti/agent-context-economics/releases/download/tool-context-v1/ace-32-zh.mp4) · [下载离线棋局回放](https://github.com/YOUYUsanti/agent-context-economics/releases/download/tool-context-v1/replay.html) · [发布页](https://github.com/YOUYUsanti/agent-context-economics/releases/tag/tool-context-v1)

18 道题，同一个模型，各跑两次，一次默认，一次极简。**总用量省了 399,968 个 token。离 40 万，就差 32 个。**

最有意思的地方在第三张推箱子图。极简版比默认版少走了六步，但它第 35 步开始走了「上、右、下」。直接向右一步，就能到同样的格子。两边都通关，两边都绕了路。

[![短片三帧，省下的 token、第三图的绕路与两版成绩](preview.jpg)](https://github.com/YOUYUsanti/agent-context-economics/releases/tag/tool-context-v1)

## 01　先把两件事分开测

**Antigravity 实跑**比较两套静态配置。工具、默认说明、继承的定制内容一起变了。**Codex 离线实验**则固定同一批 24 个模拟工具，只改首轮披露方式。前者有答卷，后者只有请求结构。两个实验相互补充，不合并数字。

这批数据独立于仓库原有的 430 场编程会话。2026-12-26，Windows。固定客户端版本，实际使用量按本机记录汇总，不推算订阅费用。

| Antigravity CLI 1.6.4 | 题数 | 默认版总 token | 极简版总 token | 降幅 | 表现，默认 → 极简 |
|---|---:|---:|---:|---:|---|
| 短答 | 8 | 283,141 | 123,828 | 56.3% | 8/8 → 8/8 |
| 证明原题及变式 | 6 | 450,251 | 302,473 | 32.8% | 300/300 → 300/300 |
| 推箱子正式图 | 4 | 210,349 | 117,472 | 44.2% | 平均 99.705 → 99.947 |
| **合计** | **18** | **943,741** | **543,773** | **42.4%** | 按各题型分别评分 |

| 用量拆分 | 默认 | 极简 | 降幅 |
|---|---:|---:|---:|
| 输入 | 332,995 | 14,297 | 95.71% |
| 推理 | 568,009 | 486,814 | 14.29% |
| 可见答案 | 42,737 | 42,662 | 0.18% |
| 各次运行秒数之和 | 4,085.25 | 3,425.93 | 16.14% |

这 18 对里，极简版总量 18 次更低、推理量 17 次更低、用时 17 次更短。**第一张正式图是反例**。两版都拿到 12 推 38 步，极简版推理从 27,183 增加到 33,662，多了 23.8%。合计节省量中，约 80% 来自输入。总量按各题用量相加后计算降幅，长答案的权重更大。

### 怎么测的

- 同一模型 `gemini-4-neon-high`，`--effort high`，同题同文，新会话，不许用工具、程序、外部资料或其他代理。每题每组一次，实测单次生成，缓存读取为零。短答每次上限 6 分钟，证明和推箱子 12 分钟。部分并发，耗时是各次启动至返回的累加。没有把它当作模型的纯计算时间。
- 两个隔离工作区。默认代理保留本机规则与目录，极简代理使用 [lean-text.md](lean-text.md)。核对请求后分别有 18 项和 3 项工具声明。以推箱子各次记录为例，工具定义对应的序列化字段共 34,569 与 1,523 字节，系统文本 38,062 与 75 字节。**字节数只说明两部分都发生了变化**。默认环境依机器而异，不能把差额全部归给工具，也不能套到每次缓存命中后的对话。
- 短答的 27 个答案字段全部正确。证明原题各 75 分，配套变式各 25 分，按事先确定的检查点匿名评分，部分结论另作数值核验。这里公开逐题得分与用量，未附短答、证明原卷和原始对话，无法由此独立复判这两组答案。证明题与变式有关联，18 对不等于 18 组独立随机试验。
- 短答 S8 和证明变式 Qc 进行时，受监测配置文件有更新。S8 实际发出的上下文稳定。Qc 默认提示相对其余证明题有一行技能索引变化。工具定义在各组内一致。剔除两对后，余下 16 对总量仍少 41.64%。
- 推箱子先用 P1、P2 校准。四份答卷都最优，按预定规则换成进阶档新图 T1–T4，正式图整批冻结，逐图轮换先启动的配置。每张图两次启动相隔约两秒。借鉴[望月星逸的题型与评分说明](https://www.bilibili.com/video/BV1umShzLEaW/?t=958)，字符图、限时和效率公式均为本次自定。没有使用正式赛题。
- 进度占 90 分。起点最少需 P 推，有效路径中最好的可解局面还需 B 推，得 90 × (P − B) / P。非法步前或首次通关即停。设 S 为 P 推解中的最少步数，通关再得 5 × P / 实际推数 + 5 × min(1, S / 实际步数)。一推也算一步。结果是四图都达到总计 57 推，默认用 169 步、极简用 159 步，最短合计 157 步。两边每一推都使剩余距离减少一推，差距只出现在走位。下轮应先找到出现多推或未通关的难度，再换图复测。

### 复核数据

```sh
cd experiments/tool-context
python -B verify.py
```

使用 Python 3.10+ 标准库即可。脚本核对 [CSV](pairs.csv) 的输入、推理、可见答案、缓存和总量，重放[六张图和全部路线](puzzles.json)，再用逆向最少推数和正向字典序最短路交叉验证。无需账号或联网。不同最优走法同分。CSV 含 40 行，排除标记为 `calibration` 的 4 行后有 36 次运行。题号区分大小写。每行 `total=input+output`，`output=thinking+visible`。相加时勿重复计入推理。

## 02　Codex 只改披露方式，能省多少？

在 Codex CLI 0.179.0 的 App Server 中，给同一首轮请求加入 **4 个命名空间，每组 6 个模拟函数**。工具定义保持不变，只切换成员的 `deferLoading`。空组是未添加这 24 个工具的基线，保留原有内置能力。

| 加载形式 | 首轮出现的完整模拟工具说明 | 四组入口说明 | 相对空组新增的估算 token |
|---|---:|---:|---:|
| 全量 | 24 | 4 | 3,772 |
| 每组常驻一个查询，其余延迟 | 4 | 4 | 769 |
| 全部按组延迟 | 0 | 4 | 75 |
| 恢复全量 | 24 | 4 | 3,772 |

[原始计数](codex-offline.json) · [可复用的配置函数](profiles.py) · [本机回环实验](offline.py)

统计请求消息文字和紧凑序列化工具 JSON 的 `o200k_base` 估算值。基准约 10,250，加全量约 14,022，按组延迟约 10,325。后者使**这批新增工具的首轮开销**降低约 98%，完整估算首轮降低约 26%。绝对值会随路径和环境变化。回环端点收到请求后立即终止，无在线生成，未测延迟检索能否成功、额外轮次、任务质量或费用。

复跑需本机已有 Codex CLI、Python 和 tiktoken，首次使用分词器可能需要下载词表。将 `CODEX_EXE` 指向原生可执行文件，运行 `python -B offline.py`。只在临时目录启动独立 App Server，使用虚构工具。若版本不同，以实际请求为准。0.179.0 拒绝延迟加载未归组的动态函数。

## 03　优化入口的实际用法

- **Antigravity**　[官方 MCP 说明](https://antigravity.google/docs/mcp/)列明外部 MCP 工具默认延迟加载。先查是否主动设了 eager，再看内置工具和技能目录。纯文本任务可在单独的空工作区把本目录的 `lean-text.md` 复制到 `.agents/agents/`，用 `agy --no-server --agent lean-text --model gemini-4-neon-high --effort high`。此配置会移除默认组件与继承，不能当成安全沙箱。遇到要读文件、核资料或执行操作的任务，保留正常环境。[自定义代理字段](https://antigravity.google/docs/subagents/)。
- **Codex**　自建 App Server 客户端可对已授权且已分组的函数调用 `initial_tools(groups, eager={("catalog","catalog_lookup")})`，把返回值作为 `thread/start` 的 `dynamicTools`。保留原调用处理和审批。它不会配置桌面客户端或修改内置工具。Responses API 的[工具搜索](https://developers.openai.com/api/docs/guides/tools-tool-search)使用不同字段。不要把它直接抄进 TOML。[Codex 配置](https://learn.chatgpt.com/docs/config-file/config-reference)中的工具白名单会影响可用性。
- **检验遗漏**　对相同工具库分别测无需工具、必须用一个工具、必须跨组、名称近似和权限受限五类请求。先确认调用正确、未越权、最终任务成功，再比较全程输入、未缓存输入、推理、检索次数与延迟。缺工具时应明确报告能力缺口。避免用一次低首轮开销掩盖后续漏调或反复搜索。

### 已有公开对照

[OpenAI 的 MCP Atlas 对照](https://openai.com/index/introducing-gpt-5-4/)在 250 个任务、36 个 MCP 服务器上测到总 token 少 47%，准确率持平。[Anthropic 的工具搜索实测](https://www.anthropic.com/research/advanced-tool-use)在大型工具库上报告了选用工具的准确率提升。这些实验需要实际使用工具，和这里的纯文本条件不同。

[NeoXider 的开源逐题数据](https://raw.githubusercontent.com/NeoXider/neoxider-mcp-hub/main/bench/accuracy.json)提供了一个值得复查的反例。28 项选择测试中，全挂与按需均为 27 项正确。需要工具的 22 项从 22 对降到 21 对，无需工具的 6 项从 5 对升到 6 对。[另一份 Codex 预印本](https://arxiv.org/html/2610.23707v1#S4.SS2)在 327 对会话中报告输入总量少 17.2%，但在较小工具库的 14 个短查询里，输入中位数反增 22%。省不省，要看搜几次以及每次能省下多少。

## English summary

We ran 18 paired text-only tasks with the same model and effort. Each arm got one attempt per task. Two calibration puzzles are separate. The lean Antigravity profile used 543,773 tokens versus 943,741 for the default setup (42.38% less). Inputs fell 95.71%, reasoning 14.29%. Both profiles solved all four held-out puzzles in the minimum 57 pushes. The lean profile took ten fewer walking steps. System instructions, inherited customizations and tool declarations varied together. We cannot isolate a causal effect on reasoning ability. Use `python -B verify.py` to check arithmetic and replay the puzzles. The short answers and proofs are score records only.

A separate offline Codex App Server test with 24 synthetic dynamic tools measured 3,772 incremental first-request tokens with eager loading, 769 with four eager lookups and 75 with four deferred groups. These are local estimates of request size. No model completion, end-to-end accuracy or billing was measured for Codex.

The film adapts the author's [Astra Mood](https://github.com/YOUYUsanti/astra-mood) characters and rendering helpers under MIT. The instrumental score was generated for this short. The release includes captions and editable visual sources. The repository software license does not grant rights to third-party materials.
