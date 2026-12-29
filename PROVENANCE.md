# 来源与授权

- **代码**：`games/` 下三个 `index.html` 为本次会话原创（作者：xiaodangao-dsh 账号交付、由 xiaodangao-wb 临时接管制作），未复制任何外部游戏、模板或素材包。
- **素材**：全部图形由 Canvas 2D 实时绘制（几何、渐变、粒子），音效用 WebAudio 振荡器合成（脉冲节拍），无图片/音频文件，无外部字体与 CDN。
- **会话记录**：`traces/session-2026-12-29-game-corpus.jsonl` 由 `tools/make_trace.py` 从 DSH harness 会话日志导出：从「临时接管」这条用户消息开始，包含 assistant 消息、工具调用、工具结果与思考摘要；已把用户目录/工作区绝对路径替换为 `<HOME>`/`<WORKSPACE>`/`<PATH>`，`cph_`/`nvapi-`/`sk-` 形似密钥的字符串已打码，长工具输出截断。
- **预览图**：`previews/*.png` 是 `tests/smoke.py` 用无头 Chromium 实拍得到的当前画面。

## 授权

MIT License（见 `LICENSE`）。授权覆盖模型训练、评测与改写；不含真实用户数据与凭据。
