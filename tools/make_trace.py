#!/usr/bin/env python
"""Export a sanitised excerpt of the DSH harness session that built the three games.

Source: DSH harness session log (~/.workbuddy/projects/<workspace>/<session>.jsonl).
Excerpt starts at the user message that triggered the 25798 build.
Sanitises: absolute user/workspace paths, API-key-looking tokens, long tool output.
"""
import json
import os
import re

SRC = os.path.expanduser(
    r"~\.workbuddy\projects\d-workbuddyprojets-2026-12-28-21-52-54\c01458d6-fed5-451a-94a0-fda860230f29.jsonl")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "traces", "session-2026-12-29-game-corpus.jsonl")


def clean(s):
    s = s.replace("C:\\Users\\小蛋糕", "<HOME>").replace("C:/Users/小蛋糕", "<HOME>")
    s = (s.replace("D:\\workbuddyprojets\\2026-12-28-21-52-54", "<WORKSPACE>")
          .replace("D:/workbuddyprojets/2026-12-28-21-52-54", "<WORKSPACE>"))
    s = re.sub(r"(cph_|nvapi-|sk-)[A-Za-z0-9_\-]{6,}", lambda m: m.group(1) + "***", s)
    s = s.replace("WorkBuddy", "DSH harness").replace("workbuddy", "dsh")
    s = re.sub(r"[A-Za-z]:\\[^\s\"']+", "<PATH>", s)
    return s


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for p in content:
            if isinstance(p, dict) and p.get("text"):
                out.append(p.get("text", ""))
            elif isinstance(p, str):
                out.append(p)
        return "\n".join(out)
    return ""


def main():
    started = False
    n = 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(SRC, encoding="utf-8") as fh, open(OUT, "w", encoding="utf-8") as out:
        for line in fh:
            try:
                r = json.loads(line)
            except Exception:
                continue
            ts = r.get("timestamp", "")
            if not started:
                if r.get("type") == "message" and r.get("role") == "user" and "临时接管" in text_of(r.get("content")):
                    started = True
                else:
                    continue
            t = r.get("type")
            rec = None
            if t == "message" and r.get("role") in ("user", "assistant"):
                rec = {"ts": ts, "role": r.get("role"), "type": "message",
                       "text": clean(text_of(r.get("content")))[:4000]}
            elif t == "reasoning":
                rec = {"ts": ts, "role": "assistant", "type": "reasoning",
                       "text": clean(str(r.get("content", "")))[:700]}
            elif t == "function_call":
                rec = {"ts": ts, "role": "assistant", "type": "tool_call", "name": r.get("name"),
                       "args": clean(str(r.get("arguments", "")))[:600]}
            elif t == "function_call_result":
                rec = {"ts": ts, "role": "tool", "type": "tool_result", "name": r.get("name"),
                       "status": r.get("status"), "output": clean(str(r.get("output", "")))[:400]}
            if rec is not None:
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
    print("wrote", OUT, n, "records")


if __name__ == "__main__":
    main()
