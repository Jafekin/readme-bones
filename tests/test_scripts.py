"""python3 -m unittest discover tests

check.py 的用例不联网。render.py 的用例需要本机有 Chrome，没有就跳过；preview 需要联网，这里不测。
"""
import importlib.util
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills/readme-bones/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check, render = load("check"), load("render")


class Check(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.addCleanup(self.folder.cleanup)

    def run_on(self, text, **files):
        for name, body in files.items():
            path = self.root / name.replace("__", "/").replace("_dot_", ".")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        readme = self.root / "README.md"
        readme.write_text(text, encoding="utf-8")
        checker = check.Checker(readme)
        for step in (checker.check_links, checker.check_images, checker.check_markup, checker.check_content):
            step()
        return {e[1] for e in checker.errors}, {w[1] for w in checker.warnings}

    def test_slug_matches_github(self):
        for title, anchor in {
            "Q & A": "q--a", "🚀 快速开始": "-快速开始", "常见问题（FAQ）": "常见问题faq", "A_B snake_case": "a_b-snake_case",
            "`npm install` — fast!": "npm-install--fast", ":rocket: 开始": "rocket-开始", "[链接](x.md) 和 **粗体**": "链接-和-粗体",
        }.items():
            self.assertEqual(check.slug(check.plain(title)), anchor, title)

    def test_clean_readme_has_no_findings(self):
        errors, warnings = self.run_on("# 名字\n\n一句话。\n\n## 安装\n\n```bash\nnpm i x\n```\n\n看[安装](#安装)和[许可](LICENSE)。\n", LICENSE="MIT")
        self.assertEqual((errors, warnings), (set(), set()))

    def test_links_and_anchors(self):
        text = "# A\n\n## B b\n\n[ok](#b-b) [bad](#nope) [file](missing.md) [deep](docs.md#gone) [page](../../issues) [web](https://example.com)\n"
        errors, _ = self.run_on(text, docs_dot_md="# X\n")
        self.assertEqual(errors, {"断链", "锚点失效"})

    def test_links_inside_code_are_ignored(self):
        errors, _ = self.run_on("# A\n\n```md\n[x](missing.md)\n```\n\n`[y](gone.md)`\n")
        self.assertEqual(errors, set())

    def test_heading_in_list_and_duplicate(self):
        errors, _ = self.run_on("# A\n\n- ### 项目\n\n## 项目\n\n[1](#项目) [2](#项目-1)\n")
        self.assertEqual(errors, set())

    def test_markup_github_drops(self):
        text = ('# A\n\n<video src="docs/demo.mp4"></video>\n\n<iframe src="x"></iframe>\n\n<p align="center">\n\n**x**\n\n</p>\n\n'
                "<details>\n<summary>s</summary>\n\n> [!NOTE]\n> 看不见\n\n</details>\n\n<div>\n**没空行**\n</div>\n\n| a | b |\n|---|---|\n| `c|d` | e |\n")
        errors, warnings = self.run_on(text)
        self.assertEqual(errors, {"视频不显示", "标签无效"})
        self.assertLessEqual({"居中失效", "提示框失效", "Markdown 没解析", "表格错位"}, warnings)

    def test_svg_and_picture(self):
        text = ('# A\n\n<img src="a.svg" alt="x">\n\n<picture><source media="(prefers-color-scheme: light)" srcset="a.svg"><img src="a.svg" alt="y"></picture>\n')
        _, warnings = self.run_on(text, a_dot_svg='<svg xmlns="http://www.w3.org/2000/svg"><style>@media (prefers-color-scheme: dark){}</style><text>hi</text></svg>')
        self.assertLessEqual({"SVG 字体", "SVG 主题", "兜底图"}, warnings)

    def test_phone_images(self):
        phone, dark, both = ('<source media="%s" srcset="a.webp">' % m for m in ("(max-width: 600px)", "(prefers-color-scheme: dark)", "(max-width: 600px) and (prefers-color-scheme: dark)"))
        page = '# A\n\n<picture>%s<img src="a.webp" alt="x"></picture>\n'
        for sources, label in ((phone + dark, None), (dark + phone, "手机图不生效"), (both + phone + dark, "手机图串到桌面")):
            _, warnings = self.run_on(page % sources, a_dot_webp="x")
            self.assertEqual(warnings & {"手机图不生效", "手机图串到桌面"}, {label} - {None}, sources)

    def test_translations_stay_in_sync(self):
        body = "# A\n\n[%s](%s)\n\n## 安装\n\n```bash\nnpm i x\n```\n"
        _, warnings = self.run_on(body % ("English", "README.en.md"), README_dot_en_dot_md=body % ("中文", "README.md"))
        self.assertEqual(warnings, set())
        _, warnings = self.run_on(body % ("安装", "#安装"), README_dot_en_dot_md=body % ("中文", "README.md") + "\n## More\n")
        self.assertEqual(warnings, {"语言版本不同步", "没有语言入口"})

    def test_repeats_secrets_and_paths(self):
        line = "把一个文件夹的 Markdown 变成可以搜索和编辑的知识库"
        token = "ghp_" + "a1B2" * 9
        errors, warnings = self.run_on(f"# A\n\n{line}。\n\n## 功能\n\n说明文字。\n\n{line}，还能分享。\n\n`{token}` 在 /home/zhangsan/x\n")
        self.assertIn("疑似密钥", errors)
        self.assertLessEqual({"重复", "本机路径"}, warnings)

    def test_ignored_asset_is_an_error(self):
        subprocess.run(["git", "init", "-q", self.root], check=True)
        errors, warnings = self.run_on("# A\n\n![图](out/a.png) ![图](new.png)\n", out__a_dot_png="x", new_dot_png="x", _dot_gitignore="out/\n")
        self.assertIn("被 git 忽略", errors)
        self.assertNotIn("new.png", " ".join(warnings))

    def test_autolink_cjk_and_hero_without_h1(self):
        errors, warnings = self.run_on("# A\n\n打开 http://127.0.0.1:4173，用 admin 登录。\n")
        self.assertEqual(errors, set())
        self.assertIn("链接粘连", warnings)
        errors, warnings = self.run_on("# A\n\n打开 <http://127.0.0.1:4173>，用 admin 登录。\n")
        self.assertEqual((errors, warnings), (set(), set()))
        errors, warnings = self.run_on('<p align="center"><picture><img src="b.webp" alt="X"></picture></p>\n\n## 安装\n', b_dot_webp="x")
        self.assertEqual(errors, set())
        self.assertNotIn("没有一级标题", warnings)
        _, warnings = self.run_on("## 安装\n")
        self.assertIn("没有一级标题", warnings)


def png(width, height):
    rows = b"".join(b"\0" + b"".join(bytes((x % 256, y % 256, 90)) for x in range(width)) for y in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def has_chrome():
    try:
        return bool(render.find_chrome())
    except SystemExit:
        return False


@unittest.skipUnless(has_chrome(), "本机没有 Chrome")
class Render(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "render.py"), *map(str, args)], capture_output=True, text=True)

    def test_crop_and_html(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "in.png").write_bytes(png(1200, 600))
            done = self.run_cli("crop", root / "in.png", root / "out.webp", "--rect", "0,0,600,300", "--slot", "391", "--redact", "10,10,50,20")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("9.1px，太小", done.stdout)
            self.assertEqual((root / "out.webp").read_bytes()[8:12], b"WEBP")
            self.assertNotEqual(self.run_cli("crop", root / "in.png", root / "x.webp", "--rect", "0,0,9000,300").returncode, 0)
            (root / "b.html").write_text('<!doctype html><body style="margin:0"><b style="font-size:80px">A</b><i style="font-size:10px">tiny</i><span data-decorative style="font-size:10px">chrome</span>', encoding="utf-8")
            done = self.run_cli("html", root / "b.html", root / "b.webp", "--size", "1280x320", "--themes", "light,dark")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((root / "b-light.webp").exists() and (root / "b-dark.webp").exists())
            self.assertIn("「tiny」", done.stdout)
            self.assertNotIn("chrome", done.stdout)

    def test_card_checks(self):
        page = ('<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff;color:#111;font:30px sans-serif">'
                '<p style="color:#ddd">faint words</p><p>under a box</p><div style="position:absolute;left:0;top:90px;width:900px;height:60px;background:#0a0"></div>'
                '<p style="margin-top:60px" data-todo>placeholder</p><p>all good here</p><img src="nope.webp" width="40" height="40">')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "c.html").write_text(page, encoding="utf-8")
            done = self.run_cli("html", root / "c.html", root / "c.webp", "--size", "1200x480", "--phone", "720x640", "--set", "lang=en")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((root / "c.webp").exists() and (root / "c-phone.webp").exists())
            for expected in ("看不清：「faint words」", "盖住或跑出画布：「under a box」", "占位内容还没换：「placeholder」", "图片没加载出来：nope.webp"):
                self.assertIn(expected, done.stdout)
            self.assertNotIn("all good here", done.stdout)

    def test_templates_pass_their_own_checks(self):
        """每个模板按自己注释里写的命令导出，除了占位内容不应有别的提醒。"""
        cards = SCRIPTS.parent / "assets/cards"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(cards, root / "src")
            for name in ("before", "after"):
                (root / f"src/{name}.webp").write_bytes(png(600, 800))
            for source in sorted((root / "src").glob("*.html")):
                size, phone = re.search(r"--size (\d+x\d+) .*?--phone (\d+x\d+)", source.read_text(encoding="utf-8")).groups()
                done = self.run_cli("html", source, root / f"{source.stem}.webp", "--size", size, "--themes", "light,dark", "--phone", phone)
                self.assertEqual(done.returncode, 0, done.stderr)
                notes = [line for line in done.stdout.split("\n") if "提醒  " in line and "占位内容" not in line and "字体" not in line and "Google Fonts" not in line]
                self.assertEqual(notes, [], source.name)


if __name__ == "__main__":
    unittest.main()
