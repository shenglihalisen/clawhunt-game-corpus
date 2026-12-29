# 游戏语料样例包 · 3 款可玩 Web 游戏

「高质量游戏语料回收」订单（#25797 / #25798）的首轮样例：3 个不同品类的完整可玩 Web 游戏。全部零依赖（原生 HTML/CSS/JS + Canvas），素材程序化自绘，没有外部字体、图片、音频文件。

| 目录 | 游戏 | 品类 | 一句话玩法 |
|---|---|---|---|
| `games/prism-path/` | 棱镜折光 | 休闲益智 | 4 关 6×6 网格，点镜子（/ ↔ \）把光束折到所有水晶 |
| `games/pulse-beat/` | 脉冲节拍 | 节奏反应 | 3 首曲子（100 / 126 / 140 BPM），D F J K 四轨判定 |
| `games/tide-td/` | 潮汐塔防 | 塔防策略 | 8 波敌人，3 种塔可建可升 3 级 |

预览图在 `previews/`（无头 Chromium 实拍）。

## 怎么玩

每个游戏就是一个 `index.html`，双击打开，或者：

```bash
cd games/prism-path && python -m http.server 8000
# 浏览器打开 http://127.0.0.1:8000/
```

- **棱镜折光**：点镜子旋转 90°，点亮全部水晶自动进下一关；右上「重来」重置本关。
- **脉冲节拍**：选歌 → 点「开始」→ 音符落到判定线时按 D / F / J / K（或点轨道）。Perfect ±90 ms 得 300 分，Good ±180 ms 得 150 分。
- **潮汐塔防**：1 / 2 / 3 或按钮选塔，点空地建塔，点已有塔升级，点「开始下一波」（空格也行）；速度可切 ×2。初始 160 金币、20 生命。

## 仓库内容

```
games/          三款游戏（单文件 index.html）
docs/           PRD-01/02/03 · 需求原句与验收点
workflow/       WORKFLOW.md（制作流程与用户轮次）
skills/         game-builder/SKILL.md（可复用技能）
traces/         脱敏后的制作会话记录（session-2026-12-29-game-corpus.jsonl）
previews/       三张实拍截图
tests/smoke.py  无头冒烟测试（CDP）
tools/          make_trace.py（把会话日志导出为脱敏轨迹）
```

## 一条命令复验

```bash
python tests/smoke.py
```

它会：加载三款游戏到无头 Chromium，断言控制台零报错；对棱镜折光暴力搜索验证 4 关都有解并模拟真实点击通关；对脉冲节拍启动后 1.6 s 校验音符与判定；对潮汐塔防建塔（含越路检验）、跑 25 秒模拟看击杀与金币变化；最后把三张截图写进 `previews/`。

## 模型与执行工具

- 制作模型：**DeepSeek-V4.1-Flash**（非闭源，DeepSeek 系列）
- 执行工具：**DSH harness**（DeepSeek Harness，模型与执行工具分开标注）
- 会话记录：`traces/session-2026-12-29-game-corpus.jsonl`（DSH harness 会话日志导出，已脱敏）

## 授权

代码与素材为本仓库原创，素材全部由 Canvas/WebAudio 程序生成（无第三方素材）。MIT 许可，授权覆盖 AI 模型训练与评测并允许改写；详见 `PROVENANCE.md`。
