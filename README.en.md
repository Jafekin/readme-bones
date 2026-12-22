<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/hero-en-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-en-dark.webp">
    <img src="assets/readme/hero-en-light.webp" width="100%" alt="The word README built out of bones. README Bones: structure first, looks second.">
  </picture>
</p>

<p align="center">
  <a href="#install"><b>Install</b></a> ·
  <a href="#result">Result</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#where-the-rules-come-from">Where the rules come from</a> ·
  <a href="#scripts-on-their-own">Scripts</a> ·
  <a href="README.md">中文</a>
</p>

<p align="center">
  <a href="https://github.com/Jafekin/readme-bones/actions/workflows/tests.yml"><img src="https://github.com/Jafekin/readme-bones/actions/workflows/tests.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-0B2A33" alt="Needs Python 3.9 or later">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0B2A33" alt="MIT license"></a>
</p>

<h3 align="center">An agent skill that redoes your GitHub README, draws its artwork, and checks both in GitHub's real layout.</h3>

<p align="center">
  The rules come from comparing 790 READMEs. The artwork comes from your project, not from one shared template.<br>
  It doesn't write API docs or changelogs. Artwork and previews need Chrome on your machine.
</p>

## Install

```bash
npx skills add Jafekin/readme-bones
```

Works with Claude Code, Codex, Cursor and other agents that support skills. Then ask, inside your project:

```text
Use readme-bones to redo this repo's README.
Show me a preview first, don't commit.
```

You can also ask for just one part:

| You want | Say |
|---|---|
| One image | Use readme-bones to make a hero image. Leave the README alone. |
| A review | Use readme-bones to audit this README. List the problems, change nothing. |
| Something shorter | Use readme-bones to shorten the README and move what you cut into `docs/`. |

## Result

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/compare-en-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/compare-en-dark.webp">
    <img src="assets/readme/compare-en-light.webp" width="100%" alt="Two READMEs for the same repo. Before: long feature paragraphs and a directory tree. After: a hero drawn as a red-penned manuscript, one sentence, a one-line install and a table of rewrites.">
  </picture>
</p>

The same repo [before](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/README.md) and [after](examples/ccf-academic-writing/README.md). It is a Chinese academic writing skill, so both are in Chinese. A fresh Claude Code session (Opus 5.6) with no background got the request above and took about 30 minutes. Nobody edited the result; only its relative links were made absolute when it was copied here.

It didn't paraphrase the old text. It checked the text against the code and found several errors: "nine categories" of rules were really seven, the label for speaker notes was wrong, and the suggested CI command could never find anything.

## How it works

**The order depends on how long setup takes.** If one command installs it, the command goes first. If it has to be deployed, proof goes first and setup comes later.

**One piece of proof.** A command and its output for a CLI, a cropped screenshot for an app, before and after for a generator, no more than five bars for a speed claim.

**Artwork comes from the project.** These are sample heroes for four of the author's other repos:

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-dino.webp" width="100%" alt="A blue 16×2 LCD showing DINO LCD RUNNER in dot-matrix letters and a small dinosaur">
      <p><b><a href="https://github.com/Jafekin/dino">dino</a>, a microcontroller game.</b> The whole image is its screen. The dinosaur's pixels come from the source code.</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-font-agent.webp" width="100%" alt="A black ink rubbing with oracle bone characters for mountain, tree, sun and moon above their modern forms">
      <p><b><a href="https://github.com/Jafekin/font_agent">font_agent</a>, ancient script recognition.</b> It reads images of old texts, so the image is a rubbing.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-alphameow.webp" width="100%" alt="A Chinese chess piece with cat ears, marked with the character for meow, moving across a wooden board">
      <p><b><a href="https://github.com/Jafekin/AlphaMeow">AlphaMeow</a>, a chess robot.</b> There is a cat in the name, so the piece grew ears.</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/sample-colab-mcp.webp" width="100%" alt="An orange process line passing through a dashed line marked timeout and carrying on, marked status=running">
      <p><b><a href="https://github.com/Jafekin/colab-mcp">colab-mcp</a>, a remote terminal.</b> Its processes survive a timeout, and that is all the image says.</p>
    </td>
  </tr>
</table>

**Three versions of every image.** Desktop light, desktop dark, and a separate layout for phones. The export step reports text that is too small on a phone, colors without enough contrast, and words hidden behind something else.

**It looks before it hands over.** It captures every screen in GitHub's layout, desktop and phone, and goes through them one by one. Committing and pushing wait for you.

## Where the rules come from

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/bars-en-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/bars-en-dark.webp">
    <img src="assets/readme/bars-en-light.webp" width="100%" alt="Breakout repos compared with ordinary ones. Has a large image: 81% to 61%. First command is one line: 48% to 35%. Light and dark images: 44% to 11%. One-line nav at the top: 39% to 21%.">
  </picture>
</p>

Three groups of projects, collected through the GitHub API on 2026-12-22: breakouts (the most starred of those created since September 2025), the all-time most starred, and ordinary projects as new as the breakouts. That is 790 after removing duplicates. The command row only counts projects that show a command.

Some common advice doesn't hold up:

| You often hear | What the data says |
|---|---|
| The install command must be on the first screen | Only about 11% do it, breakout or ordinary. Skills are the exception: 20% of the breakout ones do |
| Shorter is better | The median is 1,945 words for breakouts and 1,117 for ordinary projects |
| No more than 5 badges | 43% of breakouts have more than 6. For ordinary projects it is 7% |
| Make the hero a thin banner | The median hero is 1.78 times as wide as it is tall, close to 16:9 |

This is correlation, not cause. Copying it won't make a project popular. The full data is in [research/](research), and the reasoning is in the [evidence notes](skills/readme-bones/references/evidence.md) (Chinese).

The other half of the rules comes from testing. For example, if you put the phone image and the dark image in the same `media` query, readers who picked dark mode in GitHub's settings see the phone image on desktop. Traps like this are listed in [how GitHub actually behaves](skills/readme-bones/references/github.md) (Chinese), which is worth a look even if you never install the skill.

## Scripts on their own

They run without an agent. Python 3.9+ is enough, with no third-party packages:

```bash
git clone https://github.com/Jafekin/readme-bones.git
python3 readme-bones/skills/readme-bones/scripts/check.py README.md
```

Messages are in Chinese. An excerpt:

```text
README.md  章节 8 · 配图 8 · 徽章 4 · 第一个命令块在 L84，6 行
  提醒  L4    重复  「以 Markdown 源文件为中心的自托管知识库」在 L4、L24
  提醒  L84   命令太多  第一次运行要敲 6 行；能合并就合并，其余写成后续步骤
  提醒  L93   链接粘连  裸链接紧跟中文或全角标点会被 GitHub 一起吞进 URL；用 <http://...> 包起来
```

| Command | What it does |
|---|---|
| `check.py README.md --online` | Also checks external links, badge status and the addresses inside install commands |
| `render.py preview README.md` | Captures every screen in GitHub's layout: desktop light, desktop dark, phone |
| `render.py html card.html card.webp` | Exports HTML artwork as light, dark and phone images, and checks that it is readable |
| `render.py crop in.png out.webp` | Crops a screenshot, covers private parts with solid blocks, adds a frame |

See `--help` for all options. `render.py` needs Chrome, Chromium or Edge.

The anchor rules were checked against 23,978 real headings. They match 99.8% of them, with no false alarms among the broken anchors reported.

## Limits

- `preview` sends the README text to GitHub's rendering API. Local images are not uploaded. `check.py` only goes online with `--online`.
- Exporting artwork downloads Google Fonts and caches them in `~/.cache/readme-bones`.
- Mermaid diagrams appear as placeholders in the preview.
- The skill's own instructions are in Chinese. The README it writes follows your project's language.
- To uninstall, run `npx skills remove readme-bones` and delete the cache folder above.

## Contributing

```bash
python3 -m unittest discover -s tests
```

Artwork tests are skipped when Chrome is missing. To change a rule, please bring data or a test result.

## License and credits

[MIT](LICENSE). The structure started from the [mykb](https://github.com/Jafekin/mykb) README. The way artwork is made takes after [beautify-github-readme](https://github.com/oil-oil/beautify-github-readme): find material in the project first, then keep pictures in images and words in Markdown.
