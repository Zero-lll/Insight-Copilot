<img src="outputs/V2/web/fox.svg" width="132" align="right" alt="Insight Copilot 的狐狸标识">

# Insight Copilot

**从生成式 AI 创作工具的 GitHub 反馈中，找出用户卡在哪里，并回到原帖核验。**

面向 AI 产品经理、运营和用户研究人员的垂直研究 Agent。它用 SQL 计算反馈规模与趋势，用全文和向量检索查找具体场景，将统计事实、原文依据和产品假设分开呈现。

[快速体验](#快速体验) · [研究方法](outputs/V2/skills/SKILL.md) · [执行器](outputs/V2/dual22/agent.py) · [检索实验](outputs/V2/retrieval22/holdout.json)

![Insight Copilot 研究入口](docs/home.png)

## 快速体验

**下载后可以自己提问。** 默认入口运行本机研究 Agent，支持 SQL 统计、全文和向量检索、模型归纳、图表、引用核对、追问及报告导出。附带六款创作工具的 19 条真实问题摘要和原帖链接。你也可以同步公开 GitHub Issues，在自己的电脑上建立研究库。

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

| 想做什么 | 可以直接输入 |
| --- | --- |
| 统计反馈规模 | 统计 Fooocus 主帖数量 |
| 挖掘需求 | ComfyUI 安装失败的痛点有哪些 |
| 竞品分析 | 对比 ComfyUI 和 Fooocus 的遮罩痛点和反馈数量 |
| 查看趋势 | 画出 InvokeAI 的反馈趋势 |

![浏览器实测，跨产品主题分析](docs/research.png)

**从摘要到原帖**　初始摘要为编辑转述，不是逐字原文。运行 `python run.py --local --fetch --prepare` 可在本机补取来源原文，再启动服务。使用虚拟环境时，Windows 请把本文后续命令中的 `python` 替换为 `.\.venv\Scripts\python.exe`。也可在“研究数据”添加公开仓库、预览范围和增量同步。GitHub 匿名额度用尽时，已有样本仍可研究。

<details>
<summary>查看证据面板和历史案例</summary>

![证据及原帖链接](docs/source.png)

独立的 `python demo.py` 仅用于免密钥回放，访问 [历史案例](http://127.0.0.1:8642/)。三个案例涉及首次出图、设置复用和局部重绘，保留 13 条来源链接。案例统计与当前本地研究库分开显示。

</details>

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

公开案例使用 2022-08-18 至 2026-12-14 的历史快照，共 25,237 条清洗主帖。本地 v2 经增量更新后共 25,238 条，其中 24,430 条进入向量索引。两个版本分开计数。公开仓库不分发这些主帖的全文。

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

## 代码导航

| 目录 | 内容 |
| --- | --- |
| [server](outputs/V2/server) · [web](outputs/V2/web) | 本机 Python 服务、研究界面、图表和证据面板 |
| [sources21](outputs/V2/sources21) · [stage3](outputs/stage3) | GitHub 数据源、增量同步、文本清洗和隐私筛查 |
| [backend](outputs/V2/backend) · [skills](outputs/V2/skills) · [dual22](outputs/V2/dual22) | 研究范围、专业方法、通道调度及证据核验 |
| [rag22](outputs/V2/rag22) · [retrieval22](outputs/V2/retrieval22) | 本地向量索引、增量复用和检索评测 |
| [charts21](outputs/V2/charts21) · [label22](outputs/V2/label22) | 统计图表和探索标签校验 |

## 运行验证

在仓库根目录执行。前两项在隔离环境检查启动和模型接口，SDK 测试使用本地 HTTP 测试响应，不访问商业模型。第三项下载或复用向量模型，核对本机索引。最后两项单独验证历史回放入口。

```bash
python tests/smoke.py
python tests/transport.py
python run.py --local --prepare
python outputs/V2/deploy/bundle.py
python outputs/V2/deploy/test_bundle22.py
```

[操作指南、故障排查与迭代记录](docs/guide.md) · [本机数据初始化](outputs/V2/sources21/starter.py) · [按链接恢复原帖](outputs/V2/sources21/restore.py) · [模型网关与费用记录](outputs/V2/gateway.py)

历史实验基于独立研究库。为保护内容和个人信息，仓库不含私有主帖全文、个人凭据、历史用户行为或原始模型调用日志。无需这些文件即可启动研究。
