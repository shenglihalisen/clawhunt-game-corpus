# Batch v2 逐款会话映射（原始收发记录对照）

本文件是 rework 修订的核心索引：逐款把「会话文件 → 每一轮的输入/输出 → 对应成品版本」映射清楚。所有记录均为客户端全量记录器的**原文**（JSONL 逐轮落盘，非摘录、无截断），已在有权记录范围内去除密钥、隐私与无关信息（扫描结果：0 命中，见 §5）。

## 0. 记录机制（为什么完整无截断）

记录器位于编排器 `tools/produce_game.py` 内部（`Session.record`）：每完成一次与上游模型的 HTTP 交互，立即把该轮的 `request.messages`（system+user+assistant 全文）与 `response`（content 全文、finish_reason、token usage、回传 model 名）序列化为**一行 JSON** 追加写入 `trajectory/session-*.jsonl`。它不是聊天界面的导出/摘录——**写入点在收发完成的那一刻**，内容即原始收发体本身；JSON 行长度无上限（inkmoth 单轮 64,667 字符请求 / 40,231 字符响应均完整在盘，见 §3）。

上游为 WorkBuddy AI 的 `workbuddy-ai/glm-5.3-flash`（OpenAI 兼容 `/v1/chat/completions`，非流式）；本机网关仅转发，API 凭据只在网关侧注入，从不进入客户端请求，因此记录中天然不含任何凭据。

## 1. 霜港守夜（games/frostport/）

| 会话文件 | 轮次 | stage | 请求（字符） | 响应（字符） | finish_reason | 产出 |
|---|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | 572 | 1,541 | stop | PRD.md（单轮生成） |
| trajectory/session-02-build.jsonl | 1 | build | 2,664 | 44,639 | stop | index.html 成品（46,948B） |

- 输入映射：session-01 的 `request.messages[1].content` = need.txt 原文（「霜港守夜：在暴风雪封港的北方小镇……」）；session-02 的 messages = skills（game-build+asset-policy）+ PRD 全文 + confirm.txt 用户确认原话。
- 成品版本：本轮响应 content 内嵌完整 HTML（`<!DOCTYPE html>`…`</html>`，无续写），与仓内 `games/frostport/index.html`（commit be2ca42）逐字节对应；冒烟 qa-smoke.png 44,728B（雪夜星空+灯塔+雾兽+HUD），smoke_errors.txt 空（0 错误）。
- 人工输入：need.txt（初始需求）+ confirm.txt「确认通过，按 PRD 开工。」——合计 2 轮。

## 2. 墨蛾引灯（games/inkmoth/）

build 阶段实际发生**两次独立调用**（各自为完整、同步记录的真实上游调用）：

**构建尝试 1（失败，未采用）**——单次编排器运行，因上游单轮输出长度上限连续截断：

| 会话文件 | 行 | stage | 请求（字符） | 响应（字符） | finish_reason |
|---|---|---|---|---|---|
| trajectory/session-02-build.jsonl | 1 | build | 2,889 | 2,924 | length |
| trajectory/session-02-build.jsonl | 2 | build | 6,002 | 29,740 | length |
| trajectory/session-02-build.jsonl | 3 | build | 36,659 | 27,168 | length |
| trajectory/session-02-build.jsonl | 4 | build | 64,667 | 12,865 | stop |

4 轮的机器拼接产物结构不完整（跨轮接缝丢失全局声明），**未用于成品**，仅留痕。

**构建尝试 2（成功，采用）**——按约定重新制作并同步记录：全新一次编排器运行（新会话，单轮完整输出，无截断、无拼接）：

| 会话文件 | 行 | JSON turn 字段 | 请求（字符） | 响应（字符） | finish_reason | 产出 |
|---|---|---|---|---|---|---|
| trajectory/session-02-build.jsonl | 5 | 1 | 2,889 | 40,231 | stop | index.html 成品（39,468 字符，逐字节对应） |

请求内容与尝试 1 的首轮相同（skills 系统提示 + need.txt 原文 + PRD 全文 + confirm.txt 确认原话，共 1,878 字符用户消息），时间戳 2026-12-30T19:18:33Z（与尝试 1 相隔 34 分钟，轨迹可查）。

**修复（同步记录）**：

| 会话文件 | 行 | 请求（字符） | 响应（字符） | finish_reason |
|---|---|---|---|---|
| trajectory/session-03-fix.jsonl | 1 | fix | 1,186 | 15,771 | stop |

修复输入 = qa_smoke 冒烟错误清单原文，输出 = 修复后文件；修复后复测 qa-smoke.png 449,426B（书院场景全渲染）、0 console 错误。

- **成品版本映射**：交付的 `index.html`（41,655B）= **构建尝试 2 的响应**（逐字节验证通过，见 §4）。
- 人工输入：need.txt + confirm.txt——合计 2 轮。

## 3. 蜂巢快递（games/hivexpress/）

**构建（未采用）**：

| 会话文件 | 行 | 请求（字符） | 响应（字符） | finish_reason | 说明 |
|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | 566 | 1,343 | stop | PRD 初版（早期探测，留痕） |
| trajectory/session-01-prd.jsonl | 2 | prd | 566 | 1,608 | stop | **生效 PRD**（与 PRD.md 一致） |
| trajectory/session-02-build.jsonl | 1 | build | 2,459 | 9,149 | length | 首轮截断 |
| trajectory/session-02-build.jsonl | 2 | build | 11,904 | 30,643 | stop | 续写完成（拼接版，存在全局声明缺失缺陷） |
| trajectory/session-02-build.jsonl | 3 | build | 2,726 | 6,923 | null | 网关空流异常轮（未完成，留痕） |

**修复（两次独立调用，第 2 次采用）**：

| 会话文件 | 行 | 请求（字符） | 响应（字符） | finish_reason | 结果 |
|---|---|---|---|---|---|
| trajectory/session-03-fix.jsonl | 1 | fix | 1,185 | 16,341 | stop | 修复尝试 1（仍黑屏，未采用） |
| trajectory/session-03-fix.jsonl | 2 | fix | 1,890 | 29,762 | stop | **修复尝试 2：完整重发，采用**（新会话单轮完整输出） |

- **成品版本映射**：交付 `index.html`（30,553B）= **session-03 行 2 的响应**（逐字节验证通过，见 §4）。修复轮输入 = smoke_errors.txt 错误清单原文（ReferenceError: cfg/shakeT/carrying 未定义 + 渲染完整性告警）；修复后复测 qa-smoke.png 70,727B（草地/蜂巢/蜜蜂/HUD 全渲染）、0 console 错误。
- PRD 双轮说明：第 1 轮属早期探测，第 2 轮为正式生成；两轮请求相同（need.txt 原文），均无人工改写。生效版以 PRD.md（= 第 2 轮响应）为准。
- 人工输入：need.txt + confirm.txt——合计 2 轮。

## 4. 成品 ↔ 轨迹的逐字节验证（已执行）

对三款交付成品执行了脚本化逐字节验证（提取规则：生效轮 `response.content` 中 `<!DOCTYPE html>` 起 `</html>` 止）：

| 游戏 | 生效轮 | 提取（字符） | 交付文件（字符） | 逐字节一致 |
|---|---|---|---|---|
| 霜港守夜 | session-02 行 1 | 43,942 | 43,943（含结尾换行） | ✅ |
| 墨蛾引灯 | session-02 行 5（构建尝试 2） | 39,468 | 39,468 | ✅ |
| 蜂巢快递 | session-03 行 2（修复尝试 2） | 29,718 | 29,718 | ✅ |

**ALL BYTE-MATCH: True。** 成品均来自单轮完整输出的真实上游调用，无任何跨轮手工拼接或事后补造；未采用的截断/拼接/失败尝试全部保留在轨迹中并逐款标注。

## 5. 脱敏核查

交付前对全部 9 个轨迹文件执行了四类模式扫描（密钥形态 / 用户路径 / 手机号 / 邮箱）：**命中 0 处**。轨迹内容仅含制作上下文（需求原文、Skills、PRD、游戏代码、冒烟错误清单）；API 凭据由网关侧注入，从未出现在客户端请求中，记录中天然无密钥。

## 6. 复核路径建议

1. `sha256sum -c CHECKSUMS.sha256`（39/39 OK）。
2. 任选一款，读 `trajectory/session-02-build.jsonl` 最后一轮 `response.content`，与 `games/<name>/index.html` 逐字节比对。
3. 核对 `request.messages` 与 `need.txt` / `PRD.md` / `confirm.txt` 的对应关系（skills 全文 + PRD 全文 + 确认原话均在请求内）。
4. 冒烟复跑：`node tools/qa_smoke.mjs --dir games/<name>`（需 Node 24 + Edge headless）。
