#!/usr/bin/env python3
"""按 GitHub 的真实渲染结果预览 README，并制作 README 配图。

  render.py preview README.md [--out DIR]
      用 GitHub 的 Markdown 接口取 HTML，输出桌面浅色、桌面深色、手机三组切片，并报告首屏情况。
  render.py crop IN OUT --rect X,Y,W,H [--redact X,Y,W,H] [--frame COLOR]
      从截图里裁出局部，遮盖隐私，加框，导出 WebP / PNG。
  render.py html IN.html OUT --size 1200x480 --themes light,dark [--phone 720x640] [--set lang=en]
      把 HTML 画的卡片导出成图片，并检查字号、对比度、文字被遮挡和没换掉的占位内容。

只需要 Python 3.9+ 和本机的 Chrome / Chromium / Edge（可用环境变量 CHROME 指定路径）。
preview 会把 README 正文发给 api.github.com 渲染；本地图片不上传。
"""
from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import html as htmllib
import json
import math
import mimetypes
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# 2026-12 在 github.com 上实测：1280px 视口下正文宽 838px，390px 手机视口下宽 324px。
DESKTOP, MOBILE, SCREEN = 838, 324, 900
# 两列表格里每张图的实际显示宽度。
CELL = 391
MIN_TEXT = 10
# 下载过的网络字体放在这里，可以随时删掉。
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache", "readme-bones")


# ---------------------------------------------------------------- Chrome

def find_chrome() -> str:
    for var in ("CHROME", "CHROME_PATH", "CHROMIUM_PATH"):
        if os.environ.get(var) and Path(os.environ[var]).exists():
            return os.environ[var]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    home, local = Path.home(), os.environ.get("LOCALAPPDATA", "")
    patterns = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files*\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files*\Microsoft\Edge\Application\msedge.exe",
        f"{home}/.cache/ms-playwright/chromium-*/chrome-linux*/chrome",
        f"{home}/.cache/ms-playwright/chromium_headless_shell-*/chrome-*/*headless*shell*",
        f"{home}/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/*",
        rf"{local}\ms-playwright\chromium-*\chrome-win*\chrome.exe",
    ]
    for pattern in patterns:
        hits = [p for p in sorted(glob.glob(pattern)) if os.access(p, os.X_OK) and not os.path.isdir(p)]
        if hits:
            return hits[-1]
    sys.exit("找不到 Chrome / Chromium / Edge。装一个，或用环境变量 CHROME 指定可执行文件路径。")


class Chrome:
    """最小的 DevTools 客户端，避免依赖 Playwright 或 Puppeteer。"""

    def __init__(self) -> None:
        self.profile = tempfile.mkdtemp(prefix="readme-bones-")
        self.proc = None
        self.sock = None
        self.next_id = 0
        self.session = None
        exe = find_chrome()
        # 先带沙箱启动；容器或受限环境里起不来，再退到 --no-sandbox。
        for extra in ([], ["--no-sandbox"]):
            if self._launch(exe, extra):
                break
        else:
            self.close()
            sys.exit(f"Chrome 启动失败：{exe}")
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self.session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self.call("Page.enable")

    def _launch(self, exe: str, extra: list) -> bool:
        port_file = Path(self.profile, "DevToolsActivePort")
        port_file.unlink(missing_ok=True)
        self.proc = subprocess.Popen(
            [exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}", "--no-first-run",
             "--no-default-browser-check", "--hide-scrollbars", "--disable-gpu", "--mute-audio", *extra, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=os.name == "posix")
        deadline = time.time() + 25
        while time.time() < deadline and self.proc.poll() is None:
            lines = port_file.read_text().split("\n") if port_file.exists() else []
            if len(lines) >= 2 and lines[0].isdigit():
                self._connect(int(lines[0]), lines[1].strip())
                return True
            time.sleep(0.1)
        self._kill()
        return False

    def _connect(self, port: int, path: str) -> None:
        self.sock = socket.create_connection(("127.0.0.1", port), 15)
        self.sock.settimeout(120)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.stream = self.sock.makefile("rb")
        while self.stream.readline() not in (b"\r\n", b""):
            pass

    def _send(self, text: str) -> None:
        data = text.encode()
        size = len(data)
        head = b"\x81" + (bytes([0x80 | size]) if size < 126 else b"\xfe" + struct.pack(">H", size) if size < 65536 else b"\xff" + struct.pack(">Q", size))
        self.sock.sendall(head + b"\0\0\0\0" + data)  # 掩码为 0，数据原样发送；只连本机回环地址

    def _recv(self) -> str:
        parts = b""
        while True:
            first, second = self.stream.read(2)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack(">H", self.stream.read(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", self.stream.read(8))[0]
            payload = self.stream.read(size)
            if first & 0x0F in (0, 1, 2):
                parts += payload
                if first & 0x80:
                    return parts.decode()

    def call(self, method: str, **params):
        self.next_id += 1
        message = {"id": self.next_id, "method": method, "params": params}
        if self.session:
            message["sessionId"] = self.session
        self._send(json.dumps(message))
        while True:
            reply = json.loads(self._recv())
            if reply.get("id") == self.next_id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error'].get('message')}")
                return reply["result"]

    def js(self, expression: str):
        result = self.call("Runtime.evaluate", expression=expression, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("exception", {}).get("description", "页面脚本出错"))
        return result["result"].get("value")

    def open(self, path: Path) -> None:
        self.call("Page.navigate", url=path.resolve().as_uri())
        self.js("new Promise(r => { const t = () => document.readyState === 'complete' ? r() : setTimeout(t, 50); t(); setTimeout(r, 30000); })")

    def viewport(self, width: int, height: int, dpr: float = 1, dark: bool = False) -> None:
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=dpr, mobile=False)
        self.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])

    def shot(self, clip: tuple, fmt: str = "png", quality: int = 90) -> bytes:
        x, y, w, h = clip
        options = {"format": fmt, "captureBeyondViewport": True, "clip": {"x": x, "y": y, "width": w, "height": h, "scale": 1}}
        if fmt != "png":
            options["quality"] = quality
        return base64.b64decode(self.call("Page.captureScreenshot", **options)["data"])

    def _kill(self) -> None:
        if not self.proc:
            return
        for sign in (signal.SIGTERM, getattr(signal, "SIGKILL", signal.SIGTERM)):
            try:  # 浏览器有一串子进程，只结束主进程会留下孤儿
                os.killpg(self.proc.pid, sign) if os.name == "posix" else self.proc.terminate()
            except (ProcessLookupError, PermissionError):
                pass
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                continue

    def close(self) -> None:
        if self.sock:
            self.sock.close()
        self._kill()
        for _ in range(10):  # 子进程退出前还会往里写几个文件
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                break
            time.sleep(0.2)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def data_uri(path: Path) -> str:
    kind = mimetypes.guess_type(path.name)[0] or {".webp": "image/webp", ".avif": "image/avif"}.get(path.suffix.lower(), "application/octet-stream")
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


# ---------------------------------------------------------------- preview

CSS = """
:root{--bg:#fff;--fg:#1f2328;--mut:#59636e;--line:#d1d9e0;--soft:#f6f8fa;--link:#0969da;--code:#818b981f}
:root[data-theme=dark]{--bg:#0d1117;--fg:#f0f6fc;--mut:#9198a1;--line:#3d444d;--soft:#151b23;--link:#4493f8;--code:#656c7633}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg)}
.markdown-body{color:var(--fg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif;word-wrap:break-word}
.markdown-body>*:first-child{margin-top:0!important}
p,blockquote,ul,ol,dl,table,pre,details,.markdown-alert{margin:0 0 16px}
h1,h2,h3,h4,h5,h6{margin:24px 0 16px;font-weight:600;line-height:1.25}
h1{font-size:2em}h2{font-size:1.5em}h1,h2{padding-bottom:.3em;border-bottom:1px solid var(--line)}h3{font-size:1.25em}h4{font-size:1em}h5{font-size:.875em}h6{font-size:.85em;color:var(--mut)}
a{color:var(--link)}img{max-width:100%;box-sizing:content-box}hr{height:4px;margin:24px 0;border:0;background:var(--line)}
ul,ol{padding-left:2em}li+li{margin-top:.25em}li>p{margin-top:16px}li ul,li ol{margin:0}
table{display:block;width:max-content;max-width:100%;overflow:auto;border-collapse:collapse;border-spacing:0}
td,th{padding:6px 13px;border:1px solid var(--line)}th{font-weight:600}tr{background:var(--bg)}tr:nth-child(2n){background:var(--soft)}td>*:last-child{margin-bottom:0}
code,pre,kbd{font-family:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace}
code{padding:.2em .4em;font-size:85%;background:var(--code);border-radius:6px}pre{padding:16px;overflow:auto;font-size:85%;line-height:1.45;background:var(--soft);border-radius:6px}pre code{padding:0;font-size:100%;background:none}
.highlight{margin-bottom:16px}.highlight pre{margin:0}kbd{padding:4px 5px;font-size:11px;border:1px solid var(--line);border-radius:6px;background:var(--soft)}
sub,sup{font-size:75%;line-height:0;position:relative}sub{bottom:-.25em}sup{top:-.5em}summary{cursor:pointer}
blockquote{padding:0 1em;color:var(--mut);border-left:.25em solid var(--line)}
.markdown-alert{padding:8px 16px;border-left:.25em solid var(--link)}.markdown-alert>*:last-child{margin-bottom:0}.markdown-alert-title{font-weight:500;line-height:1;color:var(--link)}
.markdown-alert-warning{border-color:#bf8700}.markdown-alert-caution{border-color:#d1242f}.markdown-alert-important{border-color:#8250df}.markdown-alert-tip{border-color:#1a7f37}
.task-list-item{list-style:none}.mermaid-note{display:grid;place-items:center;height:300px;margin-bottom:16px;border:1px dashed var(--line);color:var(--mut)}
"""

PAGE_JS = r"""
const BADGE = /shields\.io|badgen\.net|badge\.fury|badge\.svg|\/badges?[\/.?]|codecov\.io|coveralls|pepy\.tech|deepwiki\.com\/badge|trendshift|star-history|contrib\.rocks/i;
const ACTION = /download|install|get(ting)? started|quick ?start|try|demo|docs|下载|安装|快速开始|快速上手|体验|文档/i;
const COMMAND = /(^|\n|[$>] )\s*(sudo )?(npm|npx|pnpm|yarn|bunx?|pip3?|pipx|uvx?|brew|cargo|go (install|get|run)|docker|podman|curl|wget|git clone|apt(-get)?|dnf|yum|pacman|winget|scoop|choco|irm|iwr|gem|conda|helm|kubectl|nix|dotnet|gh|make|composer|deno|python3?|node|claude|codex|\/plugin)\b/i;
const art = document.querySelector('.markdown-body');
const origin = i => i.dataset.origin || i.getAttribute('src') || '';
const isBadge = i => BADGE.test(origin(i)) || (/^https?:/.test(origin(i)) && i.getBoundingClientRect().height > 0 && i.getBoundingClientRect().height <= 32);
const top_ = e => Math.round(e.getBoundingClientRect().top - art.getBoundingClientRect().top);
// 接口不渲染提示框和 Mermaid，按 README 的实际行为补上：提示框只在顶层生效。
for (const q of art.querySelectorAll('blockquote')) {
  const p = q.firstElementChild, m = p?.innerHTML.match(/^\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(<br>)?/i);
  if (!m || q.closest('details,li,td') || q.parentElement.closest('blockquote')) continue;
  const box = document.createElement('div'); box.className = 'markdown-alert markdown-alert-' + m[1].toLowerCase();
  box.innerHTML = `<p class="markdown-alert-title">${m[1][0] + m[1].slice(1).toLowerCase()}</p>`; p.innerHTML = p.innerHTML.slice(m[0].length); if (!p.textContent.trim() && !p.children.length) p.remove();
  box.append(...q.childNodes); q.replaceWith(box);
}
// 接口会在 <picture> 里多套一层链接，导致 <source> 失效；线上没有这层。
for (const a of art.querySelectorAll('picture > a')) a.replaceWith(...a.childNodes);
for (const d of art.querySelectorAll('.highlight-source-mermaid')) { const n = document.createElement('div'); n.className = 'mermaid-note'; n.textContent = 'Mermaid 图：GitHub 上会渲染，这里只占位'; d.replaceWith(n); }
window.setTheme = theme => {
  document.documentElement.dataset.theme = theme;
  // GitHub 按用户在站内选的主题改写 <source>，不是看系统主题。宽度条件照常由浏览器判断。
  for (const s of document.querySelectorAll('picture source')) {
    s.dataset.media ??= s.getAttribute('media') || '';
    const m = s.dataset.media.match(/\(\s*prefers-color-scheme:\s*(\w+)\s*\)/);
    if (!m) continue;
    const rest = s.dataset.media.replace(m[0], '').replace(/^\s*and\s+|\s+and\s*$/g, '').replace(/\band\s+and\b/, 'and').trim();
    s.setAttribute('media', m[1] === theme ? rest || 'all' : 'not all');
  }
};
window.settle = () => Promise.race([
  Promise.all([...document.images].map(i => { i.loading = 'eager'; return i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }); })),
  new Promise(r => setTimeout(r, 20000))]).then(() => new Promise(r => setTimeout(r, 200)));
window.measure = () => {
  const images = [...art.querySelectorAll('img')], big = images.filter(i => !isBadge(i) && i.getBoundingClientRect().width >= 180 && i.getBoundingClientRect().height >= 80);
  const pre = [...art.querySelectorAll('pre')].find(p => COMMAND.test(p.textContent));
  const action = [...art.querySelectorAll('a[href]')].find(a => ACTION.test(a.textContent));
  const blocks = [];
  const walk = el => {
    const r = el.getBoundingClientRect(), y = top_(el);
    if (!r.height || y >= SCREEN) return;
    const inner = [...el.querySelectorAll('img')], text = el.textContent.trim(), bigs = inner.filter(i => big.includes(i)), links = el.querySelectorAll('a').length;
    if (el.matches('div:not(.highlight):not(.markdown-alert),center')) return [...el.children].forEach(walk);
    const clean = text.replace(/\s+/g, ' ');
    const linkChars = [...el.querySelectorAll('a')].reduce((n, a) => n + a.textContent.replace(/\s+/g, ' ').trim().length, 0);
    let kind = el.matches('h1') && !bigs.length && clean ? '标题「' + clean.slice(0, 14) + '」' : el.matches('h2') ? '章节「' + clean.slice(0, 12) + '」' : el.matches('pre,.highlight') ? '代码' : el.matches('ul,ol') ? '列表'
      : el.matches('table,markdown-accessiblity-table') ? (bigs.length > 1 ? '图片表格' : '表格') : el.matches('.markdown-alert') ? '提示框' : el.matches('details') ? '折叠块'
      : bigs.length ? '图片' : inner.length && inner.every(isBadge) ? '徽章×' + inner.length : links >= 3 && linkChars > clean.length * .5 ? '导航' : clean ? '文字「' + clean.slice(0, 14) + (clean.length > 14 ? '…」' : '」') : '';
    if (!kind) return;
    const shown = Math.min(1, (SCREEN - y) / r.height);
    blocks.push(kind + (bigs.length && shown < .98 ? `(只露出 ${Math.round(shown * 100)}%)` : ''));
  };
  [...art.children].forEach(walk);
  return {
    height: Math.round(art.getBoundingClientRect().height),
    evidence: big.map(top_), command: pre ? { y: top_(pre), lines: pre.textContent.trim().split('\n').filter(l => l.trim() && !/^\s*#/.test(l)).length } : null,
    action: action ? { y: top_(action), text: action.textContent.trim().slice(0, 20) } : null, blocks,
    images: images.map(i => ({ src: origin(i), badge: isBadge(i), w: Math.round(i.getBoundingClientRect().width), h: Math.round(i.getBoundingClientRect().height), nw: i.naturalWidth, y: top_(i), themed: !!i.closest('picture')?.querySelector('source'), table: !!i.closest('td'), hidden: !!i.closest('details:not([open])') })),
    overflow: [...art.querySelectorAll('table')].filter(e => e.scrollWidth > e.clientWidth + 4).map(e => '表格「' + e.textContent.trim().replace(/\s+/g, ' ').slice(0, 24) + '…」'),
    squeezed: [...art.querySelectorAll('table')].filter(e => !e.querySelector('img')).flatMap(e => {
      const ths = [...e.querySelectorAll('th')];
      if (ths.length < 3) return [];
      const narrowest = Math.round(Math.min(...ths.map(c => c.getBoundingClientRect().width)));
      return narrowest > 0 && narrowest < 60 ? ['表格「' + e.textContent.trim().replace(/\s+/g, ' ').slice(0, 20) + '…」（最窄列 ' + narrowest + 'px）'] : [];
    }),
  };
};
// 透明底图片：在某个主题的背景上，有多少不透明像素几乎看不见。
window.blend = async bg => {
  const lum = c => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const base = lum(bg), out = [];
  for (const i of art.querySelectorAll('img')) {
    if (!i.currentSrc.startsWith('data:') || !i.naturalWidth || isBadge(i)) continue;
    const c = document.createElement('canvas'), k = Math.min(1, 240 / i.naturalWidth); c.width = Math.max(1, i.naturalWidth * k); c.height = Math.max(1, i.naturalHeight * k);
    const g = c.getContext('2d'); g.drawImage(i, 0, 0, c.width, c.height); const d = g.getImageData(0, 0, c.width, c.height).data;
    let solid = 0, faint = 0; const n = d.length / 4;
    for (let p = 0; p < d.length; p += 4) { if (d[p + 3] < 128) continue; solid++; const l = lum([d[p], d[p + 1], d[p + 2]]); if ((Math.max(l, base) + .05) / (Math.min(l, base) + .05) < 1.5) faint++; }
    if (solid && solid / n < .9 && faint / solid > .5) out.push({ src: origin(i), share: Math.round(faint / solid * 100) });
  }
  return out;
};
"""


def github_html(text: str) -> str:
    # markdown 模式的换行规则和标题锚点跟 README 一致；gfm 模式是评论区用的，会把换行变成 <br>。
    payload = json.dumps({"text": text, "mode": "markdown"}).encode()
    headers = {"Accept": "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": "readme-bones"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    reason = ""
    for attempt in range(4):
        time.sleep(attempt)
        if shutil.which("gh"):
            run = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=payload, capture_output=True)
            if run.returncode == 0:
                return run.stdout.decode()
            reason = run.stderr.decode().strip()
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.github.com/markdown", payload, headers), timeout=30) as reply:
                return reply.read().decode()
        except (OSError, urllib.error.URLError) as error:
            reason = f"{reason}；{error}".strip("；")
    sys.exit(f"取不到 GitHub 渲染结果：{reason}\n检查网络；未登录时每小时限 60 次，可先运行 gh auth login。")


def repo_root(readme: Path) -> Path:
    run = subprocess.run(["git", "-C", str(readme.parent), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(run.stdout.strip()) if run.returncode == 0 and run.stdout.strip() else readme.parent


def inline_images(page: str, readme: Path, root: Path) -> str:
    def local(url: str) -> Path | None:
        url = htmllib.unescape(url)
        if re.match(r"[a-z][a-z0-9+.-]*:|//|#", url, re.I):
            return None
        clean = urllib.parse.unquote(url.split("#")[0].split("?")[0])
        path = root / clean.lstrip("/") if clean.startswith("/") else readme.parent / clean
        return path if path.is_file() else None

    def swap(match: re.Match) -> str:
        attr, url = match.group(1), match.group(2)
        path = local(url)
        note = f' data-origin="{url}"' if attr == "src" else ""
        return f'{attr}="{data_uri(path) if path else url}"{note}'

    return re.sub(r'\b(src|srcset)="([^"]+)"', swap, page)


def preview(args) -> int:
    readme = Path(args.readme).resolve()
    root, out = repo_root(readme), Path(args.out or tempfile.mkdtemp(prefix="readme-preview-")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    body = inline_images(github_html(readme.read_text(encoding="utf-8")), readme, root)
    page = out / "page.html"
    page.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><article class="markdown-body">{body}</article>'
                    f"<script>const SCREEN={SCREEN};{PAGE_JS}</script></body></html>", encoding="utf-8")
    warnings, files, skipped = [], [], 0
    with Chrome() as chrome:
        report = {}
        for name, width, theme in (("desktop-light", DESKTOP, "light"), ("desktop-dark", DESKTOP, "dark"), ("mobile", MOBILE, "light")):
            chrome.viewport(width + 32, SCREEN, 1 if width == DESKTOP else 2, theme == "dark")
            if not report:
                chrome.open(page)
            chrome.js(f"setTheme('{theme}'), settle()")
            report[name] = data = chrome.js("measure()")
            total = data["height"] + 32
            limit = total if name != "desktop-dark" or args.full else 2 * args.slice
            if total > limit:
                skipped = -(-(total - limit) // args.slice)
            for index, y in enumerate(range(0, min(total, limit), args.slice), 1):
                file = out / f"{name}-{index}.png"
                file.write_bytes(chrome.shot((0, y, width + 32, min(args.slice, total - y))))
                files.append(file)
            if width == DESKTOP:
                for item in chrome.js("blend([255,255,255])" if theme == "light" else "blend([13,17,23])"):
                    warnings.append(f"{'浅' if theme == 'light' else '深'}色主题下 {item['src']} 有 {item['share']}% 的内容几乎看不见：用 <picture> 给两套图，或加底色")
    desk, phone = report["desktop-light"], report["mobile"]
    where = lambda y: f"往下 {y / SCREEN:.1f} 屏" if y > 90 else "最顶部"  # noqa: E731
    print(f"正文高度    桌面 {desk['height']}px（{desk['height'] / SCREEN:.1f} 屏）  手机 {phone['height']}px")
    print(f"桌面首屏    {' → '.join(desk['blocks'])}")
    print(f"手机首屏    {' → '.join(phone['blocks'])}")
    print(f"第一张大图  {where(desk['evidence'][0]) if desk['evidence'] else '没有'}")
    print(f"第一个入口  {where(desk['action']['y']) + '「' + desk['action']['text'] + '」' if desk['action'] else '没有'}")
    print(f"第一条命令  {where(desk['command']['y']) + '，共 ' + str(desk['command']['lines']) + ' 行' if desk['command'] else '没有'}")
    shown = [(d, m) for d, m in zip(desk["images"], phone["images"]) if not d["badge"]]
    if shown:
        print("配图显示宽度（桌面 / 手机 / 原图）")
        for d, m in shown:
            print(f"  {d['w']:>4} / {m['w']:>3} / {d['nw']:>4}  {'[折叠] ' if d['hidden'] else ''}{d['src'][-70:]}")
    for d in desk["images"]:
        if not d["nw"] and not d["hidden"]:
            warnings.append(f"图片没加载出来：{d['src'][:100]}")
    small = [m for m in phone["images"] if m["table"] and not m["badge"] and 0 < m["w"] < 200]
    if small:
        warnings.append(f"手机上有 {len(small)} 张表格里的图只剩 {min(m['w'] for m in small)}px 宽：确认裁剪后仍看得懂，否则改成单列")
    if desk["command"] and desk["command"]["lines"] > 3:
        warnings.append(f"第一个命令块有 {desk['command']['lines']} 行：能合成一条就合成一条")
    for item in phone["overflow"][:4]:
        warnings.append(f"手机上要横向滚动：{item}")
    for item in phone["squeezed"][:4]:
        warnings.append(f"手机上列太窄，文字会被挤成竖排：{item}")
    for warning in warnings:
        print(f"  提醒  {warning}")
    print("切片，请逐张看。桌面是 1:1；手机是 2 倍像素，真机上的字只有看到的一半大")
    for file in files:
        print(f"  {file}")
    if skipped:
        print(f"  深色后面还有 {skipped} 张没有输出，要看加 --full")
    return 0


# ---------------------------------------------------------------- crop / html

def box(text: str) -> tuple:
    values = tuple(float(v) for v in text.split(","))
    if len(values) != 4 or values[2] <= 0 or values[3] <= 0:
        raise argparse.ArgumentTypeError("格式是 X,Y,W,H，宽高要大于 0")
    return values


def image_format(path: Path) -> str:
    kinds = {".webp": "webp", ".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}
    if path.suffix.lower() not in kinds:
        sys.exit(f"不支持的输出格式：{path.name}（用 .webp / .png / .jpg）")
    return kinds[path.suffix.lower()]


def crop(args) -> int:
    source, target = Path(args.input), Path(args.output)
    kind, (x, y, w, h) = image_format(target), args.rect
    pad = args.pad if args.frame else 0
    scale = min(args.dpr, 2 * args.slot / (w + 2 * pad))
    options = json.dumps({"rect": args.rect, "dpr": args.dpr, "scale": scale, "pad": pad, "frame": args.frame, "radius": args.radius,
                          "redact": args.redact, "fill": args.fill, "kind": f"image/{kind}", "quality": args.quality / 100})
    with Chrome() as chrome, tempfile.TemporaryDirectory() as work:
        page = Path(work, "crop.html")
        page.write_text(f'<!doctype html><meta charset="utf-8"><img id="i" src="{data_uri(source)}">', encoding="utf-8")
        chrome.open(page)
        result = chrome.js("""(async o => {
          const i = document.getElementById('i'); await i.decode();
          const [x, y, w, h] = o.rect, c = document.createElement('canvas'), g = c.getContext('2d'), s = o.scale;
          if ((x + w) * o.dpr > i.naturalWidth + 1 || (y + h) * o.dpr > i.naturalHeight + 1) return { error: `裁剪区超出原图：原图 ${i.naturalWidth / o.dpr}×${i.naturalHeight / o.dpr} CSS px` };
          c.width = Math.round((w + 2 * o.pad) * s); c.height = Math.round((h + 2 * o.pad) * s); g.scale(s, s); g.imageSmoothingQuality = 'high';
          if (o.frame) { g.fillStyle = o.frame; g.fillRect(0, 0, w + 2 * o.pad, h + 2 * o.pad); g.save(); g.shadowColor = 'rgba(0,0,0,.16)'; g.shadowBlur = 18 * s; g.shadowOffsetY = 5 * s; g.fillStyle = '#fff'; g.beginPath(); g.roundRect(o.pad, o.pad, w, h, o.radius); g.fill(); g.restore(); }
          g.save(); g.beginPath(); g.roundRect(o.pad, o.pad, w, h, o.radius); g.clip();
          g.drawImage(i, x * o.dpr, y * o.dpr, w * o.dpr, h * o.dpr, o.pad, o.pad, w, h);
          g.fillStyle = o.fill; for (const [rx, ry, rw, rh] of o.redact) g.fillRect(rx - x + o.pad, ry - y + o.pad, rw, rh);
          g.restore(); return { data: c.toDataURL(o.kind, o.quality).split(',')[1], w: c.width, h: c.height };
        })(%s)""" % options)
    if "error" in result:
        sys.exit(result["error"])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(base64.b64decode(result["data"]))
    text = 14 * args.slot / (w + 2 * pad)
    print(f"{target}  {result['w']}×{result['h']}  {target.stat().st_size // 1024} KB")
    print(f"按 {args.slot}px 显示时，截图里 14px 的字约 {text:.1f}px" + (f"，太小：把裁剪宽度降到 {int(14 * args.slot / MIN_TEXT) - 2 * pad}px 以内" if text < MIN_TEXT else ""))
    return 0


FONTS = re.compile(r"https://fonts\.googleapis\.com/css2\?[^\"')\s]+")


def web_fonts(urls: list, text: str) -> str:
    """下载页面用到的 Google Fonts，只含出现过的字，内嵌成 data URI。换台机器、断断续续的网络，出来的图都一样。"""
    def fetch(url: str) -> bytes:
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/140.0 Safari/537.36"}), timeout=10) as reply:
                    return reply.read()
            except (OSError, urllib.error.URLError):
                if attempt == 4:
                    raise
                time.sleep(0.5 * attempt)

    text = re.sub(r"/\*.*?\*/|<!--.*?-->", "", text, flags=re.S)
    chars, sheets = "".join(sorted({c for c in text if c.isprintable()} | {chr(n) for n in range(33, 127)})), []
    for url in dict.fromkeys(urls):
        full = f"{htmllib.unescape(url)}&text={urllib.parse.quote(chars, safe='')}"
        saved = CACHE / f"{hashlib.sha256(full.encode()).hexdigest()[:24]}.css"
        if not saved.exists():
            sheet = fetch(full).decode()
            files = list(dict.fromkeys(re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", sheet)))
            with ThreadPoolExecutor(8) as pool:
                for file, data in zip(files, pool.map(fetch, files)):
                    sheet = sheet.replace(file, f"data:font/woff2;base64,{base64.b64encode(data).decode()}")
            CACHE.mkdir(parents=True, exist_ok=True)
            saved.write_text(sheet, encoding="utf-8")
        sheets.append(saved.read_text(encoding="utf-8"))
    return "\n".join(sheets)


# 逐段文字量四件事：字号、有没有被别的元素盖住、和背后像素的对比度、是不是没换掉的占位内容。
CARD_JS = r"""
window.texts = () => {
  const out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const node = walk.currentNode, text = node.textContent.trim().replace(/\s+/g, ' '), el = node.parentElement;
    if (!text || !el || /^(SCRIPT|STYLE|TITLE|TEMPLATE)$/i.test(el.tagName) || !el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') continue;
    const range = document.createRange(); range.selectNodeContents(node);
    const svg = el.closest('svg'), zoom = svg && svg.viewBox.baseVal.width ? svg.getBoundingClientRect().width / svg.viewBox.baseVal.width : 1;
    let angle = 0, scale = 1;
    for (let e = el; e; e = e.parentElement) { const t = getComputedStyle(e).transform; if (t && t !== 'none') { const m = new DOMMatrix(t); angle += Math.atan2(m.b, m.a); scale *= Math.hypot(m.a, m.b); } }
    const style = getComputedStyle(el), size = parseFloat(style.fontSize) * zoom * scale, points = [], spots = [];
    for (const r of range.getClientRects()) {
      if (r.width < 2) continue;
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2, half = Math.max(0, r.width / 2 - Math.abs(Math.sin(angle)) * r.height / 2 - 3);
      for (const f of [-1, -.5, 0, .5, 1]) { points.push([cx + f * half, cy + f * half * Math.tan(angle)]); for (const d of [-.26, 0, .26]) spots.push([cx + f * half, cy + f * half * Math.tan(angle) + d * size]); }
    }
    // 从上往下看，遇到真正画了东西的别的元素才算被盖住；透明的画布和空容器不算
    const paints = e => e instanceof SVGElement ? !e.matches('svg,g') : e.matches('img,canvas,video') || getComputedStyle(e).backgroundImage !== 'none' || !/^(transparent|rgba\(.*, 0\))$/.test(getComputedStyle(e).backgroundColor);
    const hidden = points.filter(([x, y]) => { for (const hit of document.elementsFromPoint(x, y)) { if (hit === el || el.contains(hit) || hit.contains(el)) return false; if (paints(hit)) return true; } return true; }).length;
    out.push({ text: text.slice(0, 18), size, bold: +style.fontWeight >= 700, color: svg && el.closest('text') ? style.fill : style.color, spots, hidden, decor: !!el.closest('[data-decorative]'), todo: !!el.closest('[data-todo]') });
  }
  return out;
};
window.blank = on => { document.getElementById('__blank')?.remove(); if (on) { const s = document.createElement('style'); s.id = '__blank'; s.textContent = '*,*::before,*::after{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important}svg text,svg tspan{fill:transparent!important}'; document.head.append(s); } };
window.contrast = async (shot, list) => {
  const i = new Image(); i.src = 'data:image/png;base64,' + shot; await i.decode();
  const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0);
  const lum = p => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(p[0]) + .7152 * f(p[1]) + .0722 * f(p[2]); };
  const dot = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  return list.map(t => {
    dot.clearRect(0, 0, 1, 1); dot.fillStyle = t.color; dot.fillRect(0, 0, 1, 1); const ink = lum(dot.getImageData(0, 0, 1, 1).data);
    const all = t.spots.filter(([x, y]) => x >= 0 && y >= 0 && x < c.width && y < c.height).map(([x, y]) => { const p = g.getImageData(x, y, 1, 1).data; if (p[3] < 200) return 21; const back = lum(p); return (Math.max(ink, back) + .05) / (Math.min(ink, back) + .05); }).sort((a, b) => a - b);
    return all.length ? all[Math.ceil(all.length * .34)] ?? all.at(-1) : 21;
  });
};
"""


def canvas(text: str) -> tuple:
    match = re.fullmatch(r"(\d+)x(\d+)", text)
    if not match:
        raise argparse.ArgumentTypeError("格式是 宽x高，例如 1200x480")
    return int(match.group(1)), int(match.group(2))


def inspect_card(chrome: Chrome, width: int, height: int, slot: int) -> list:
    """返回这一版卡片的问题。slot 是它在 README 里的显示宽度。"""
    found, notes = chrome.js("texts()"), []
    if chrome.js("document.documentElement.scrollWidth > innerWidth + 1 || document.documentElement.scrollHeight > innerHeight + 1"):
        notes.append(f"内容超出 {width}×{height} 画布，边缘会被裁掉")
    broken = chrome.js("[...document.images].filter(i => i.getClientRects().length && !i.naturalWidth).map(i => i.getAttribute('src'))")
    if broken:
        notes.append(f"图片没加载出来：{'、'.join(broken)}")
    todo = [t["text"] for t in found if t["todo"]]
    if todo:
        notes.append(f"模板的占位内容还没换：「{'」「'.join(dict.fromkeys(todo[:6]))}」。换成项目里真实的内容，再删掉 data-todo")
    found = [t for t in found if not t["decor"]]
    sizes = {}
    for t in found:
        if t["size"] * slot / width < MIN_TEXT * 0.98:  # 22px 缩到手机上是 9.9px，算合格
            sizes.setdefault(round(t["size"], 1), []).append(t["text"])
    for size, texts in sorted(sizes.items()):
        notes.append(f"{size:g}px 的字在 README 里只剩 {size * slot / width:.1f}px：「{'」「'.join(texts[:3])}」。放大到 {math.ceil(MIN_TEXT * 0.98 * width / slot)}px 以上，或删掉")
    covered = [t["text"] for t in found if t["hidden"]]
    if covered:
        notes.append(f"文字被别的元素盖住或跑出画布：「{'」「'.join(covered[:4])}」")
    chrome.js("blank(true)")
    shot = base64.b64encode(chrome.shot((0, 0, width, height))).decode()
    chrome.js("blank(false)")
    ratios = chrome.js(f"contrast({json.dumps(shot)}, {json.dumps(found)})") if found else []
    for t, ratio in zip(found, ratios):
        shown = t["size"] * slot / width
        need = 3 if shown >= 24 or (t["bold"] and shown >= 18) else 4.5
        if ratio < need and not t["hidden"]:
            notes.append(f"对比度只有 {ratio:.1f}，看不清：「{t['text']}」，至少要 {need}")
    return notes


def html(args) -> int:
    source, target = Path(args.input).resolve(), Path(args.output)
    kind = image_format(target)
    themes = [t.strip() for t in args.themes.split(",") if t.strip()]
    jobs = [(target if len(themes) == 1 else target.with_name(f"{target.stem}-{t}{target.suffix}"), args.size, t, args.slot) for t in themes]
    if args.phone:  # 手机图两种主题共用一版，写成 <picture> 的第一个 <source>
        jobs.append((target.with_name(f"{target.stem}-phone{target.suffix}"), args.phone, themes[0], MOBILE))
    data = dict(pair.split("=", 1) for pair in args.set)
    target.parent.mkdir(parents=True, exist_ok=True)
    problems = 0
    with Chrome() as chrome:
        sources = [source.read_text(encoding="utf-8"), *(f.read_text(encoding="utf-8") for kind in ("*.css", "*.js") for f in sorted(source.parent.glob(kind)))]
        fonts = FONTS.findall("".join(sources))
        if fonts:  # 页面自己不联网取字体，由下面注入
            chrome.call("Network.enable")
            chrome.call("Network.setBlockedURLs", urls=["*fonts.googleapis.com*", "*fonts.gstatic.com*"])
            try:
                fonts = web_fonts(fonts, "".join(sources))
            except (OSError, urllib.error.URLError) as error:
                fonts, problems = "", 1
                print(f"  提醒  取不到 Google Fonts（{error}），用了本机字体，成品和联网时不一样。联上网重新导出")
        for file, (width, height), theme, slot in jobs:
            chrome.viewport(width, height, args.dpr, theme == "dark")
            chrome.call("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
            chrome.open(source)
            chrome.js(f"""(async () => {{ Object.assign(document.documentElement.dataset, {json.dumps({**data, 'theme': theme})});
              const s = document.createElement('style'); s.textContent = {json.dumps(fonts or '')}; document.head.append(s);
              await new Promise(r => setTimeout(r, 60)); await document.fonts.ready; await new Promise(r => setTimeout(r, 200)); }})()""")
            shots = [chrome.shot((0, 0, width, height), kind, q) for q in ({args.quality, 100} if kind == "webp" else {args.quality})]  # WebP 的 100 是无损，大片纯色时反而更小
            file.write_bytes(min(shots, key=len))
            print(f"{file}  {int(width * args.dpr)}×{int(height * args.dpr)}  {file.stat().st_size // 1024} KB")
            lost = chrome.js("[...new Set([...document.fonts].filter(f => f.status === 'error').map(f => f.family.replace(/\"/g, '')))]")
            if lost:
                print(f"  提醒  字体没加载到，用了替代字体：{'、'.join(lost)}")
            chrome.js(CARD_JS)
            chrome.viewport(width, height, 1, theme == "dark")
            for note in inspect_card(chrome, width, height, slot):
                problems += 1
                print(f"  提醒  {note}")
    if problems:
        print(f"共 {problems} 条提醒。改完重新导出，再打开图片看一遍")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("preview", help="按 GitHub 的渲染结果预览")
    p.add_argument("readme")
    p.add_argument("--out", help="输出目录，默认新建临时目录")
    p.add_argument("--slice", type=int, default=1300, help="每张切片的高度")
    p.add_argument("--full", action="store_true", help="深色也输出整页，默认只输出前两张")
    p.set_defaults(run=preview)
    c = sub.add_parser("crop", help="裁剪、遮盖、加框")
    c.add_argument("input")
    c.add_argument("output")
    c.add_argument("--rect", type=box, required=True, metavar="X,Y,W,H", help="裁剪区，单位是 CSS px")
    c.add_argument("--redact", type=box, action="append", default=[], metavar="X,Y,W,H", help="用纯色块盖住的区域，可重复；坐标以原图为准")
    c.add_argument("--fill", default="#8b8b8b", help="遮盖色")
    c.add_argument("--dpr", type=float, default=2, help="截图的设备像素比")
    c.add_argument("--slot", type=int, default=DESKTOP, help=f"在 README 里的显示宽度：整行 {DESKTOP}，两列表格 {CELL}")
    c.add_argument("--frame", help="画框底色，例如 #efeee8；不填就不加框")
    c.add_argument("--pad", type=int, default=20)
    c.add_argument("--radius", type=int, default=8)
    c.add_argument("--quality", type=int, default=88)
    c.set_defaults(run=crop)
    h = sub.add_parser("html", help="把 HTML 导出成图片")
    h.add_argument("input")
    h.add_argument("output")
    h.add_argument("--size", type=canvas, required=True, metavar="WxH")
    h.add_argument("--themes", default="light", help="light、dark 或 light,dark；页面用 :root[data-theme=dark] 区分")
    h.add_argument("--phone", type=canvas, metavar="WxH", help="另出一张给手机的 OUT-phone，例如 720x640；页面用 @media (max-width: 800px) 换排法")
    h.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="写到 <html data-KEY>，同一份源文件出多种语言时用，例如 lang=en")
    h.add_argument("--dpr", type=float, default=2)
    h.add_argument("--slot", type=int, default=DESKTOP)
    h.add_argument("--quality", type=int, default=90)
    h.set_defaults(run=html)
    args = parser.parse_args()
    for name in ("readme", "input"):
        if hasattr(args, name) and not Path(getattr(args, name)).is_file():
            sys.exit(f"找不到文件：{getattr(args, name)}")
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
