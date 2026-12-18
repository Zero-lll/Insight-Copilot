<div align="center">

<img src="outputs/V2/web/fox.svg" width="110" alt="Insight Copilot 小狐狸">

<h1>Insight Copilot</h1>

**从 AI 创作工具的 GitHub 反馈中发现用户痛点，用原帖核验每一条研究判断。**

[**立即在线体验 ↗**](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/)　 ·　 [备用浏览器版](https://zero-lll.github.io/Insight-Copilot/)　 ·　 [产品迭代复盘](docs/portfolio.md)　 ·　 [本地启动](#本地启动)

</div>

**试着问一句**　「对比 ComfyUI 和 Fooocus 的模型配置痛点与差异」

打开云端研究版，把「近一个月」切换为「近一年」，选中 **ComfyUI** 和 **Fooocus**。在研究方式中选择 **AI 深度研究 · 混元**，输入上面的问题并提交。查看样本需求，切换到「按研究主题」比较规则命中，再点引用核对原帖。免安装、免登录，无需填写 API Key。

![新版研究工作台，选择日期与产品后可直接对比或用自然语言提问](docs/online/workspace.png)

[公网桌面实测](docs/online/cloud003-1440.png) · [手机预览](docs/online/cloud003-390.png) · [发布与验收](cloud/部署与验收.md)

上图展示选好两款产品后的工作台。默认时间为近一个月，若产品缺少同期数据，请扩大日期范围。

| 体验方式 | 可以做什么 | 数据范围 |
| --- | --- | --- |
| [云端研究版](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/) | 统计、检索、核验来源，额度允许时可选混元研究 | 25,238 条主帖参与统计，24,395 条可检索，132 条精选摘要可浏览 |
| [备用浏览器版](https://zero-lll.github.io/Insight-Copilot/) | 云端冷启动时先试筛选、图表与报告导出 | 19 条公开摘要 |
| [本地运行](#本地启动) | 自建研究库、同步来源、配置检索和模型 | 初始 19 条摘要，私有研究库与模型密钥不随仓库分发 |

> 默认「全库研究」使用 SQL 和本地检索。AI 限时开放，可用时需主动选择。快捷统计按钮直接查询数据，不消耗生成额度。若模型不可用，仍可查看主题图表和来源。

## V2.3 · 从规则命中到片段判读

| 研究方式 | 适合的问题 | 怎么读结果 |
| --- | --- | --- |
| 全库研究 | 有多少反馈、范围如何变化 | 核对日期、统计分母和规则词表 |
| AI 标准研究 | 快速了解配置、工作流等使用障碍 | 查看代表样本的判读和来源 |
| AI 深度研究 | 在同一主题下比较不同产品 | 查看相关、无关、不确定、未完成数量，以及每款产品可用材料 |

[片段筛查与分批判读](cloud/semantic_reader.py) · [离线接口测试](cloud/check_semantic.py) · [公网验收](cloud/部署与验收.md)

## 模型能看到多少证据？

[服务端主题分析](cloud/topic_evidence.py)在选定范围内检查可检索主帖，汇总各产品的主题命中数。在明确选择 AI 模式后，模型还可分批判读通过权限和隐私检查的短片段。每个主帖最多两段、合计 360 字符；标准模式最多 16 条，深度模式最多 56 条。仅适用于可识别的八类主题研究，快捷统计、趋势和明确关键词查询不进入片段判读。**规则线索并非原文**，不用于推断故障率。两边材料不足时会保留统计并提示限制。[证据检查](cloud/check_profiles.py) · [混元调用和引用校验](cloud/hy_agent.py)

**[查看同题公网复测](cloud/部署与验收.md)**　同一模型配置问题中，004 版给混元 4 条代表材料。006 深度研究分 7 批判读 53 条记录的脱敏片段，模型判断 44 条相关，归纳直接引用 5 条。Fooocus 仅有 1 条样本，结论限于案例差异。首次归纳失败和疑似误分类均见验收记录。

## 一次竞品对比

**用户在讨论稳定性，还是在讨论生成效果？** 在新版工作台将时间设为「全部时间」，选择 ComfyUI 和 Fooocus，点击「竞品对比」。两款产品共同覆盖的时间为 2023-08-12 至 2026-12-14，共 10,113 条主帖，其中 9,705 条可检索。

| 产品 | 可检索主帖 | 稳定性 | 生成效果 | 创作效率 |
| --- | ---: | ---: | ---: | ---: |
| ComfyUI | 8,349 | 582 | 85 | 386 |
| Fooocus | 1,356 | 82 | 16 | 45 |

两边提及稳定性关键词的主帖都多于提及生成效果的主帖。下一步可以打开相关原帖，区分启动失败、生成中断和插件冲突。**关键词命中数只能用于定位研究线索**，不能据此推断故障率或给产品排名。

<details>
<summary>查看原始对比表、提及比例及时间范围</summary>

![本地研究快照的竞品对比表](docs/online/comparison.png)

[统计实现](cloud/analysis_skill.py) · [问句和按钮一致性测试](cloud/check_routes.py)

</details>

## 免安装案例

**如果只能改一处新手引导，应该先改哪里？** 以 ComfyUI 为例，用户描述的“模型用不了”可能发生在三个环节。先问“界面能打开吗”，再问“模型列表里看得到文件吗”，可以把同一句反馈分流到不同排查路径。

<details>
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

<details>
<summary>查看备用版操作录屏和页面截图</summary>

下图和[浏览器实录](docs/online/walkthrough.webm)来自 19 条摘要的备用版 Chrome 自动化走查。点击图片可放大。[部署取舍与验收记录](docs/portfolio.md#在线研究版)

| 提出问题 | 检查统计与洞察 | 点开引用 |
| --- | --- | --- |
| [![研究首页](docs/online/desktop-home.png)](docs/online/desktop-home.png) | [![结果](docs/online/desktop-report.png)](docs/online/desktop-report.png) | [![核验来源](docs/online/desktop-proof.png)](docs/online/desktop-proof.png) |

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

- **新版工作台**让快捷按钮与自然语言共用研究范围和分析工具。日期冲突先确认，竞品主题比较取共同覆盖期。复杂问题可由混元在许可工具内选择补查方向，程序核对引用，模型不可用时保留基础查询。[执行逻辑](cloud/research_router.py) · [模型工具](cloud/hy_agent.py)
- **证据不足**时保留可核对的部分，标注缺失范围。研究报告绑定数据版本，避免后续同步静默改变历史结论。

## 数据范围

| 数据口径 | 数量 | 用途 |
| --- | ---: | --- |
| 历史清洗库 v0 | 25,237 | 历史案例、离线评测，2022-08-18 至 2026-12-14 |
| 增量库 v2 | 25,238 | 更新后去重主帖，含净增一条 |
| v2 向量索引 | 24,430 | 进入索引的主帖数，占增量库 96.80%，不是切片数 |
| 云端可检索库 | 24,395 | 经额外筛查的可检索主帖，浏览面板另提供 132 条精选摘要 |
| 公开启动库 | 19 | 六产品编辑摘要，和私有快照独立，不包含完整研究库 |

[口径、证据及限制](docs/portfolio.md)

## 离线评测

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

## 部署与测试

云端默认使用基础研究。可选的混元 HY4 Flash 仅使用获准的研究材料，首轮凭证计划于北京时间 2026-12-25 11:28 到期。模型不可用时仍可查询数据。[云端构建、权限和验收记录](cloud/部署与验收.md)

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
| [分析工具](cloud/analysis_skill.py) · [问题路由](cloud/research_router.py) · [模型调度](cloud/hy_agent.py) | 统一研究口径、受限工具选择和补充检索 |
| [工作台](cloud/preview_ui.js) · [请求与报告](cloud/preview_client.js) · [样式](cloud/preview_online.css) | 私有部署包的新版界面，依赖经许可的数据资产 |
