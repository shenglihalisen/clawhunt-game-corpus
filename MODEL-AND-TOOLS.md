# 模型与执行工具（分开注明）

## 所调用的模型
- **模型**：GLM-5.3-Flash（智谱 GLM 系列，非闭源可核查版本）
- **推理服务**：WorkBuddy AI（workbuddy-ai/glm-5.3-flash；三款游戏制作全程一致，未混用其他上游）
- **接入方式**：本机 Magpie 本地网关（OpenAI 兼容 POST /v1/chat/completions，SSE 流式）转发至 WorkBuddy AI；API 凭据仅存在于网关侧，未进入任何交付物或记录。

## 执行工具
- **编排器**：tools/produce_game.py（Python 3 标准库；按 Skills 组装提示词、落盘文件、全量记录轨迹）
- **冒烟工具**：tools/qa_smoke.mjs（Node 24 + 无头 Edge CDP：error 级 console 采集、未捕获异常、9 键注入、截图、渲染完整性检查）
- **轨迹记录器（v3）**：编排器内建。每轮收发保存：request.messages 全文 + response.content 全文 + **response.reasoning_content（模型明文推理过程/CoT）全文** + response.raw_sse_events（SSE 流每条 data 载荷原文，含逐 token delta / finish_reason / usage）。写入点在收发完成瞬间，无摘录无截断，不含请求头与凭据。

## 会话与输入轮次
每款游戏三条会话，全部真实调用（会话结构明细见 SESSION-MAPPING.md）：
1. session-01-prd.jsonl：需求一句话 → PRD（单轮生成，人工未改写）
2. session-02-build.jsonl：PRD + 用户确认原话 → 游戏成品（frostport/inkmoth 单轮完整输出；hivexpress 经历 length 截断+续写，其拼接产物未采用）
3. session-03-fix.jsonl：仅当无头冒烟发现缺陷时启动（输入 = 需求 + PRD + 错误清单 + 题材锁定指令；hivexpress 尝试 1 偏离题材被拒绝并留痕，尝试 2 完整重发被采用）

人工输入合计 ≤3 轮，内容仅为确认或简短反馈。三款确认轮均为「确认通过，按 PRD 开工。」
