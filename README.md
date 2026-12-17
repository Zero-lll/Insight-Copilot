<img src="outputs/V2/web/fox.svg" width="132" align="right" alt="Insight Copilot 的狐狸标识">

# Insight Copilot

**从生成式 AI 创作工具的 GitHub 反馈中，找出用户卡在哪里，并回到原帖核验。**

面向 AI 产品经理、运营和用户研究人员的垂直研究 Agent。它用 SQL 计算反馈规模与趋势，用全文和向量检索查找具体场景，将统计事实、原文依据和产品假设分开呈现。

[快速体验](#快速体验) · [研究方法](outputs/V2/skills/SKILL.md) · [执行器](outputs/V2/dual22/agent.py) · [检索实验](outputs/V2/retrieval22/holdout.json)

## 快速体验

使用 Python 3.13，在终端执行以下命令。公开演示只依赖 Python 标准库，无需 API Key、模型权重或数据库。

```bash
git clone https://github.com/Zero-lll/Insight-Copilot.git
cd Insight-Copilot
python demo.py
```

浏览器打开 [http://127.0.0.1:8642/](http://127.0.0.1:8642/)，按 Ctrl+C 停止。若系统使用 `python3`，替换命令中的 `python` 即可。

建议先打开第一篇研究，点击引用，跳转 GitHub 核对问题发生的环节。三个案例均为**历史研究**。公开版只保留汇总和 13 条来源链接，不能实时查询私有语料、同步仓库或调用模型。访问原帖需要联网。

| 研究案例 | 可以核验的问题 |
| --- | --- |
| 从安装到首次出图，有三道不同的障碍 | 安装中断、模型不可见、模型加载失败，应该如何分流排查？ |
| 设置随图保存，还需要能够读回来 | 哪些信息会影响创作者复用工作流？ |
| 局部重绘，先能画准，再能改小 | ComfyUI 和 Fooocus 的案例分别涉及遮罩操作的哪一步？ |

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

## 验证公开版

在仓库根目录执行以下命令，验证静态资源清单、快照校验和、案例数、链接数和隔离启动。

```bash
python outputs/V2/deploy/bundle.py
python outputs/V2/deploy/test_bundle22.py
```

研究引擎源码供审阅。完整研究环境另需本地授权的业务库、清洗快照、实验参考集、索引及服务端配置，仅安装 [研究依赖](outputs/V2/requirements22.txt) 无法复现私有环境。不要提交密钥、管理口令、数据库、模型权重、访客事件或原始实验轨迹。首次运行演示会在本机 runtime 目录创建运行记录，已加入忽略规则。
