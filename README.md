<img src="outputs/V2/web/fox.svg" width="132" align="right" alt="Insight Copilot 的狐狸标识">

# Insight Copilot

**[立即在线体验 ↗](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/)**　·　[手机报告](docs/online/cloud-report.png)　·　[备用浏览器版](https://zero-lll.github.io/Insight-Copilot/)

免安装、免登录、无需密钥。在输入框下方选择「AI 研究 · 混元」（限时开放，额度不足可用「全库研究」），输入 **对比 ComfyUI 和 Fooocus 的模型配置痛点与差异**。先核对共同时间范围和图表，再点击引用查看 GitHub 原帖，最后导出 Markdown。

**云端研究版**用 SQL 统计六款工具的 25,238 条历史主帖，按问题调用全文与语义检索，覆盖 24,395 条。研究数据面板提供 132 条精选摘要。默认全库研究不调用大模型。可选的混元 HY4 Flash 通过工具调用分析经过核验的公开摘要，生成带引用的研究假设。首轮凭证于北京时间 2026-12-25 11:28 到期，届时保留基础研究。体验环境可能冷启动，备用版仅含 19 条摘要。[部署与验收](cloud/部署与验收.md)

**从生成式 AI 创作工具的 GitHub 反馈中，找出用户卡在哪里，并回到原帖核验。**

**本地完整版**面向 AI 产品经理、运营和用户研究人员。它用 SQL 计算反馈规模与趋势，用全文和向量检索查找具体场景，将统计事实、原文依据和产品假设分开呈现。

[免安装案例](#免安装案例) · [本地启动](#本地启动) · [产品演进与失败复盘](docs/portfolio.md) · [代码导航](#代码导航)

## 免安装案例

**如果只能改一处新手引导，应该先改哪里？** 以 ComfyUI 为例，用户描述的“模型用不了”可能发生在三个环节。先问“界面能打开吗”，再问“模型列表里看得到文件吗”，可以把同一句反馈分流到不同排查路径。

<details open>
<summary>查看安装与模型配置的证据、建议和验证方法</summary>

| 可观察现象 | 回到 GitHub 核验 | 产品动作 |
| --- | --- | --- |
| 桌面安装程序提前退出 | [#12956](https://github.com/Comfy-Org/ComfyUI/issues/12956) | 保留退出码，提示采集最小复现信息。仅凭退出码无法定位根因 |
| 文件已下载，列表里找不到 | [#2910](https://github.com/Comfy-Org/ComfyUI/issues/2910) · [#10711](https://github.com/Comfy-Org/ComfyUI/issues/10711) | 显示扫描目录、子目录规则和刷新入口 |
| 文件存在但加载失败 | [#4186](https://github.com/Comfy-Org/ComfyUI/issues/4186) | 单独检查模型架构和节点兼容性 |

建议优先试行按环节分流的排障指南。在同一系统版本比较有无引导时定位指定模型的操作步骤，再独立核对首次生成。以上为历史案例与待验证方案，没有线上效果数据。

</details>

<details>
<summary>竞品案例 · 两款工具的用户都需要更好的遮罩，改法相同吗？</summary>

[ComfyUI #6045](https://github.com/Comfy-Org/ComfyUI/issues/6045) 报告安卓端无法绘制，[#9925](https://github.com/Comfy-Org/ComfyUI/issues/9925) 提出透明度与填充需求。[Fooocus #3539](https://github.com/lllyasviel/Fooocus/issues/3539) 关注点选区域和留白调节。前者可先复测绘制动作是否可用，后者可用同一张图对比局部修改的可控性。这些案例不能用于产品排名。

</details>

<details>
<summary>工作流案例 · 保存图片后，为什么还要测试重新导入？</summary>

[InvokeAI #1101](https://github.com/invoke-ai/InvokeAI/issues/1101) 涉及面部工具配置，[#7335](https://github.com/invoke-ai/InvokeAI/issues/7335) 涉及预处理缩放。[Fooocus #2545](https://github.com/lllyasviel/Fooocus/issues/2545) 涉及不同配置下的导入。建议把保存、关闭、重新打开、逐字段比对纳入同一个验收任务。

</details>

### 界面演示

下图和[浏览器实录](docs/online/walkthrough.webm)来自 19 条摘要的备用版 Chrome 自动化走查。点击图片可放大。[部署取舍与验收记录](docs/portfolio.md#在线研究版)

| 提出问题 | 检查统计与洞察 | 点开引用 |
| --- | --- | --- |
| [![研究首页](docs/online/desktop-home.png)](docs/online/desktop-home.png) | [![结果](docs/online/desktop-report.png)](docs/online/desktop-report.png) | [![核验来源](docs/online/desktop-proof.png)](docs/online/desktop-proof.png) |

## 本地启动

无需密钥即可输入自己的问题。下载仓库并解压后，在根目录用 Python 3.13 运行以下命令，打开 [本机工作台](http://127.0.0.1:8640/)。

```bash
python run.py --local --fts-only
```

**首次运行只有 19 条研究摘要。** 这些中文转述覆盖六款工具，附 GitHub 链接。输入问题后会实际查询本地库。查看历史报告用 `python demo.py`，访问 [案例回放](http://127.0.0.1:8642/)。

<details>
<summary>启用 AI 归纳和向量检索 · Windows / macOS / Linux 完整安装</summary>

### 1. 安装

使用 64 位 Python 3.13。Windows PowerShell 下执行以下命令。

```powershell
git clone https://github.com/Zero-lll/Insight-Copilot.git
cd Insight-Copilot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

macOS 或 Linux 下使用以下命令。

```bash
git clone https://github.com/Zero-lll/Insight-Copilot.git
cd Insight-Copilot
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

### 2. 填入自己的 Key

用文本编辑器打开根目录的 `.env`，只需填入 `CLOSEAI_API_KEY=` 后面的值并保存。使用 **CloseAI Asia** 密钥，需具备 DeepSeek V4.1 Flash 调用权限。不要填写其他平台的密钥。研究请求可能产生费用，配置前请阅读[数据与费用说明](docs/guide.md)。

### 3. 启动

Windows 执行 `.\.venv\Scripts\python.exe run.py`，macOS 或 Linux 激活虚拟环境后执行 `python run.py`。首次启动会下载并校验本地向量模型，建立 SQLite 和 FAISS 索引。打开 [本机工作台](http://127.0.0.1:8640/)，按 Ctrl+C 停止。若仅需本地检索，不需要密钥或第三方 Python 包，执行 `python run.py --local --fts-only`。


先运行 `python run.py --check` 可检查本机依赖、SQLite、端口、目录权限和配置。检查不调用模型，也不验证账户余额。Windows 请使用上面的虚拟环境解释器。

</details>

## 核心场景

| 想做什么 | 可以直接输入 |
| --- | --- |
| 统计反馈规模 | 统计 Fooocus 主帖数量 |
| 挖掘需求 | ComfyUI 安装失败的痛点有哪些 |
| 竞品分析 | 对比 ComfyUI 和 Fooocus 的遮罩痛点和反馈数量 |
| 查看趋势 | 画出 InvokeAI 的反馈趋势 |

[同步 GitHub 原帖与添加来源](docs/guide.md) · [查看公开样本](outputs/V2/sources21/starter.json)

## 研究引擎

研究范围覆盖 ComfyUI、InvokeAI、AUTOMATIC1111 Stable Diffusion WebUI、Fooocus、Krita AI Diffusion 和 SwarmUI。证据单位为 Issue 主帖。同一人的多次发帖可能分别计入，不能据此推断独立用户数或产品满意度。

```mermaid
flowchart LR
    Q[研究问题] --> A[范围确认与受限调度]
    A --> S[SQLite 定量统计]
    A --> R[FTS5 与本地向量检索]
    S --> C[分母和图表核对]
    R --> E[产品、时间和原文核验]
    C --> P[研究报告]
    E --> P
```

- **定量问题**采用参数化 SQL。反馈占比同时注明数据层和分母，不用检索前五条估算总体。
- **定性问题**先按产品、时间和权限过滤，再用全文检索或本地 multilingual-e5-small、FAISS 与 RRF 融合召回。明确询问相似反馈、隐含需求时启用混合检索。
- **综合问题**按研究目标组合通道。调度由本地规则和执行状态控制，模型仅在受控路径归纳观察、建议和待验证假设。Issue 文本没有工具调用权限。
- **证据不足**时保留可核对的部分，标注缺失范围。研究报告绑定数据版本，避免后续同步静默改变历史结论。

## 离线评测

| 数据口径 | 数量 | 用途 |
| --- | ---: | --- |
| 历史清洗库 v0 | 25,237 | 历史案例、离线评测，2022-08-18 至 2026-12-14 |
| 增量库 v2 | 25,238 | 更新后去重主帖，含净增一条 |
| v2 向量索引 | 24,430 | 进入索引的主帖数，占增量库 96.80%，不是切片数 |
| 公开启动库 | 19 | 六产品编辑摘要，和私有快照独立，不包含完整研究库 |

[口径、证据及限制](docs/portfolio.md)

### 检索策略

20 道开发题用于选型，另 20 道留出题一次验证。[原始汇总](outputs/V2/retrieval22/holdout.json)按固定参考主帖 ID 计算，参考集合不完整，漏标的相关文档可能被低估。

| 路径 | Hit@5 | MRR | 平均检索耗时 |
| --- | ---: | ---: | ---: |
| 增强全文 | 10/20 | 0.4225 | 51.59 ms |
| 纯向量 | 10/20 | 0.4750 | 48.02 ms |
| 混合 | 12/20 | 0.4517 | 73.98 ms |
| 混合加启发式重排 | 12/20 | 0.4917 | 98.35 ms |

混合检索找回了按目录管理模型的 [SwarmUI #1115](https://github.com/mcmonkeyprojects/SwarmUI/issues/1115)。局部重绘的 [Fooocus #3539](https://github.com/lllyasviel/Fooocus/issues/3539) 则只有增强全文在前五名命中。保留开发集选出的增强全文默认路径，重排仅用于实验。

### 调度与回答质量

[8 道开发题](outputs/V2/dual22/dev.json)中，固定双通道和动态调度均通过 6 道。工具调用总数从 20 次降至 10 次，平均处理时间分别为 1.83 秒和 1.32 秒。同题旧路径通过 8 道。两道定性题的动态结果虽有 10 条可定位引用，语义支持评审仍未通过。**目前没有证据表明动态调度提高了整体研究质量。**

[正式评测协议](outputs/V2/dual22/protocol.json)另设 12 道留出题，依赖新增产品的真实迁移。本发布快照未包含其成绩。实验包含程序校验和独立模型辅助评审，未进行真人金标准标注、真实用户投放或线上增长验证。


## 产品迭代

开发集曾出现“引用全部可定位，但无法支持建议”的失败。两道定性题在三条执行路径上复测，第一轮通过 0/6，第二轮 3/6。旅程题通过，安装题仍失败。这里是六次运行、两道题，不能推算总体通过率。[从 V1 到 V2.2 的决策与回归](docs/portfolio.md) · [逐项检查](docs/dev-regression.json)

## 部署与测试

[公开版构建](online/build.py)复用本地界面和图表组件。运行 `python online/build.py` 后，用 `python -m http.server 8080 --bind 127.0.0.1 --directory site` 在本机预览。浏览器测试需要 Chrome 和 Python Playwright（含录屏用 FFmpeg），运行 `python online/check.py` 会更新截图和视频。

本地完整版仅支持本机回环访问。需要更换端口时追加 `--port 8765`。请勿将带管理接口和个人密钥的本机服务直接暴露到公网。[安装与排障](docs/guide.md) · [离线 CI](.github/workflows/ci.yml)

```bash
python tests/smoke.py
python tests/evidence.py
python tests/transport.py
```

SDK 测试要求安装模型依赖，使用本地 HTTP 测试响应，无需真实密钥。自动化结果不能代表真实用户体验。

## 代码导航

| 目录 | 内容 |
| --- | --- |
| [server](outputs/V2/server) · [web](outputs/V2/web) | 本机 Python 服务、研究界面、图表和证据面板 |
| [sources21](outputs/V2/sources21) · [stage3](outputs/stage3) | GitHub 数据源、增量同步、文本清洗和隐私筛查 |
| [backend](outputs/V2/backend) · [skills](outputs/V2/skills) · [dual22](outputs/V2/dual22) | 研究范围、专业方法、通道调度及证据核验 |
| [rag22](outputs/V2/rag22) · [retrieval22](outputs/V2/retrieval22) | 本地向量索引、增量复用和检索评测 |
| [charts21](outputs/V2/charts21) · [label22](outputs/V2/label22) | 统计图表和探索标签校验 |
