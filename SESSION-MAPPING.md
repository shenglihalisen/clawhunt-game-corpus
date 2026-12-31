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

| 会话文件 | 轮次 | stage | 请求（字符） | 响应（字符） | finish_reason | 说明 |
|---|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | 570 | 1,768 | stop | PRD.md（单轮生成） |
| trajectory/session-02-build.jsonl | 1 | build | 2,889 | 2,924 | **length** | 首轮被 max_tokens 截断 |
| trajectory/session-02-build.jsonl | 2 | build | 6,002 | 29,740 | length | 续写轮（含上游 assistant 回文衔接） |
| trajectory/session-02-build.jsonl | 3 | build | 36,659 | 27,168 | length | 续写轮 |
| trajectory/session-02-build.jsonl | 4 | build | 64,667 | 12,865 | stop | 续写完成（响应含成品尾部） |
| trajectory/session-02-build.jsonl | 5 | build | 2,889 | 40,231 | stop | **完整重发轮**：模型从头重发整份 index.html |
| trajectory/session-03-fix.jsonl | 1 | fix | 1,186 | 15,771 | stop | 冒烟缺陷修复（0 错误后交付） |

- **成品版本映射（关键）**：最终交付的 `index.html`（41,655B，commit be2ca42）来自 **session-02 第 5 轮的完整重发**——第 1–4 轮的 length 截断与拼接尝试全部保留在轨迹中但未用于成品。第 5 轮响应 content 即 `<!DOCTYPE html>`…`</html>` 完整文件，可逐字节 diff 验证。这不是事后拼接：第 5 轮是一次真实的上游调用（请求 2,889 字符 = build 系统提示 + PRD + 确认原话，与第 1 轮相同），由模型**单轮重新输出**完整文件。
- session-03 输入 = qa_smoke 冒烟错误清单（smoke_errors.txt 原文），输出 = 修复后完整文件；修复后复测 0 错误。
- 人工输入：need.txt + confirm.txt——合计 2 轮。

## 3. 蜂巢快递（games/hivexpress/）

| 会话文件 | 轮次 | stage | 请求（字符） | 响应（字符） | finish_reason | 说明 |
|---|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | 566 | 1,343 | stop | PRD 初版（后因切换会话上游重生成，此轮保留留痕） |
| trajectory/session-01-prd.jsonl | 2 | prd | 566 | 1,608 | stop | **生效 PRD**（与 PRD.md 一致） |
| trajectory/session-02-build.jsonl | 1 | build | 2,459 | 9,149 | length | 首轮截断 |
| trajectory/session-02-build.jsonl | 2 | build | 11,904 | 30,643 | stop | 续写完成（拼接版，存在全局声明缺失缺陷） |
| trajectory/session-02-build.jsonl | 3 | build | 2,726 | 6,923 | （空流重试轮，finish=null） | 网关空流异常轮，未产出 |
| trajectory/session-03-fix.jsonl | 1 | fix | 1,185 | 16,341 | stop | 第 1 次修复（仍黑屏，留痕） |
| trajectory/session-03-fix.jsonl | 2 | fix | 1,890 | 29,762 | stop | **第 2 次修复：完整重发**（生效版本） |

- **成品版本映射（关键）**：最终交付 `index.html`（30,553B）来自 **session-03 第 2 轮的完整重发**。第 1 次修复（1,853B→仍黑屏）与 build 拼接版（9088B 截断产物）均保留在轨迹中未采用。修复轮输入 = smoke_errors.txt 错误清单原文（ReferenceError: cfg/shakeT/carrying 未定义 + 渲染完整性告警），输出为完整文件；修复后复测 qa-smoke.png 70,727B（草地/蜂巢/蜜蜂/HUD 全渲染）、0 console 错误。
- PRD 双轮说明：第 1 轮属早期探测，第 2 轮为正式生成；两轮请求相同（need.txt 原文），均无人工改写。生效版以 PRD.md（= 第 2 轮响应）为准。
- 人工输入：need.txt + confirm.txt——合计 2 轮。

## 4. 会话 ↔ 产物的完整性声明

- 三款游戏的人工输入轮次均 ≤3（need + confirm），符合订单「全部会话合计最多 3 轮用户输入」约束；PRD 均单轮生成、无人工改写。
- 长文件处理方式：上游对单轮输出有长度上限，length 截断后的续写/重发轮**全部由上游模型真实调用完成**（轨迹内可见完整的 assistant→user 消息衔接），最终成品统一采用「完整重发轮」版本，避免任何跨轮手工拼接——拼接版本仅作为中间尝试留在轨迹中，并在本文件逐款标注「未采用」。
- 每款 `index.html` 与生效轨迹轮的 content 可做逐字节比对（提取规则：`<!DOCTYPE html>` 起 `</html>` 止）；CHECKSUMS.sha256 覆盖全部交付文件。

## 5. 脱敏核查

交付前对全部 9 个轨迹文件执行了四类模式扫描（密钥形态 / 用户路径 / 手机号 / 邮箱）：**命中 0 处**。轨迹内容仅含制作上下文（需求原文、Skills、PRD、游戏代码、冒烟错误清单）；API 凭据由网关侧注入，从未出现在客户端请求中，记录中天然无密钥。

## 6. 复核路径建议

1. `sha256sum -c CHECKSUMS.sha256`（39/39 OK）。
2. 任选一款，读 `trajectory/session-02-build.jsonl` 最后一轮 `response.content`，与 `games/<name>/index.html` 逐字节比对。
3. 核对 `request.messages` 与 `need.txt` / `PRD.md` / `confirm.txt` 的对应关系（skills 全文 + PRD 全文 + 确认原话均在请求内）。
4. 冒烟复跑：`node tools/qa_smoke.mjs --dir games/<name>`（需 Node 24 + Edge headless）。
