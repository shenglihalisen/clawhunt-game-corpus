# clawhunt-game-corpus

ClawHunt 订单 25797/25798「高质量游戏语料回收」交付仓库：AI 配合可复用工作流与 Skills 制作的完整可玩 Web 游戏 + 真实模型调用轨迹。

## 批次

### Batch v3（2026-12-31，workbuddy-ai/glm-5.3-flash，全量原始收发记录 + 明文 CoT）

| 游戏 | 目录 | 类型 | 特点 |
|---|---|---|---|
| 霜港守夜 | `games/frostport/` | 光束塔防 | 融雪改道、热量守恒、程序化雪原 |
| 墨蛾引灯 | `games/inkmoth/` | 明暗跑酷 | 灯焰亮度权衡：亮引蛾、暗烧页 |
| 蜂巢快递 | `games/hivexpress/` | 关卡递送 | 季节难度曲线、限时配额 |

每款含：`need.txt`（一句话需求）→ `PRD.md`（单轮生成）→ `confirm.txt`（用户确认轮原话）→ `index.html`（成品）→ `trajectory/session-*.jsonl`（逐轮真实模型调用记录）→ `qa-smoke.png`（无头冒烟截图）。详细结构见 [README-v2.md](README-v2.md)、模型与执行工具分开注明见 [MODEL-AND-TOOLS.md](MODEL-AND-TOOLS.md)、权利与来源见 [RIGHTS.md](RIGHTS.md)。

### Batch v1（2026-12-29，DeepSeek + DSH harness）

prism-path / pulse-beat / tide-td 三款，见 `docs/PRD-0*.md`、`games/<name>/`、`traces/`。

## 校验

```
sha256sum -c CHECKSUMS.sha256   # 覆盖 v2 批次全部 39 个文件
python tests/smoke.py           # v1 批次冒烟（v1 遗留）
node tools/qa_smoke.mjs --dir games/<name>   # v2 批次冒烟
```
