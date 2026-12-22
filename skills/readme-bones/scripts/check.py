#!/usr/bin/env python3
"""检查 README 里放到 GitHub 上会出问题的地方。

  check.py README.md [更多 .md] [--online]

错误：断链、失效锚点、会被 GitHub 删掉的标签、密钥。
提醒：居中失效、提示框失效、SVG 字体、缺 alt、重复的句子、本机路径等，需要人判断。
--online 另外检查外部链接能否打开、徽章是否正显示失败状态。

只需要 Python 3.9+。退出码：0 没有错误，1 有错误，2 参数不对。
"""
from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = r"((?:[^()\s<>]|\([^()\s]*\))+)"
BADGE = re.compile(r"shields\.io|badgen\.net|badge\.fury|badge\.svg|/badges?[/.?]|codecov\.io|coveralls|pepy\.tech|trendshift", re.I)
COMMAND = re.compile(r"^\s*(?:[$>]\s+)?(?:sudo )?(?:npm|npx|pnpm|yarn|bunx?|pip3?|pipx|uvx?|brew|cargo|go (?:install|get|run)|docker|podman|curl|wget|git clone|"
                     r"apt(?:-get)?|dnf|yum|pacman|winget|scoop|choco|irm|iwr|gem|conda|helm|kubectl|nix|dotnet|gh|make|composer|deno|python3?|node|claude|codex|/plugin)\b", re.I | re.M)
SECRETS = re.compile(r"\b(gh[opsu]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,}|AKIA(?!IOSFODNN7EXAMPLE)[0-9A-Z]{16}|xox[baprs]-\d{6,}-[A-Za-z0-9-]{12,}|AIza[0-9A-Za-z_-]{35})")
HOME = re.compile(r"(?:/home/|/Users/|[A-Z]:\\Users\\)([A-Za-z0-9._-]+)")
GENERIC = {"user", "username", "you", "yourname", "your-name", "your_name", "me", "name", "runner", "ubuntu", "root", "app", "node", "xxx", "example", "alice", "bob", "public", "shared", "..."}
TAILNET = re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b(?!/)")  # 192.168.x.x 多半是示例，这一段通常是真实的 Tailscale 地址
LEFTOVER = re.compile(r"\b(?:TODO|FIXME|TBD)\b(?=[:：]|\s*$)|(?i:lorem ipsum|coming soon|敬请期待|待补充|此处填写|\byour[_-](?:username|repo|project)\b|\[project[ _-]?name\])", re.M)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
BLOCK_TAG = re.compile(r"^ {0,3}</?(?:address|article|aside|blockquote|center|dd|details|dialog|div|dl|dt|figure|footer|form|h[1-6]|header|hr|li|main|nav|ol|p|section|summary|table|tbody|td|tfoot|th|thead|tr|ul)\b", re.I)


def blank(text: str) -> str:
    """换成等长空白，行号和偏移不变。"""
    return re.sub(r"[^\n]", " ", text)


def slug(text: str) -> str:
    """GitHub 的标题锚点。在 1015 份真实 README 的标题上核对过。"""
    out = []
    for char in text.lower():
        kind = unicodedata.category(char)
        if char == " ":
            out.append("-")
        elif char in "-\u200c\u200d" or kind[0] in "LM" or kind in ("Nd", "Nl", "Pc") or "\u24b6" <= char <= "\u24e9":
            out.append(char)
    return "".join(out)


def plain(text: str) -> str:
    """去掉行内标记，留下读者看到的字。"""
    codes = []
    text = re.sub(r"(`+)(.+?)\1", lambda m: codes.append(m.group(2).strip() if m.group(2).strip() else m.group(2)) or f"\x00{len(codes) - 1}\x00", text)
    text = re.sub(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])", "", text)
    for _ in range(2):
        text = re.sub(rf"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(\s*<?{URL}?>?[^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)
    text = re.sub(r"<!--.*?-->|</?[A-Za-z][^>]*>", "", text, flags=re.S)
    text = re.sub(r"(\*\*\*|\*\*|\*|~~)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    text = re.sub(r"(?<![\w\\])(__|_)(?=\S)(.+?)(?<=\S)\1(?!\w)", r"\2", text)
    text = html.unescape(re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", text))
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


class Doc:
    def __init__(self, path: Path):
        self.path, self.text = path, path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        self.starts = [0] + [m.end() for m in re.finditer("\n", self.text)]
        self.fences = []  # (起始偏移, 语言, 内容)
        prose, offset, fence, body_at = [], 0, None, 0
        for line in self.text.split("\n"):
            match = re.match(r"^\s*(?:>\s?)*(?:[-*+]\s+|\d+[.)]\s+)?(`{3,}|~{3,})\s*([^`\s]*)[^`]*$", line)
            if fence is None and match:
                fence, body_at = (match.group(1), match.group(2).lower(), offset), offset + len(line) + 1
                prose.append(blank(line))
            elif fence is not None:
                if match and match.group(1)[0] == fence[0][0] and len(match.group(1)) >= len(fence[0]) and not match.group(2):
                    self.fences.append((fence[2], fence[1], self.text[body_at:offset]))
                    fence = None
                prose.append(blank(line))
            else:
                prose.append(line)
            offset += len(line) + 1
        self.prose = re.sub(r"<!--.*?-->", lambda m: blank(m.group()), "\n".join(prose), flags=re.S)
        self.nocode = re.sub(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", lambda m: blank(m.group()), self.prose)
        self.headings = self._headings()
        self.anchors = self._anchors()

    def line(self, offset: int) -> int:
        low, high = 0, len(self.starts)
        while high - low > 1:
            mid = (low + high) // 2
            low, high = (mid, high) if self.starts[mid] <= offset else (low, mid)
        return low + 1

    def _headings(self) -> list:
        found = []
        # 引用块和列表项里的标题在 GitHub 上同样有锚点。
        for m in re.finditer(r"^(?:[ ]{0,3}|[ \t]*(?:[-*+]|\d+[.)])[ \t]+|(?:[ ]{0,3}>[ ]?)+)(#{1,6})[ \t]+(\S[^\n]*)$", self.prose, re.M):
            raw = re.sub(r"(?:^|[ \t]+)#+$", "", self.text[m.start(2):m.end(2)].rstrip())
            found.append((m.start(), len(m.group(1)), plain(raw)))
        for m in re.finditer(r"^(?![ ]{0,3}(?:[-*+>#|]|\d+[.)]|<))[ ]{0,3}(\S[^\n]*)\n[ ]{0,3}(=+|-{2,})[ \t]*$", self.prose, re.M):
            if "|" not in m.group(1):
                found.append((m.start(), 1 if m.group(2)[0] == "=" else 2, plain(m.group(1).rstrip())))
        for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1\s*>", self.prose, re.S | re.I):
            found.append((m.start(), int(m.group(1)), plain(m.group(2)).replace("\n", "")))
        return sorted(found)

    def _anchors(self) -> set:
        used, names = {}, set()
        for _, _, text in self.headings:
            base = slug(text)
            count = used.get(base)
            used[base] = 0 if count is None else count + 1
            names.add(base if count is None else f"{base}-{count + 1}")
        names |= {m.group(2) for m in re.finditer(r"<[a-z][^>]*\b(id|name)\s*=\s*[\"']([^\"']+)", self.prose, re.I)}
        return {n.lower() for n in names}


class Checker:
    def __init__(self, path: Path):
        self.doc, self.errors, self.warnings = Doc(path), [], []
        self.root, self.tracked = self._git(path.resolve().parent)
        self.external, self.pending = {}, set()

    @staticmethod
    def _git(folder: Path):
        def run(*args):
            result = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
            return result.stdout if result.returncode == 0 else ""
        top = run("rev-parse", "--show-toplevel").strip()
        if not top:
            return folder, None
        files = {f for f in subprocess.run(["git", "-C", top, "ls-files", "-z"], capture_output=True, text=True).stdout.split("\0") if f}
        return Path(top), files

    def error(self, offset: int, label: str, detail: str) -> None:
        self.errors.append((self.doc.line(offset), label, detail))

    def warn(self, offset: int, label: str, detail: str) -> None:
        self.warnings.append((self.doc.line(offset), label, detail))

    # ---------------------------------------------------- 链接与图片

    def references(self):
        """(偏移, 地址, 种类)，种类是 image / link / source / video。"""
        text = self.doc.nocode
        images = {m.start(2) for m in re.finditer(rf"!\[([^\]]*)\]\(\s*<?{URL}", text)}
        for m in re.finditer(rf"\]\(\s*<?{URL}>?(?:\s+[\"'(][^\n]*?[\"')])?\s*\)", text):
            yield m.start(1), m.group(1), "image" if m.start(1) in images else "link"
        for m in re.finditer(r"^[ ]{0,3}\[(?!\^)[^\]]+\]:[ \t]*<?([^\s>]+)", text, re.M):
            yield m.start(1), m.group(1), "link"
        for tag in re.finditer(r"<(a|img|source|video)\b[^>]*>", text, re.I):
            for m in re.finditer(r"\b(href|src|srcset)\s*=\s*[\"']([^\"']+)", tag.group(), re.I):
                kind = {"a": "link", "img": "image", "source": "source", "video": "video"}[tag.group(1).lower()]
                yield tag.start() + m.start(2), m.group(2).split(" ")[0] if m.group(1).lower() == "srcset" else m.group(2), kind

    def check_links(self) -> None:
        docs, self.assets = {}, {}
        for offset, url, kind in self.references():
            url = html.unescape(url)
            if re.match(r"https?://", url, re.I):
                self.external.setdefault(url, (offset, kind))
                continue
            if kind == "video" or re.match(r"[a-z][a-z0-9+.-]*:|//", url, re.I):
                continue  # 仓库内的视频由 check_markup 统一报
            target, _, anchor = url.partition("#")
            target, anchor = urllib.parse.unquote(target.split("?")[0]), urllib.parse.unquote(anchor)
            path = self.doc.path.resolve() if not target else (self.root / target.lstrip("/") if target.startswith("/") else self.doc.path.resolve().parent / target)
            path = Path(os.path.normpath(path))
            if target:
                try:
                    inside = path.relative_to(self.root.resolve())
                except ValueError:
                    continue  # ../../issues 这类 GitHub 页面链接
                if not path.exists():
                    self.error(offset, "断链", url)
                    continue
                if not self._exact_case(inside):
                    self.error(offset, "大小写不符", f"{url}（GitHub 区分大小写）")
                self._check_tracked(offset, url, inside, path)
                if kind in ("image", "source"):
                    self.assets.setdefault(path, offset)
            if anchor and (not target or path.suffix.lower() in (".md", ".markdown")):
                if path not in docs:
                    docs[path] = self.doc if not target else Doc(path)
                name = anchor.lower().removeprefix("user-content-")
                if name not in docs[path].anchors and name not in ("readme", "top") and not re.fullmatch(r"l\d+(-l\d+)?", name):
                    self.error(offset, "锚点失效", url + self._suggest(name, docs[path].anchors))

    @staticmethod
    def _suggest(name: str, anchors: set) -> str:
        key = re.sub(r"[-_]", "", name)
        close = [a for a in anchors if re.sub(r"[-_]", "", a) == key]
        return f"，应为 #{close[0]}" if close else ""

    def _exact_case(self, inside: Path) -> bool:
        folder = self.root
        for part in inside.parts:
            if part not in os.listdir(folder):
                return False
            folder = folder / part
        return True

    def _check_tracked(self, offset: int, url: str, inside: Path, path: Path) -> None:
        if self.tracked is None or path.is_dir() or inside.as_posix() in self.tracked:
            return
        ignored = subprocess.run(["git", "-C", str(self.root), "check-ignore", "-q", str(path)]).returncode == 0
        if ignored:
            self.error(offset, "被 git 忽略", f"{url}（本地有，推上去就断）")
        else:
            self.pending.add(url)

    def check_images(self) -> None:
        text = self.doc.nocode
        for m in re.finditer(r"!\[\s*\]\(", text):
            self.warn(m.start(), "缺 alt", "图片没有替代文字")
        for m in re.finditer(r"<img\b[^>]*>", text, re.I):
            if not re.search(r"\balt\s*=", m.group(), re.I):
                self.warn(m.start(), "缺 alt", "图片没有替代文字；纯装饰的写 alt=\"\"")
        for m in re.finditer(r"<picture\b.*?</picture>", text, re.S | re.I):
            media = re.findall(r"prefers-color-scheme:\s*(\w+)", m.group())
            if media and "dark" not in media:
                self.warn(m.start(), "兜底图", "只给浅色写了 <source>，说明 <img> 是深色版；不支持 <picture> 的地方会在白底上看不清。<img> 放浅色版")
            order = [("max-width" in v, "prefers-color-scheme" in v) for v in re.findall(r"<source\b[^>]*?\bmedia\s*=\s*[\"']([^\"']*)", m.group(), re.I)]
            if any(narrow and scheme for narrow, scheme in order):
                self.warn(m.start(), "手机图串到桌面", "max-width 和 prefers-color-scheme 写在同一个 media 里，用户在 GitHub 手动选过主题时，桌面也会显示手机图；手机图只做一版，单独写 (max-width: 600px)")
            elif (True, False) in order and (False, True) in order and order.index((True, False)) > order.index((False, True)):
                self.warn(m.start(), "手机图不生效", "深色手机会先匹配到桌面的深色图；把 (max-width: 600px) 那条 <source> 移到最前")
        for path, offset in self.assets.items():
            size, name = path.stat().st_size, path.name
            if size > 5_000_000:
                self.warn(offset, "图片过大", f"{name} {size / 1e6:.1f} MB")
            if path.suffix.lower() != ".svg":
                continue
            source = path.read_text(encoding="utf-8", errors="replace")
            if re.search(r"<text\b", source) and not re.search(r"data:(?:application/)?(?:x-)?font|data:application/octet-stream", source):
                self.warn(offset, "SVG 字体", f"{name} 里的 <text> 用访客机器上的字体，可能溢出或错位；转成路径，或导出 WebP")
            if "prefers-color-scheme" in source:
                self.warn(offset, "SVG 主题", f"{name} 跟随系统主题，和用户在 GitHub 选的主题可能相反；改用 <picture> 给两个文件")
            if re.search(r"(?:href|src)\s*=\s*[\"']https?://|@import|url\(\s*[\"']?https?:", source):
                self.warn(offset, "SVG 外链", f"{name} 引用了外部资源，GitHub 上不会加载")

    # ---------------------------------------------------- GitHub 会改掉的写法

    def check_markup(self) -> None:
        text = self.doc.nocode
        for m in re.finditer(r"<(iframe|script|style)\b", text, re.I):
            self.error(m.start(), "标签无效", f"GitHub 不支持 <{m.group(1).lower()}>")
        for m in re.finditer(r"<video\b[^>]*>", text, re.I):
            if not re.search(r"user-attachments|user-images\.githubusercontent", m.group()):
                self.error(m.start(), "视频不显示", "GitHub 只播放上传到 user-attachments 的视频；仓库里的 mp4 改成动态 WebP、GIF 或封面图加链接")
        seen = set()
        for m in re.finditer(r"<(?:font|center)\b|<[a-z][^>]*\s(style|class|bgcolor)\s*=", text, re.I):
            what = m.group(1) or m.group().strip("<").lower()
            if what not in seen:
                seen.add(what)
                self.warn(m.start(), "会被去掉", f"{what} 在 GitHub 上不起作用；对齐用 align，宽度用 width")
        for m in re.finditer(r"<p\b[^>]*\balign\s*=[^>]*>(.*?)</p\s*>", text, re.S | re.I):
            if re.search(r"\n[ \t]*\n", m.group(1)):
                self.warn(m.start(), "居中失效", "<p align> 里有空行，后面的 Markdown 不会居中；换成 <div align=\"center\">")
        for m in re.finditer(r"(?<![(<\"'=\w/])https?://[A-Za-z0-9._~:/?#\[\]@!$&'*+,;=%-]+(?=[\u3000-\u303f\uff00-\uffef\u3400-\u9fff])", text):
            self.warn(m.start(), "链接粘连", "裸链接紧跟中文或全角标点会被 GitHub 一起吞进 URL；用 <http://...> 包起来")
        self._check_html_blocks()
        self._check_alerts()
        self._check_tables()

    def _check_html_blocks(self) -> None:
        start, block = 0, []
        for line in self.doc.nocode.split("\n") + [""]:
            if block or BLOCK_TAG.match(line):
                if line.strip():
                    block.append((start, line))
                else:
                    for offset, content in block:
                        m = re.search(r"!?\[[^\]\n]+\]\([^)\s]+\)|(?<!\*)\*\*[^*\s][^*\n]*\*\*(?!\*)", re.sub(r"<[^>]*>", lambda t: blank(t.group()), content))
                        if m:
                            self.warn(offset + m.start(), "Markdown 没解析", f"{m.group()[:40]} 夹在 HTML 块里，会原样显示；前后空一行，或改用 HTML 标签")
                            break
                    block = []
            start += len(line) + 1

    def _check_alerts(self) -> None:
        text, spots = self.doc.nocode, []
        details = [(m.start(), m.end()) for m in re.finditer(r"<details\b.*?</details\s*>", text, re.S | re.I)]
        for m in re.finditer(r"^([ \t]*)(>[ \t]*)+\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", text, re.M | re.I):
            spots.append(m.start())
            if len(m.group(1)) >= 2 or any(a < m.start() < b for a, b in details):
                self.warn(m.start(), "提示框失效", f"[!{m.group(3).upper()}] 放在列表或 <details> 里只会显示成普通引用")
        if len(spots) > 2:
            self.warn(spots[2], "提示框太多", f"共 {len(spots)} 个；GitHub 建议每篇一到两个")

    def _check_tables(self) -> None:
        lines, offset = self.doc.prose.split("\n"), 0
        split = lambda row: re.split(r"(?<!\\)\|", re.sub(r"^\s*\||(?<!\\)\|\s*$", "", row))  # noqa: E731
        width = None
        for index, line in enumerate(lines):
            if width is None and index and "|" in lines[index - 1] and re.fullmatch(r"\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*", line) and len(split(line)) == len(split(lines[index - 1])):
                width = len(split(line))
            elif width is not None:
                if not line.strip() or "|" not in line:
                    width = None
                elif any(cell.strip() for cell in split(line)[width:]):
                    self.warn(offset, "表格错位", "这一行的单元格比表头多，多出的会被丢掉；代码里的 | 要写成 \\|")
            offset += len(line) + 1

    # ---------------------------------------------------- 内容

    def check_content(self) -> None:
        doc = self.doc
        for m in SECRETS.finditer(doc.text):
            self.error(m.start(), "疑似密钥", m.group()[:8] + "…")
        paths = {}
        for m in HOME.finditer(doc.text):
            if m.group(1).lower() not in GENERIC and not m.group(1).startswith("your"):
                paths.setdefault(m.group(), m.start())
        for found, offset in paths.items():
            self.warn(offset, "本机路径", found)
        for m in TAILNET.finditer(doc.text):
            self.warn(m.start(), "内网地址", f"{m.group()} 像是真实的 Tailscale 地址")
        for m in LEFTOVER.finditer(doc.prose):
            self.warn(m.start(), "没写完", m.group())
        tops = [h for h in doc.headings if h[1] == 1]
        first_h2 = next((h[0] for h in doc.headings if h[1] == 2), len(doc.nocode))
        has_hero_image = bool(re.search(r"<(?:picture|img)\b|!\[[^\]]*\]\(", doc.nocode[:first_h2], re.I))
        if not tops and not has_hero_image:
            self.warn(0, "没有一级标题", "页面大纲和搜索结果里会缺项目名；可以用 # 项目名 或顶部 <picture> 横幅")
        elif len(tops) > 1:
            self.warn(tops[1][0], "一级标题过多", f"共 {len(tops)} 个，章节用 ##")
        marked = [h for h in doc.headings if EMOJI.search(h[2])]
        if len(doc.headings) >= 4 and len(marked) * 2 >= len(doc.headings):
            self.warn(marked[0][0], "标题 emoji", f"{len(doc.headings)} 个标题里有 {len(marked)} 个带 emoji")
        for offset, language, body in doc.fences:
            if language in ("bash", "sh", "shell", "zsh") and re.search(r"^\s*\$ ", body, re.M):
                self.warn(offset, "命令带提示符", "复制按钮会连 $ 一起复制；去掉 $，要展示输出就用 console 或 text")
        for m in re.finditer(r"<su[bp]\b[^>]*>(.*?)</su[bp]>", doc.nocode, re.S | re.I):
            words = plain(m.group(1))
            if len(re.findall(r"[\u3400-\u9fff]", words)) > 40 or len(re.findall(r"[A-Za-z]{2,}", words)) > 25:
                self.warn(m.start(), "小字太长", f"<sub> 只有 12px：「{re.sub(chr(92) + 's+', ' ', words).strip()[:22]}…」。重要的话用正文字号")
        self._check_repeats()
        self._check_translations()

    def _check_translations(self) -> None:
        """README.md 和 README.en.md 这类同目录的语言版本，章节、代码块、配图的数量应当一致，并且互相能点过去。"""
        pattern = re.compile(r"readme(?:[._-][a-z]{2}(?:[-_][a-z]{2,4})?)?\.md", re.I)
        here = self.doc.path.resolve()
        if not pattern.fullmatch(here.name):
            return
        count = lambda doc: {"章节": sum(h[1] == 2 for h in doc.headings), "代码块": len(doc.fences), "配图": len(re.findall(r"<img\b|!\[", doc.nocode))}  # noqa: E731
        linked = {url.split("#")[0].split("/")[-1] for _, url, kind in self.references() if kind == "link"}
        for other in sorted(here.parent.iterdir()):
            if other.name == here.name or not pattern.fullmatch(other.name):
                continue
            mine, theirs = count(self.doc), count(Doc(other))
            gaps = [f"{k} {mine[k]} 对 {theirs[k]}" for k in mine if mine[k] != theirs[k]]
            if gaps:
                self.warn(0, "语言版本不同步", f"和 {other.name} 相比：{'，'.join(gaps)}")
            if other.name not in linked:
                self.warn(0, "没有语言入口", f"开头放一个到 {other.name} 的链接")

    def _check_repeats(self) -> None:
        """同一段话出现在不同的行。图片的 alt 也算，横幅里的字通常和它一致。"""
        rows = []
        for number, line in enumerate(self.doc.prose.split("\n"), 1):
            alts = " ".join(m.group(1) or m.group(2) or "" for m in re.finditer(r"\balt\s*=\s*\"([^\"]*)\"|!\[([^\]]*)\]", line))
            for text in (plain(line), alts):
                tokens = re.findall(r"[\u3400-\u9fff]|[A-Za-z0-9_./-]+", re.sub(r"https?:\S+|\w+=\"[^\"]*\"", " ", text))
                if len(tokens) >= 8:
                    rows.append((number, [t.lower() for t in tokens], tokens))
        size, places = 8, defaultdict(list)
        for row, (_, keys, _) in enumerate(rows):
            for at in range(len(keys) - size + 1):
                places[tuple(keys[at:at + size])].append((row, at))
        found = {}
        for spots in places.values():
            (row, at), rest = spots[0], [s for s in spots[1:] if rows[s[0]][0] != rows[spots[0][0]][0]]
            if not rest or len(spots) > 12:
                continue
            end = size
            while all(at + end < len(rows[row][1]) and a + end < len(rows[r][1]) and rows[r][1][a + end] == rows[row][1][at + end] for r, a in rest):
                end += 1
            text = re.sub(r"(?<=[\u3400-\u9fff]) (?=[\u3400-\u9fff])", "", " ".join(rows[row][2][at:at + end]))
            weight = len(re.findall(r"[\u3400-\u9fff]", text)) + 2 * len(re.findall(r"[A-Za-z]{2,}", text))
            lines = tuple(sorted({rows[row][0], *(rows[r][0] for r, _ in rest)}))
            if weight >= 16 and lines[-1] - lines[0] > 2 and weight > found.get(lines, (0,))[0]:
                found[lines] = (weight, text)
        for lines, (_, text) in sorted(found.items(), key=lambda item: -item[1][0])[:3]:
            self.warn(self.doc.starts[lines[0] - 1], "重复", f"「{text[:36]}{'…' if len(text) > 36 else ''}」在 L{'、L'.join(map(str, lines))}")

    # ---------------------------------------------------- 联网

    def check_online(self) -> None:
        def fetch(item):
            url, (offset, kind) = item
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 readme-bones", "Accept": "*/*"})
            for attempt in range(2):
                try:
                    with urllib.request.urlopen(request, timeout=20) as reply:
                        return offset, url, kind, reply.status, reply.read(60_000).decode("utf-8", "replace") if BADGE.search(url) else ""
                except urllib.error.HTTPError as error:
                    return offset, url, kind, error.code, ""
                except Exception as error:  # noqa: BLE001 超时、证书、DNS 都归为没法确认
                    reason = type(error).__name__
            return offset, url, kind, reason, ""

        for offset, _, body in self.doc.fences:  # 安装命令里的地址写错，比正文断链更伤人
            for m in re.finditer(r"https?://[\w\[][^\s\"'<>|)\\]+|(?<=skills add )[\w.-]+/[\w.-]+", body):
                url = m.group().rstrip(".,;，。；")
                self.external.setdefault(url if "://" in url else f"https://github.com/{url}", (offset, "code"))
        skip = re.compile(r"https?://(?:localhost|127\.|0\.0\.0\.0|(?:[\w-]+\.)*example\.(?:com|org)|github\.com/(?:owner|user|your|you|org)[\w-]*/|\[|.*[<{$])", re.I)
        unknown = []
        with ThreadPoolExecutor(12) as pool:
            for offset, url, kind, status, body in pool.map(fetch, [i for i in self.external.items() if not skip.match(i[0])]):
                if status in (404, 410):
                    self.error(offset, "外链失效", f"{status} {url}")
                elif status != 200:
                    unknown.append(f"{status} {url}")
                elif body:
                    state = re.search(r">\s*(failing|failure|error|not found|invalid|no status|unknown|inaccessible|repo not found[^<]*)\s*<", body, re.I)
                    if state:
                        self.warn(offset, "徽章异常", f"正显示 {state.group(1)}：{url}")
        for item in unknown[:8]:
            print(f"  没法确认  {item}")

    # ---------------------------------------------------- 输出

    def report(self) -> int:
        doc = self.doc
        first = next(((o, b) for o, _, b in doc.fences if COMMAND.search(b)), None)
        images = [r for r in self.references() if r[2] == "image"]
        badges = [r for r in images if BADGE.search(r[1])]
        facts = [f"章节 {sum(h[1] == 2 for h in doc.headings)}", f"配图 {len(images) - len(badges)}", f"徽章 {len(badges)}"]
        if first:
            count = len([row for row in first[1].split("\n") if row.strip() and not row.strip().startswith("#")])
            facts.append(f"第一个命令块在 L{doc.line(first[0])}，{count} 行")
            if count > 3:
                self.warn(first[0], "命令太多", f"第一次运行要敲 {count} 行；能合并就合并，其余写成后续步骤")
        print(f"{doc.path}  " + " · ".join(facts))
        for title, items in (("错误", self.errors), ("提醒", self.warnings)):
            for line, label, detail in sorted(set(items)):
                print(f"  {title}  L{line:<4} {label}  {detail}")
        if self.pending:
            print(f"  备注  {len(self.pending)} 个引用到的文件还没提交，推送时一起带上：{'、'.join(sorted(self.pending)[:4])}{' 等' if len(self.pending) > 4 else ''}")
        print(f"  {len(set(self.errors))} 个错误，{len(set(self.warnings))} 条提醒")
        return len(self.errors)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--online", action="store_true", help="检查外部链接和徽章状态")
    args = parser.parse_args()
    missing = [str(f) for f in args.files if not f.is_file()]
    if missing:
        parser.error("找不到文件：" + "、".join(missing))
    failed = 0
    for path in args.files:
        checker = Checker(path)
        checker.check_links()
        checker.check_images()
        checker.check_markup()
        checker.check_content()
        if args.online:
            checker.check_online()
        failed += checker.report()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
