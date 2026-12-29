#!/usr/bin/env python
"""Smoke test for the three sample games (headless Chromium via CDP).

Verifies: page loads with zero console errors, game loop responds to the
documented inputs, and writes preview screenshots to previews/<name>.png.
"""
import json
import os
import sys
import tempfile
import shutil
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.environ.get("WB_VERIFY_DIR", r"D:\workbuddyprojets\2026-12-28-21-52-54\deliverables\pendulum-lab-sim\tools")))
from verify import Browser, serve  # noqa: E402

PORT = 8177


def goto(b, url):
    b._send("Page.navigate", {"url": url}, session=b.session)
    time.sleep(0.35)
    b.wait_for("document.readyState === 'complete' && !!window.__g", 8.0)


def run(b, base, path, steps):
    out = {}
    b.viewport(1440, 900)
    b.go(base + path)
    out["errors0"] = b.ev("window.__consoleErrors")
    for name, expr, delay in steps:
        v = b.ev(expr)
        time.sleep(delay)
        out[name] = v
    out["errors"] = b.ev("window.__consoleErrors")
    return out


def main():
    os.makedirs(os.path.join(ROOT, "previews"), exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="game_smoke_")
    b = Browser(tmp)
    base = f"http://127.0.0.1:{PORT}/"
    ok = True
    try:
        # ---------- game 1: prism path ----------
        b.viewport(1200, 900)
        goto(b, base + "games/prism-path/index.html")
        r1 = {"errors0": b.ev("window.__consoleErrors"), "levels": b.ev("window.__g.levels")}
        sol = b.ev("""(function(){
          var g = window.__g, out = [];
          for (var L = 0; L < g.levels; L++) {
            g.load(L);
            var ms = g.mirrorList(), m = ms.length, found = null, tried = 0;
            for (var mask = 0; mask < (1 << m); mask++) {
              for (var i = 0; i < m; i++) g.setMirror(ms[i][0], ms[i][1], (mask & (1 << i)) ? '\\\\' : '/');
              tried++;
              if (g.state().solved) { found = {mask: mask, moves: m}; break; }
            }
            out.push({level: L, mirrors: m, tried: tried, found: !!found, st: g.state()});
            if (!found) break;
          }
          g.load(0);
          return out;
        })()""")
        r1["solvable"] = sol
        # simulate a real click on first mirror at (5,5) of level 0
        b.ev("window.__g.load(0)")
        b.ev("(function(){var c=document.getElementById('board');var r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{clientX:r.left+r.width*5.5/6,clientY:r.top+r.height*5.5/6,bubbles:true}));return 1;})()")
        time.sleep(0.3)
        r1["after_click"] = b.ev("window.__g.state()")
        r1["errors"] = b.ev("window.__consoleErrors")
        time.sleep(0.2)
        b.shot(os.path.join(ROOT, "previews", "prism-path.png"))
        ok = ok and r1["errors0"] == 0 and r1["errors"] == 0 and r1["levels"] == 4 \
            and all(x["found"] for x in sol) and r1["after_click"]["solved"] is True
        print("prism-path:", json.dumps(r1, ensure_ascii=False)[:600])

        # ---------- game 2: pulse beat ----------
        b.viewport(1100, 900)
        goto(b, base + "games/pulse-beat/index.html")
        r2 = {"errors0": b.ev("window.__consoleErrors")}
        r2["start"] = b.ev("(function(){window.__g.start(); return window.__g.state();})()")
        time.sleep(1.6)
        r2["playing"] = b.ev("window.__g.state()")
        r2["judge"] = b.ev("(function(){return [window.__g.judge(0), window.__g.judge(3)];})()")
        time.sleep(0.3)
        r2["after"] = b.ev("window.__g.state()")
        b.shot(os.path.join(ROOT, "previews", "pulse-beat.png"))
        r2["finish"] = b.ev("(function(){window.__g.finishNow(); return window.__g.state().phase;})()")
        r2["errors"] = b.ev("window.__consoleErrors")
        ok = ok and r2["errors0"] == 0 and r2["errors"] == 0 and r2["start"]["phase"] == "playing" \
            and r2["playing"]["notes"] > 40 and r2["finish"] == "result"
        print("pulse-beat:", json.dumps(r2, ensure_ascii=False)[:600])

        # ---------- game 3: tide td ----------
        b.viewport(1100, 900)
        goto(b, base + "games/tide-td/index.html")
        r3 = {"errors0": b.ev("window.__consoleErrors")}
        r3["build"] = b.ev("""(function(){
          var g = window.__g; g.reset(); g.setGold(600);
          var a = g.build(1, 0, 0), b2 = g.build(3, 1, 0), c = g.build(2, 2, 0);
          var blocked = g.build(1, 0, 3);            // on the path -> must fail
          g.upgradeAt(0, 0);
          return {a:a, b:b2, c:c, blocked:blocked, st:g.state()};
        })()""")
        r3["sim"] = b.ev("""(function(){
          var g = window.__g; g.spawnWave();
          var seen = 0;
          for (var i = 0; i < 500; i++) { g.step(0.05); var s = g.state(); if (s.enemies > seen) seen = s.enemies; }
          var s = g.state(); return {seen: seen, gold: s.gold, lives: s.lives, wave: s.wave, enemies: s.enemies, over: s.over};
        })()""")
        r3["errors"] = b.ev("window.__consoleErrors")
        time.sleep(0.2)
        b.shot(os.path.join(ROOT, "previews", "tide-td.png"))
        ok = ok and r3["errors0"] == 0 and r3["errors"] == 0 and r3["build"]["a"] and not r3["build"]["blocked"] \
            and r3["sim"]["seen"] > 0 and r3["sim"]["gold"] > r3["build"]["st"]["gold"] - 400
        print("tide-td:", json.dumps(r3, ensure_ascii=False)[:600])
    finally:
        b.close()
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print("SMOKE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
