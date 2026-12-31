#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""游戏产线编排器：调用 GLM-5.3-flash（本地网关 → NVIDIA NIM）制作游戏，
并把每轮请求/响应原文记录到 trajectory/session-*.jsonl（不记录任何请求头与凭据）。

用法:
  python produce_game.py --dir ../games/frostport --stage prd
  python produce_game.py --dir ../games/frostport --stage build   # 需先有人工确认文件 confirm.txt
  python produce_game.py --dir ../games/frostport --stage fix     # 需先有 qa_smoke 产出的 smoke_errors.txt

上下文隔离：发送给模型的全部内容只包含 skills + 游戏需求 + PRD + 代码，
不包含任何与制作无关的信息；本脚本不记录 Authorization 等请求头。
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

BASE_URL = os.environ.get("GAME_LLM_BASE_URL", "http://127.0.0.1:3425/v1")
MODEL = os.environ.get("GAME_LLM_MODEL", "workbuddy-ai/glm-5.3-flash")
SKILL_PRD = "game-prd.skill.md"
SKILL_BUILD = "game-build.skill.md"
SKILL_QA = "game-qa.skill.md"
SKILL_ASSET = "asset-policy.skill.md"


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def load_skill(skills_dir, name):
    with open(os.path.join(skills_dir, name), encoding="utf-8") as f:
        return f.read()


class Session:
    """一轮制作会话：多条模型调用，全部原文落盘。"""

    def __init__(self, game_dir, name):
        self.game_dir = game_dir
        self.traj_dir = os.path.join(game_dir, "trajectory")
        os.makedirs(self.traj_dir, exist_ok=True)
        self.path = os.path.join(self.traj_dir, name)
        self.turns = 0

    def record(self, stage, request, response):
        self.turns += 1
        line = {
            "ts": now_iso(),
            "session_file": os.path.basename(self.path),
            "turn": self.turns,
            "stage": stage,
            "model": MODEL,
            "endpoint": "POST /v1/chat/completions（本地网关中转，密钥不出网关）",
            "request": request,
            "response": response,
        }
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def chat(self, stage, messages, max_tokens, temperature):
        import time
        body = json.dumps({
            "model": MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,  # 流式接收：避免网关对长生成的空闲超时（502）
        }).encode("utf-8")
        req = urllib.request.Request(
            BASE_URL + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},  # 仅此一 header；凭据由网关注入，不落盘
            method="POST",
        )
        content, finish, usage, model = "", None, None, None
        reasoning = ""
        raw_events = []  # 上游实际下发的每条 SSE data 原文（完整收发记录，无删减）
        for attempt in range(5):
            try:
                chunks, finish, usage, model = [], None, None, None
                reasoning = ""
                raw_events = []
                with urllib.request.urlopen(req, timeout=1800) as resp:
                    for raw in resp:
                        line = raw.decode("utf-8").strip()
                        if not line.startswith("data:"):
                            if line:
                                raw_events.append({"non_sse": line})
                            continue
                        payload = line[5:].strip()
                        if payload == "[DONE]":
                            raw_events.append("[DONE]")
                            break
                        raw_events.append(payload)  # 原文留档（含 reasoning_content / content / usage 全字段）
                        obj = json.loads(payload)
                        if obj.get("usage"):
                            usage = obj["usage"]
                        if obj.get("model"):
                            model = obj["model"]
                        for ch in obj.get("choices") or []:
                            delta = ch.get("delta") or {}
                            rc = delta.get("reasoning_content")
                            if rc:
                                reasoning += rc
                            piece = delta.get("content") or ""
                            if piece:
                                chunks.append(piece)
                            if ch.get("finish_reason"):
                                finish = ch["finish_reason"]
                content = "".join(chunks)
                if content:
                    break
                raise RuntimeError("empty stream")
            except (urllib.error.HTTPError, urllib.error.URLError, RuntimeError, json.JSONDecodeError, OSError) as e:
                if attempt < 4:
                    wait = [15, 30, 60, 120][attempt]
                    print(f"[retry] {type(e).__name__}: {str(e)[:120]}, wait {wait}s (attempt {attempt+1})", flush=True)
                    time.sleep(wait)
                    continue
                raise
        response = {
            "content": content,
            "reasoning_content": reasoning,  # 明文推理过程（CoT）——上游实际下发，逐字保留
            "finish_reason": finish,
            "usage": usage,
            "model": model,
            "raw_sse_events": raw_events,  # 逐条 SSE data 原文（完整收发记录，无删减）
        }
        self.record(stage, {"messages": messages, "max_tokens": max_tokens,
                            "temperature": temperature, "stream": True}, response)
        return content, finish


def chat_full(sess, stage, messages, max_tokens, temperature):
    """带自动续写：finish_reason=length 时同会话追加轮继续，直到 finish 或上限 4 轮。

    关键：续写轮要求模型把**已生成的全部内容原样接续**；拼接后必须包含
    <!DOCTYPE html> 开头与 </html> 结尾的完整文件，否则视为拼接失败，
    下一轮改为「从头重发完整文件」。
    """
    convo = list(messages)
    last_raw = ""
    for round_no in range(4):
        content, finish = sess.chat(stage, convo, max_tokens, temperature)
        last_raw = content
        joined = ("".join([p for p in [convo and ""] and []] ) or "")  # placeholder
        # 拼接逻辑：找到此前累积文本（第一轮为空，后续轮取上轮 assistant 全文）
        if round_no == 0:
            acc = content
        else:
            prev = convo[-2]["content"] if len(convo) >= 2 else ""
            acc = _stitch(prev, content)
        if finish != "length":
            return acc, finish
        ok = ("<html" in acc.lower() and "</html>" in acc.lower())
        if not ok and round_no >= 1:
            # 拼接失败：改为要求模型从头重发完整文件
            convo = convo + [
                {"role": "assistant", "content": content},
                {"role": "user", "content": (
                    "刚才的接续与已有部分没有对齐（拼接后不是一份完整 HTML）。"
                    "请忽略之前的分段，直接从头重发**完整**的 index.html：一个 ```index.html 代码块，"
                    "以 <!DOCTYPE html> 开头、</html> 结尾，中间包含全部功能。不要省略任何已在前面出现过的代码。")},
            ]
            # 下一轮 content 即完整文件，直接返回
            content2, finish2 = sess.chat(stage, convo, max_tokens, temperature)
            if finish2 != "length":
                return content2, finish2
            convo = convo + [
                {"role": "assistant", "content": content2},
                {"role": "user", "content": "继续：从中断处接着输出，保持同一份文件的连贯性，不要重复。"},
            ]
            acc2 = _stitch(content2, "")
            continue
        convo = convo + [
            {"role": "assistant", "content": content},
            {"role": "user", "content": "继续：从上次中断处接着输出剩余内容，不要重复已输出内容。"},
        ]
    return acc, "length"


def _stitch(prev, cont):
    """把续写片段接到已有文本后面；检测重叠并去重。"""
    if not cont:
        return prev
    # 取续写片段开头 80 字符在 prev 尾部 2000 字符内找重叠
    head = cont[:80]
    tail_window = prev[-2000:]
    pos = tail_window.find(head)
    if pos >= 0:
        overlap_end = len(prev) - len(tail_window) + pos + len(head)
        return prev[:overlap_end] + cont[80:]
    return prev + cont


def parse_file_blocks(text, out_dir):
    """解析 ```文件名 代码块。返回写入的文件名列表。"""
    pattern = re.compile(r"```([A-Za-z0-9_\-\.]+)\s*\n(.*?)```", re.S)
    files = []
    for m in pattern.finditer(text):
        name, body = m.group(1), m.group(2)
        if "." not in name:
            continue  # 无文件名的普通代码块跳过
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(body.strip() + "\n")
        files.append(name)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--skills", default=None)
    ap.add_argument("--stage", required=True, choices=["prd", "build", "fix"])
    ap.add_argument("--need-file", default="need.txt")
    ap.add_argument("--max-tokens", type=int, default=65536)
    args = ap.parse_args()

    game_dir = os.path.abspath(args.dir)
    ws_root = os.path.dirname(os.path.dirname(game_dir))  # game-corpus-v2/
    skills_dir = args.skills or os.path.join(ws_root, "skills")
    need = open(os.path.join(game_dir, args.need_file), encoding="utf-8").read().strip()

    if args.stage == "prd":
        sess = Session(game_dir, "session-01-prd.jsonl")
        sys_prompt = load_skill(skills_dir, SKILL_PRD)
        content, finish = chat_full(sess, "prd", [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": "游戏需求（一句话）：\n" + need},
        ], 16384, 0.7)
        with open(os.path.join(game_dir, "PRD.md"), "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        print(json.dumps({"stage": "prd", "finish": finish, "chars": len(content)}, ensure_ascii=False))
        return

    if args.stage == "build":
        confirm_path = os.path.join(game_dir, "confirm.txt")
        if not os.path.exists(confirm_path):
            sys.exit("缺少 confirm.txt（人工确认轮）——先由用户确认 PRD 后再 build")
        confirm = open(confirm_path, encoding="utf-8").read().strip()
        prd = open(os.path.join(game_dir, "PRD.md"), encoding="utf-8").read()
        sess = Session(game_dir, "session-02-build.jsonl")
        sys_prompt = (load_skill(skills_dir, SKILL_BUILD) + "\n\n" +
                      load_skill(skills_dir, SKILL_ASSET))
        content, finish = chat_full(sess, "build", [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": (
                "游戏需求（一句话）：\n" + need +
                "\n\n已确认的 PRD 全文：\n\n" + prd +
                "\n\n用户对该 PRD 的反馈（原话）：\n" + (confirm or "（无修改意见，确认通过）"))
            },
        ], args.max_tokens, 0.4)
        files = parse_file_blocks(content, game_dir)
        print(json.dumps({"stage": "build", "finish": finish, "files": files,
                          "chars": len(content)}, ensure_ascii=False))
        if not files:
            sys.exit("未解析到文件块，检查输出格式")
        return

    if args.stage == "fix":
        errs_path = os.path.join(game_dir, "smoke_errors.txt")
        if not os.path.exists(errs_path):
            sys.exit("缺少 smoke_errors.txt（先跑 qa_smoke.mjs）")
        errs = open(errs_path, encoding="utf-8").read().strip()
        if not errs:
            print(json.dumps({"stage": "fix", "skipped": "no errors"}))
            return
        idx = open(os.path.join(game_dir, "index.html"), encoding="utf-8").read()
        prd = open(os.path.join(game_dir, "PRD.md"), encoding="utf-8").read()
        need = open(os.path.join(game_dir, args.need_file), encoding="utf-8").read().strip()
        sess = Session(game_dir, "session-03-fix.jsonl")
        sys_prompt = (load_skill(skills_dir, SKILL_BUILD) + "\n\n" +
                      load_skill(skills_dir, SKILL_QA))
        content, finish = chat_full(sess, "fix", [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": (
                "游戏需求（一句话）：\n" + need +
                "\n\n该游戏已确认的 PRD 全文（题材、玩法、美术方向以它为准）：\n\n" + prd +
                "\n\n无头冒烟发现的错误清单：\n" + errs +
                "\n\nindex.html 当前共 %d 字符（结构完整，无需重贴全部代码，只回传修改后的完整文件）。" % len(idx) +
                "\n\n硬性要求：只修复上述错误，**必须保持 PRD 的题材、玩法与美术方向完全不变**"
                "（不得更换题材、不得改成其他类型的游戏）；按 game-build 的文件块格式回传修复后的完整 index.html。")
            },
        ], args.max_tokens, 0.3)
        files = parse_file_blocks(content, game_dir)
        print(json.dumps({"stage": "fix", "finish": finish, "files": files}, ensure_ascii=False))


if __name__ == "__main__":
    main()
