# 模型与执行工具（分开注明）

## 所调用的模型
- **模型**：GLM-5.3-Flash（智谱 GLM 系列，非闭源可核查版本）
- **推理服务**：WorkBuddy AI（workbuddy-ai/glm-5.3-flash；生产会话全程一致，未混用其他上游）
- **接入方式**：本机 Magpie 本地网关（OpenAI 兼容 POST /v1/chat/completions）转发至 WorkBuddy AI；API 凭据仅存在于网关侧，未进入任何交付物。

## 执行工具
- **编排器**：tools/produce_game.py（Python 3 标准库；按 Skills 组装提示词、落盘文件、记录轨迹）
- **冒烟工具**：tools/qa_smoke.mjs（Node 24 + 无头 Edge CDP：console 错误采集、9 键注入、截图、渲染完整性检查）
- **轨迹记录**：编排器内建全量记录器（trajectory/session-*.jsonl），逐轮原文记录 Agent 与上游模型实际收发的消息，不含请求头与凭据。

## 会话与输入轮次
每款游戏三条会话，全部真实调用：
1. session-01-prd.jsonl：需求一句话 → PRD（单轮生成，人工未改写）
2. session-02-build.jsonl：PRD + 用户确认原话 → 完整游戏代码（长度触发自动续写轮，续写轮由上游输出衔接，非人工输入）
3. session-03-fix.jsonl：仅当无头冒烟发现缺陷时启动，输入为错误清单 → 完整修复文件

人工输入合计 ≤3 轮，内容仅为确认或简短反馈。三款游戏的确认轮均为「确认通过，按 PRD 开工。」
