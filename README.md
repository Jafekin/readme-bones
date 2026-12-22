<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/hero-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.webp">
    <img src="assets/readme/hero-light.webp" width="100%" alt="用骨头拼成的 README。README Bones：先搭骨架，再谈好看。">
  </picture>
</p>

<p align="center">
  <a href="#安装"><b>安装</b></a> ·
  <a href="#效果">效果</a> ·
  <a href="#它怎么做">它怎么做</a> ·
  <a href="#规则从哪来">规则从哪来</a> ·
  <a href="#单独用脚本">单独用脚本</a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/Jafekin/readme-bones/actions/workflows/tests.yml"><img src="https://github.com/Jafekin/readme-bones/actions/workflows/tests.yml/badge.svg" alt="测试状态"></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-0B2A33" alt="需要 Python 3.9 以上">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0B2A33" alt="MIT 许可"></a>
</p>

<h3 align="center">重做 GitHub README 的 agent skill：排内容，配图，再按 GitHub 的真实排版检查。</h3>

<p align="center">
  规则来自 790 份 README 的对照。图从每个项目自己身上取材，不套同一个模板。<br>
  不写 API 文档和更新日志。做图和预览需要本机有 Chrome。
</p>

## 安装

```bash
npx skills add Jafekin/readme-bones
```

Claude Code、Codex、Cursor 等支持 skill 的 agent 都能装。然后在你的项目里说：

```text
用 readme-bones 重做这个仓库的 README，
先给我看预览，不要提交。
```

只要其中一部分也行：

| 想要什么 | 这样说 |
|---|---|
| 只要一张图 | 用 readme-bones 做一张首图，README 不要动。 |
| 只挑毛病 | 用 readme-bones 审查这份 README，列出问题，不要改。 |
| 嫌太长 | 用 readme-bones 精简 README，删掉的内容搬进 `docs/`。 |

## 效果

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/compare-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/compare-dark.webp">
    <img src="assets/readme/compare-light.webp" width="100%" alt="同一个仓库的两份 README。之前：大段特性说明和目录树。之后：红笔改稿的首图、一句话、一行安装、改写前后的对照表。">
  </picture>
</p>

同一个仓库的[之前](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/README.md)和[之后](examples/ccf-academic-writing/README.md)。动手的是一个没有任何背景信息的新 Claude Code 会话（Opus 5.6），要求就是上面那句话，约 30 分钟做完。成品没有人工修改，放进这个仓库时只把站内链接换成了完整地址。

它没有照抄旧文，而是对着代码核了一遍，查出旧 README 的几处错误：规则写着「九大类」，实际是七类；PPT 备注的定位标签写错了；推荐的 CI 命令永远查不到东西。

## 它怎么做

**先看装起来要多久，再定顺序。** 一行命令就能装的，安装放在最前面；要部署的，先拿出证据，再讲怎么装。

**证据只选一样。** 命令行工具放一条命令和输出，应用放裁好的截图，生成类工具放前后对比，主打性能的放不超过五根柱子。

**图从项目自己身上来。** 下面是给作者另外四个仓库画的首图样稿：

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-dino.webp" width="100%" alt="一块蓝色的 16×2 LCD 屏幕，上面是点阵字 DINO LCD RUNNER 和一只恐龙">
      <p><b><a href="https://github.com/Jafekin/dino">dino</a>，单片机小游戏。</b>整张图就是它的屏幕，恐龙的点阵取自游戏源码。</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-font-agent.webp" width="100%" alt="一张黑色拓片，上面是甲骨文的山、木、日、月，下面对着今天的字">
      <p><b><a href="https://github.com/Jafekin/font_agent">font_agent</a>，古文字识别。</b>它处理的是古籍图像，就画一张拓片。</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-alphameow.webp" width="100%" alt="木色棋盘上，一枚写着喵的棋子长着猫耳朵，正在走一步棋">
      <p><b><a href="https://github.com/Jafekin/AlphaMeow">AlphaMeow</a>，象棋机器人。</b>名字里有猫，棋子就长出耳朵。</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-colab-mcp.webp" width="100%" alt="一条橙色的进程线穿过写着 timeout 的虚线继续往前，标着 status=running">
      <p><b><a href="https://github.com/Jafekin/colab-mcp">colab-mcp</a>，远程终端。</b>超时之后进程还在，图里只画这一件事。</p>
    </td>
  </tr>
</table>

**每张图三个版本。** 桌面浅色、桌面深色，手机上另排一版。缩到手机宽度后看不清的字、对比度不够的颜色、被盖住的文字，导出时都会报出来。

**交付前先自己看一遍。** 它按 GitHub 的排版截出桌面和手机的每一屏，逐张看过再给你。提交和推送等你开口。

## 规则从哪来

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/bars-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/bars-dark.webp">
    <img src="assets/readme/bars-light.webp" width="100%" alt="爆火项目和普通项目的对比。有一张大图：81% 对 61%。第一条命令只有一行：48% 对 35%。图片分深浅两版：44% 对 11%。开头有一行导航：39% 对 21%。">
  </picture>
</p>

2026-12-22 用 GitHub 接口取了三组项目：爆火的（2025 年 9 月以后创建，星数最高的一批）、历史高星的、同期普通的，去重后 790 个。命令那一项只算有命令的项目。

有些常见的说法，数据并不支持：

| 常听到的 | 实际上 |
|---|---|
| 安装命令必须放进首屏 | 爆火和普通项目都只有约 11% 做到。例外是 skill，爆火的里有 20% |
| README 越短越好 | 爆火项目的中位数是 1945 词，普通项目是 1117 词 |
| 徽章别超过 5 个 | 超过 6 个的，爆火项目占 43%，普通项目占 7% |
| 首图做成细长的横幅 | 爆火项目首图的宽高比中位数是 1.78，接近 16:9 |

这些是相关，不是因果，照着做不会让项目变火。完整数据在 [research/](research)，取舍的理由在[依据](skills/readme-bones/references/evidence.md)。

另一半规则来自实测。例如手机图和深色图写进同一个 `media`，用户在 GitHub 手动选了深色之后，桌面也会显示成手机图。这类坑都记在 [GitHub 上的实际行为](skills/readme-bones/references/github.md)里，不装 skill 也值得翻一遍。

## 单独用脚本

不用 agent 也能跑，只要 Python 3.9+，没有第三方依赖：

```bash
git clone https://github.com/Jafekin/readme-bones.git
python3 readme-bones/skills/readme-bones/scripts/check.py README.md
```

会看到这样的结果（节选）：

```text
README.md  章节 8 · 配图 8 · 徽章 4 · 第一个命令块在 L84，6 行
  提醒  L4    重复  「以 Markdown 源文件为中心的自托管知识库」在 L4、L24
  提醒  L84   命令太多  第一次运行要敲 6 行；能合并就合并，其余写成后续步骤
  提醒  L93   链接粘连  裸链接紧跟中文或全角标点会被 GitHub 一起吞进 URL；用 <http://...> 包起来
```

| 命令 | 做什么 |
|---|---|
| `check.py README.md --online` | 再检查外链、徽章状态和安装命令里的地址 |
| `render.py preview README.md` | 按 GitHub 的排版截出桌面浅色、深色和手机的每一屏 |
| `render.py html 图.html 图.webp` | 把 HTML 画的图导出成深色、浅色、手机三版，并检查能不能看清 |
| `render.py crop 原图 输出` | 从截图里裁一块，用纯色盖住隐私，加框 |

完整参数见各自的 `--help`。`render.py` 需要 Chrome、Chromium 或 Edge。

锚点规则在 23,978 个真实标题上核对过，认得出 99.8%，报出的失效锚点没有误报。

## 边界

- `preview` 会把 README 正文发给 GitHub 的渲染接口，本地图片不上传。`check.py` 只在加了 `--online` 时联网。
- 导出图片时会下载 Google Fonts，缓存在 `~/.cache/readme-bones`。
- Mermaid 图在预览里只占个位置。
- skill 的说明是中文写的，做出来的 README 用什么语言跟着你的项目走。
- 卸载用 `npx skills remove readme-bones`，再删掉上面那个缓存目录。

## 参与开发

```bash
python3 -m unittest discover -s tests
```

没有 Chrome 时会跳过做图的用例。想改某条规则，请附上数据或实测结果。

## 许可和致谢

[MIT](LICENSE)。骨架最初来自 [mykb](https://github.com/Jafekin/mykb) 的 README。做卡片的方法参考了 [beautify-github-readme](https://github.com/oil-oil/beautify-github-readme)：先从项目取材再动手，画面归图片、文字归 Markdown。
