# Batch v3 逐款会话映射（全量原始收发记录 + 明文推理过程）

本文件是 rework r1 修订版（v3）的逐款映射索引。**与 v2 的关键区别**：记录器升级后，每轮收发同时保存①`request.messages` 全文（发给上游的完整消息）②`response.content`（模型最终输出全文）③**`response.reasoning_content`（模型明文推理过程/CoT，逐字保留）**④`response.raw_sse_events`（上游实际下发的每条 SSE 事件原文，含 usage）——即 mitmproxy 同级别的完整会话记录，无摘录、无截断、无删减。

订单描述要求的「可合法提供的明文推理过程（CoT）」由 ③ 直接满足：三款游戏合计 **365,856 字符**明文思考过程随轨迹交付。

## 0. 记录机制

记录器位于 `tools/produce_game.py`（`Session.record` + 流式捕获）：每完成一次与上游模型的交互，立即把该轮 `request.messages`（全文）、`response.content`（全文）、`response.reasoning_content`（明文 CoT 全文）、`response.raw_sse_events`（SSE 流中每条 `data:` 载荷原文，含逐 token delta、finish_reason、usage）序列化为 JSONL 追加落盘。写入点在收发完成瞬间，内容即原始收发体。上游 = WorkBuddy AI 的 `workbuddy-ai/glm-5.3-flash`（本机 Magpie 网关 OpenAI 兼容转发，凭据仅在网关侧，从不进入客户端请求或记录）。

## 1. 霜港守夜（games/frostport/）

| 会话文件 | 行 | stage | 请求（字符） | 响应 content（字符） | 明文 CoT（字符） | SSE 事件数 | finish | 产出 |
|---|---|---|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | — | 1,343 | 1,934 | 986 | stop | PRD.md（单轮生成） |
| trajectory/session-02-build.jsonl | 1 | build | — | 41,782 | **96,195** | 18,039 | stop | index.html 成品（单轮完整输出） |

- 输入映射：session-01 user = need.txt 原文；session-02 user = skills（game-build + asset-policy）+ PRD 全文 + confirm.txt 确认原话。
- 成品：session-02 content 中 `<!DOCTYPE html>`…`</html>` 与交付 `index.html`（41,096B）**逐字节一致**（§4）。
- 冒烟：qa-smoke.png 124,918B（像素雪港标题屏：灯塔剪影、开始守夜/查看引导、港口通讯录），smoke_errors.txt 空。
- 人工输入：need + confirm，合计 2 轮。

## 2. 墨蛾引灯（games/inkmoth/）

| 会话文件 | 行 | stage | 响应 content（字符） | 明文 CoT（字符） | SSE 事件数 | finish | 产出 |
|---|---|---|---|---|---|---|---|
| trajectory/session-01-prd.jsonl | 1 | prd | 1,946 | 198 | 1,349 | stop | PRD.md（单轮生成） |
| trajectory/session-02-build.jsonl | 1 | build | 39,657 | **41,669** | 16,797 | stop | index.html 成品（单轮完整输出） |

- 成品：session-02 content 提取 `<!DOCTYPE html>`…`</html>`（38,940 字符）与交付 `index.html`（38,941B）**逐字节一致**（§4）。单轮完整输出，无截断、无拼接。
- 冒烟：qa-smoke.png 91,906B（昏暗书院、提灯人、灯焰条、里程/速度/暗行加成 HUD）、0 console 错误。
- 人工输入：need + confirm，合计 2 轮。

## 3. 蜂巢快递（games/hivexpress/）

build 与 fix 均经历「尝试→采用」两次调用，全部同步记录、透明标注：

**PRD**：session-01-prd.jsonl 行 1（单轮生成，content 1,590 字符，CoT 189 字符）→ PRD.md。

**build（未采用）**：

| 会话文件 | 行 | 响应 content（字符） | 明文 CoT（字符） | finish | 说明 |
|---|---|---|---|---|---|
| trajectory/session-02-build.jsonl | 1 | build | 10,486 | **136,687** | 5,918 | length | 首轮输出被长度截断 |
| trajectory/session-02-build.jsonl | 2 | build | 28,843 | 205 | 10,840 | stop | 上游自行续写收尾 |

两轮连续输出的机械拼接存在接缝缺陷（SyntaxError），**未用于成品**，留痕。

**fix（尝试 1 未采用；尝试 2 采用）**：

| 会话文件 | 行 | 响应 content（字符） | 明文 CoT（字符） | finish | 结果 |
|---|---|---|---|---|---|
| trajectory/session-03-fix.jsonl | 1 | fix | 19,522 | 14,112 | stop | 修复尝试 1：仅给错误清单导致模型偏离题材（产出太空题材游戏），**未采用** |
| trajectory/session-03-fix.jsonl | 2 | fix | 37,869 | **74,667** | 15,284 | stop | **修复尝试 2：提示词加入需求原文 + PRD 全文 + 题材锁定指令，完整重发，采用** |

- 成品版本映射：交付 `index.html`（37,825B）= **session-03 行 2 的响应**（逐字节一致，§4）。修复后 qa-smoke.png 157,091B（六边格巢室、蜜蜂、季节「春」、43 秒限时、订单递送、蜂蜜袭击、六向操作说明——与 PRD 完全一致）、0 console 错误。
- 尝试 1 偏离题材的教训已固化为流程修正：fix 提示词此后必须携带 need + PRD 并锁定题材（tools/produce_game.py 已更新，本批次尝试 2 即按此执行）。
- 人工输入：need + confirm，合计 2 轮。

## 4. 成品 ↔ 轨迹逐字节验证（已执行）

提取规则：生效轮 `response.content` 中 `<!DOCTYPE html>` 起 `</html>` 止。

| 游戏 | 生效轮 | 提取（字符） | 交付文件（字符） | 逐字节一致 |
|---|---|---|---|---|
| 霜港守夜 | session-02 行 1 | 41,095 | 41,096（含结尾换行） | ✅ |
| 墨蛾引灯 | session-02 行 1 | 38,940 | 38,941（含结尾换行） | ✅ |
| 蜂巢快递 | session-03 行 2 | 37,824 | 37,825（含结尾换行） | ✅ |

**ALL BYTE-MATCH: True。**

## 5. 脱敏核查

对全部轨迹与交付文件执行多类模式扫描（密钥形态 / 用户路径 / 手机号 / 邮箱 / 平台占位符）：**命中 0 处**。轨迹仅含制作上下文（需求原文、Skills、PRD、游戏代码、冒烟错误清单、明文推理过程）；API 凭据由网关侧注入，从不进入客户端请求或记录。

## 6. 复核路径建议

1. `sha256sum -c CHECKSUMS.sha256`（覆盖全部交付文件）。
2. 任选一款：读 `trajectory/session-02-build.jsonl` 的 `response.content`，与 `games/<name>/index.html` 逐字节比对；`response.reasoning_content` 即该轮明文推理过程（CoT）。
3. 核对 `request.messages` 与 `need.txt` / `PRD.md` / `confirm.txt` 的对应关系。
4. 冒烟复跑：`node tools/qa_smoke.mjs --dir games/<name>`（Node 24 + Edge headless）。
