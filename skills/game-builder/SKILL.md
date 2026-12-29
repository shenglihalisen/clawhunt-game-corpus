---
name: game-builder
description: 把一句中文游戏需求做成零依赖可玩单文件 HTML5 游戏（Canvas 2D），并用无头浏览器冒烟验证
version: 1.0.0
---

# game-builder

## 何时用

要「一句话 → 一个能玩的网页游戏」时：原型、小游戏样例、游戏语料交付。

## 硬规则

1. 单个 `index.html` 交付，原生 HTML/CSS/JS，零依赖（不用 CDN / 外来字体 / 图片 / 音频文件）。
2. 画面用 Canvas 2D，音效用 WebAudio 振荡器合成（可选）。
3. 文件顶部放 `KIND / SONGS / WAVES / LEVELS` 这类常量表，数值可读、可改。
4. 暴露 `window.__g`：`state()` + 至少一个可编程输入（`toggle` / `start` + `judge` / `build` + `step`）。
5. 游戏必须有头有尾：开始界面（或即开即玩）→ 成功/失败/结算 → 重开。
6. 触屏与键鼠都能玩：指针事件 + 键盘映射（如 D F J K、1 2 3、空格）。

## 步骤

1. 写 8–15 行 PRD（玩法、操作、数值、验收断言）。
2. 按 PRD 写 `index.html`：状态对象 `S`、`reset()`、`update(dt)`、`draw()`、输入绑定、主循环。
3. 写冒烟：加载 → `__consoleErrors==0` → 调 `__g` 钩子断言（可解性、得分/击杀变化、阶段切换）→ 截图。
4. 失败就改到过；最后补 README 与「怎么玩」。

## 反模式

- 用 `setInterval` 管帧（用 `requestAnimationFrame` + dt）。
- 所有逻辑藏在闭包无法被测试触达。
- 只做了「看着动」的假玩法，没有输赢或分数。
