<div align="center">

# Insight Copilot

**Every insight starts with a question.**

从真实用户反馈中，发现值得解决的问题。

### [立即在线体验 ↗](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/?forest)　 · 　[面试官速读](docs/V3/19-面试官速读一页纸.md)　 · 　[研究案例](#研究案例)

腾讯云在线研究工作台　·　无需安装、注册或自备 API Key

[![Insight Copilot 英文标题首页，点击进入研究工作台](docs/V3/images/research-cloud-35.png)](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/?forest)

</div>

**第一次使用**　点击输入框下方的「两款工具的模型配置有何差异？」→「开始研究」→ 展开洞察卡，点击产品名和编号，回到 GitHub 核对原帖。报告可导出为 Markdown。

基础研究直接查询数据库。想试大模型，可在「混元」里选择「标准研究」或「深度研究」。在线服务按需启动，首次访问可能需要等待。模型额度用尽时，仍可做基础研究。

## 研究案例

### 该不该给模型导入增加目录引导？

产品经理在做需求评审时，往往既要找出用户卡在哪一步，也要回答「现有证据够不够支持这个判断」。Insight Copilot 把六款开源 AI 创作工具的 GitHub Issues 放到同一时间范围内比较，保留每个判断的出处。

[历史混元研究](cloud/部署与验收.md) · 2025-12-19 至 2026-12-14 · ComfyUI 与 Fooocus

|研究对象|范围内主帖|混元有效判读|判读相关|查看原帖|
|:---|---:|---:|---:|:---|
|ComfyUI|2,503|52|43|[模型目录命名 ↗](https://github.com/Comfy-Org/ComfyUI/issues/18119)|
|Fooocus|32|1|1|[预建 LoRA 子目录 ↗](https://github.com/lllyasviel/Fooocus/issues/4172)|

**可以提出的假设**　新手可能不知道该把模型文件放到哪里。可以让首次使用者分别尝试现有目录和带提示的目录，观察能否成功选中模型、在哪一步停下，以及完成耗时。

**暂时不能下的结论**　Fooocus 只判读了一例，无法判断这个问题有多普遍，更不能据此给两款产品的体验排名。上表是固定时间窗的历史结果，在线默认范围更宽。

<details>
<summary>展开查看在线报告和证据口径</summary>

![当前在线基础研究，模型配置竞品对比](docs/V3/images/report-cloud-35.png)

统计覆盖 **25,238** 条主帖，筛查后可检索 **24,395** 条。规则命中提供检索线索，模型判读只覆盖选中的材料。主帖数、独立用户数和产品故障率不能互换。[数据边界](docs/V3/06-数据来源与样本偏差分析.md) · [证据充分性](docs/V3/08-研究可信度与证据充分性设计.md)

</details>

## 如何判断 AI 值不值得用

**同一条反馈，可能恰好是反例。** [WebUI #15541](https://github.com/AUTOMATIC1111/stable-diffusion-webui/issues/15541) 提到了局部重绘，但黑屏发生在文生图，局部重绘连续运行数小时也没有崩溃。只看关键词，会把这条反馈算错方向。

|设计问题|实测结果与取舍|
|:---|:---|
|简单统计需要模型规划吗？|[4 道同题复测](docs/V3/24-按任务分流与同题复测.md)中，按任务分流后模型请求从 23 次降到 1 次，交付检查均通过。计数优先交给 SQL。|
|动态调度一定更好吗？|[V2.2 开发集](outputs/V2/dual22/dev.json)旧路径通过 8/8，固定双通道和动态调度均为 6/8。工具调用从 20 次降到 10 次，质量没有同步提高。|
|模型应该参与哪一步？|[8 道复杂新题](docs/V3/25-复杂研究新题对照.md)中，混元没有改变工具顺序和来源。转向[证据方向判读](docs/V3/26-混元证据方向与动态补查.md)后识别了上述反例，15 条明确判断中有 10 条与 AI 复核及指定引文一致。补查新增 6 条材料，没有新增有效结论。|

以上是不同版本的小样本实验。AI 复核未经真人盲评，尚不能证明报告质量或用户研究效率提升。[实验结果](evaluation/V3/results/semantic35.json) · [失败和补测记录](evaluation/V3/results/trace35.json) · [问题复盘](docs/V3/14-BadCase分析与优化记录.md)

## 从问题到研究报告

```mermaid
flowchart LR
 Q[问题与范围] --> P{任务分流}
 P --> S[SQL 统计与图表]
 P --> R[全文与向量检索]
 R --> H[可选混元判读与补查]
 R --> G[校验范围与原帖]
 H --> G
 S --> G
 G --> A[产品洞察与报告]
```

[研究路由](v3/router33.py) · [检索与统计](v3/research.py) · [片段核验](v3/semantic35.py) · [报告生成](v3/evidence_report.py) · [云端接口](cloud/web35.py)

## 本地运行

<details>
<summary>展开本地预览、完整引擎与部署说明</summary>

Python 3.13，在仓库根目录执行以下命令，无需密钥。

```sh
python preview_v3.py
```

打开 http://127.0.0.1:18660/ 。端口占用时追加 `--port 18661`。本地预览使用随仓库提供的公开示例，完整研究请使用[在线工作台](https://insight-copilot-367874-9-1564168487.sh.run.tcloudbase.com/?forest)。

私有研究库、模型权重、原始实验输出和凭据不随仓库分发。维护者仅在受信环境中加载已授权的本地运行包。

```sh
python preview_v3.py --bundle LOCAL_006 --context LOCAL_CONTEXT.sqlite --replay LOCAL_006_RESPONSE.json
```

[自备数据运行引擎](README-V2.3.md) · [本地入口](preview_v3.py) · [云端部署](cloud/部署与验收.md) · [浏览器测试](tests/v3_browser.py)

</details>

## 产品研究与分工

项目负责人确定研究场景、样本边界与验收要求，Codex 协助公开资料调研、代码实现和自动化实验。已完成[公开需求调研](docs/V3/02-用户需求研究报告.md)与[竞品分析](docs/V3/03-竞品分析报告.md)，目标用户访谈和[效率对照实验](docs/V3/16-用户研究效率实验方案.md)仍待进行。

[产品决策](docs/V3/18-核心产品决策记录.md) · [研究方法](docs/V3/10-Agent研究任务执行流程.md) · [评测体系](docs/V3/11-AI效果评测体系.md) · [项目复盘](docs/V3/20-项目复盘.md) · [版本演进](docs/portfolio.md)
