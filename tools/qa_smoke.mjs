#!/usr/bin/env node
// 无头冒烟：加载 index.html，收集 8 秒内 error 级 console 与未捕获异常，
// 注入常用按键，截图 qa-smoke.png，结果写 smoke_errors.txt（空 = 通过）。
// 用法: node qa_smoke.mjs --dir ../games/frostport
import { spawn } from 'node:child_process';
import { readFileSync, writeFileSync, rmSync, existsSync } from 'node:fs';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const EDGE_CANDIDATES = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
];
function arg(name) {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : undefined;
}
const dir = arg('--dir') || '.';
const gameDir = join(dir, 'index.html');
if (!existsSync(gameDir)) { console.error('no index.html in ' + dir); process.exit(2); }
const edge = EDGE_CANDIDATES.find(existsSync);
if (!edge) { console.error('no Edge found'); process.exit(2); }

const profile = mkdtempSync(join(tmpdir(), 'qa-smoke-'));
const proc = spawn(edge, [
  '--headless=new', '--disable-gpu', '--mute-audio', '--no-first-run',
  '--no-default-browser-check', '--disable-extensions',
  '--disable-background-networking', '--disable-sync',
  `--user-data-dir=${profile}`, '--remote-debugging-port=0', 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function getPageWs() {
  const portFile = join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 50; i++) {
    if (existsSync(portFile)) break;
    await sleep(200);
  }
  const [port] = readFileSync(portFile, 'utf8').split('\n');
  for (let i = 0; i < 30; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(300);
  }
  throw new Error('no page target');
}
let ws = null;
let msgId = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++msgId;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
const errors = [];

try {
  ws = new WebSocket(await getPageWs());
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  ws.onmessage = (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id);
      pending.delete(m.id);
      m.error ? p.reject(new Error(m.error.message)) : p.resolve(m.result);
      return;
    }
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
      errors.push('console.error: ' + m.params.args.map((a) => a.value ?? a.description ?? '').join(' ').slice(0, 500));
    }
    if (m.method === 'Runtime.exceptionThrown') {
      const d = m.params.exceptionDetails;
      errors.push('exception: ' + ((d.exception?.description) || d.text).slice(0, 500));
    }
  };
  await send('Runtime.enable');
  await send('Page.enable');
  await send('Page.navigate', { url: pathToFileURL(gameDir).href });
  await sleep(1500);
  const keys = ['Enter', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'p', 'r', 'm', ' '];
  for (const k of keys) {
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code: k, text: k.length === 1 ? k : undefined });
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code: k });
    await sleep(120);
  }
  await sleep(6000);
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  const png = Buffer.from(shot.data, 'base64');
  writeFileSync(join(dir, 'qa-smoke.png'), png);
  const uniq = [...new Set(errors)];
  // 黑屏检测：PNG 极小（<15KB）大概率整页纯色，按渲染失败处理
  if (png.length < 15000) {
    uniq.push(`render-suspect: qa-smoke.png only ${png.length} bytes (likely blank/black screen)`);
  }
  writeFileSync(join(dir, 'smoke_errors.txt'), uniq.join('\n') + (uniq.length ? '\n' : ''));
  console.log(JSON.stringify({ errors: uniq.length, ok: uniq.length === 0, shot: 'qa-smoke.png', pngBytes: png.length }));
} catch (e) {
  console.error('smoke failed:', e.message);
  process.exitCode = 1;
} finally {
  try { ws && ws.close(); } catch {}
  try { proc.kill(); } catch {}
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
