# 骨架各位置的写法

片段可以直接复制，路径和文字换成项目自己的。图片统一放 `assets/readme/`，源文件放 `assets/readme/src/`。

- [两种顺序](#两种顺序) · [首图](#首图) · [导航](#导航) · [徽章](#徽章) · [一句话，差别和限制](#一句话差别和限制)
- [安装和第一步](#安装和第一步) · [证据](#证据) · [功能](#功能) · [快速开始](#快速开始) · [配置](#配置)
- [更多用法](#更多用法) · [工作原理](#工作原理) · [数据与边界](#数据与边界) · [参与开发和许可](#参与开发和许可) · [从旧结构搬家](#从旧结构搬家) · [学谁](#学谁)

## 两种顺序

看读者试一下要花多少力气。一行命令就能装的，读者会先试再说，命令放前面；要部署、下载或买硬件的，得先被说服，证据放前面。拿不准时问一句：从看到命令到用上，会不会超过一分钟？

## 首图

```html
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/hero-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.webp">
    <img src="assets/readme/hero-light.webp" width="100%" alt="项目名：一句话说明">
  </picture>
</p>
```

两个 `<source>` 的先后不能换，原因见 [github.md](github.md#深浅主题和手机图)。怎么画见 [cards.md](cards.md)。

- 首图里的话负责让人记住，正文第一句负责说清楚。两句写成一样，就浪费了一句。
- 图里已经有名字，后面不再重复标题。图里没有名字时，必须有 `# 项目名`。
- `<img>` 放浅色版。npm、PyPI 这些不支持 `<picture>` 的地方会用它兜底，通常是白底。
- 不要把首图放进 `<h1>`，GitHub 会在图下面画一条贯穿整行的线。

## 导航

```html
<p align="center">
  <a href="#安装"><b>安装</b></a> ·
  <a href="#效果">效果</a> ·
  <a href="#用法">用法</a> ·
  <a href="docs/deployment.md">部署</a> ·
  <a href="README.en.md">English</a>
</p>
```

一行放下，最多 6 项。第一项加粗，指向安装、下载或在线体验。

## 徽章

每个徽章回答一个读者会问的问题：现在是什么版本，支不支持我的平台，许可能不能用，多少人在用。

- 静态的技术栈徽章（React、TypeScript）不回答任何问题，去掉。
- CI 徽章会在失败时变红，挂在首屏最显眼的地方。主分支不能长期保持绿色，就不挂。
- 样式和配色统一，颜色从首图里取。`check.py --online` 会指出正显示失败的徽章。

## 一句话，差别和限制

```html
<h3 align="center">把一个文件夹的 Markdown 变成可以在浏览器里搜索、编辑和分账号共享的知识库。</h3>

<p align="center">
  文章就是磁盘上的 <code>.md</code> 文件，网页里改完直接写回去。<br>
  需要一台常开的 Linux 机器，不能放在 GitHub Pages 上。
</p>
```

结构是：**类别 + 对什么做什么 + 一个能验证的差别**（最后一项可省）。中文 35 字以内，英文 16 个词上下。写完做两个测试：

- 遮住项目名，读者能说出它是什么、输入和输出是什么。
- 换成竞品的名字，这句话就不成立了。

真实的好例子：

| 项目 | 原句 |
|---|---|
| [bat](https://github.com/sharkdp/bat) | A *cat(1)* clone with syntax highlighting and Git integration. |
| [humanizer](https://github.com/blader/humanizer) | An agent skill that rewrites AI-sounding English prose so it reads like you wrote it. |
| [lazygit](https://github.com/jesseduffield/lazygit) | A simple terminal UI for git commands |

常见的坏写法：

| 写成这样 | 改成这样 |
|---|---|
| 新一代智能知识管理平台 | 把一个文件夹的 Markdown 变成可以搜索和编辑的网站 |
| 为你工作，与你成长 | 跑在自己电脑上的 AI 助手，在 Slack 和微信里回你消息 |
| 强大、灵活、易用的终端工具 | 带语法高亮和 Git 标记的 `cat` |

后面的一两句写差别和限制。「不适合谁」往往比再列一个优点更能让人放心，也省得不合适的人白装一遍。

## 安装和第一步

````markdown
```bash
npx skills add owner/repo
```

然后对你的 agent 说：

```text
把 docs/report.md 改写成给老板看的一页摘要，数字不要动。
```
````

- 命令一行。支持多种装法时，最通用的那种留在外面，其余放进 `<details>` 或表格。
- 命令前不写 `$`，复制按钮会一起复制。
- 命令后面马上告诉读者第一步干什么：命令行工具给第一条命令和输出，库给三行代码，skill 和 AI 工具给一句能直接粘贴的话。
- 仓库本身是 skill 时，`SKILL.md` 放在 `skills/<名字>/` 里。放在根目录的话，`npx skills add` 会把 README 的配图也装进用户的项目。
- 示例要具体到能照抄。「帮我处理文档」不如「把这份会议记录整理成待办，标出负责人」。

## 证据

整份 README 里最重要的一格。选一样东西，让人看完就信它有用。

| 项目类型 | 用什么 |
|---|---|
| 有界面的应用 | 真实截图，裁到最能说明用途的那一块 |
| 命令行工具 | 最有用的一条命令和它的输出，用代码块 |
| 库、SDK | 最短的可运行代码，加运行结果 |
| skill、生成类工具 | 同一个输入，使用前和使用后并排 |
| 主打性能 | 不超过 5 根柱子的对比图，写明测试条件 |
| 模型、数据集 | 一条真实样例，加一行关键指标 |
| 硬件、嵌入式 | 实物照片，接线图放后面 |
| 课程、资料 | 目录里最有代表性的一节，或一页成品 |

```html
<p align="center">
  <img src="assets/readme/main.webp" width="100%" alt="搜索「KV Cache」，结果按命中位置列出，右侧是正文预览">
</p>
```

- 图说的是「能做成什么」，不是「界面长这样」。`alt` 写图里发生了什么。
- 前后对比要用同一个输入，图下写清条件：输入是什么、哪个版本、有没有人工修改。
- 文字能证明的就用文字。终端输出用代码块，可以复制，手机上也看得清；两三句改写用两列表格，比图片更好读。
- 可以和首图是同一类东西，但不能是同一个例子。首图露一角，证据给完整的一组。

## 功能

三到四项。每项一句结果，加一个具体的事实（数量、格式、限制、默认值）。

配图有三种排法，按图里有没有需要读的字来选：

**两列图片表格**：四张图一眼能看出区别，而且不靠图里的字。每格桌面 391px，手机只有约 135px。

```html
<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/editor.webp" width="100%" alt="编辑器工具栏和实时预览">
      <p><b>在浏览器里改原文件。</b>保存时直接写回磁盘，旧版本自动进 <code>content-backups/</code>。</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/timeline.webp" width="100%" alt="按日期展开的新闻时间树">
      <p><b>新闻按时间排开。</b>从文档开头读取日期和公司，可以叠加筛选。</p>
    </td>
  </tr>
</table>
```

**逐条图文**：图里有要读的内容。小标题、一两句话、整行大图，依次往下。

**纯列表**：没有值得看的画面。三到六条，不必每条都用「加粗词加冒号」开头，那种写法一眼就像模板。

图里说过的，表格下面不再用列表说一遍。次要的截图收进一个 `<details>`，不超过三张；安装步骤和使用限制不能藏在里面。

## 快速开始

````markdown
## 快速开始

需要 Linux、Python 3.11+ 和 Node.js 20+。

```bash
git clone https://github.com/owner/repo.git && cd repo
npm ci && npm run setup && npm start
```

打开 <http://127.0.0.1:4173>，用 `admin` 登录，初始密码在 `private/admin-initial-password.txt`。
你会看到六个栏目和一批示例文章。
````

- 先写环境要求，再写命令。装到一半才发现平台不支持，最伤好感。
- 第一个命令块一到三行。步骤多，说明项目缺一个启动脚本，把这一点告诉作者，不要自己编一个不存在的命令。
- 命令之后写「会看到什么」，读者才知道成功了没有。

## 配置

只列最常改的三到六项，写变量、默认值、改了会怎样。全表放 `docs/`，这里给一个链接。

## 更多用法

第一步之外的用法放这里。选项多的工具用一张表，左边写目的，右边写要加的参数，不照抄 `--help` 的顺序：

| 想做什么 | 加上 |
|---|---|
| 提交前只查改过的行 | `--changed-only` |
| 在 CI 里只查这个分支改过的行 | `--changed-only --changed-rev origin/main` |
| 输出 JSON | `--format json` |

表里放最常用的三到六行，下面一句写清退出码的含义，其余指向 `--help`。

## 工作原理

三五句话：数据从哪来，经过什么，结果在哪。读者会问「它怎么做到的」时才写。

关系绕到三五句话说不清，才画 Mermaid。节点不超过 8 个，不写 `style` 和 `classDef` 颜色：GitHub 会按主题自动配色，写死的颜色在另一个主题下反而难读。

## 数据与边界

原来散在 FAQ、部署说明和提示框里的内容，集中成一小段或一张短表：

- 会在哪些目录写文件，哪些要备份，怎么彻底卸载。
- 会联网发送什么，或者明确写「不联网」。
- 明确不支持的场景和已知限制。

提示框（`> [!WARNING]` 一类）只留给会丢数据、花钱或泄密的事，全文一到两个。

## 参与开发和许可

```markdown
## 参与开发

`npm ci && npm test` 会在临时目录里跑完整测试，不碰你的数据。提交前看 [贡献说明](CONTRIBUTING.md)。

## 许可

[MIT](LICENSE)。
```

目录说明表只在「希望别人 fork 后自己改」的项目里有用，其他项目放进 CONTRIBUTING。借用了别人的代码、素材或方法，在许可后面写一句并给链接。

## 从旧结构搬家

| 旧 README 里的 | 搬到 |
|---|---|
| FAQ | 答案写进对应章节；真有人反复问的留两三条 |
| 权限、部署、评测等专题 | `docs/` 各一篇，正文留一句话和链接 |
| 完整配置表、全部命令、API 列表 | `docs/`，或者 `--help` |
| 目录树、代码规范 | CONTRIBUTING |
| 更新日志 | Releases 或 CHANGELOG |
| 路线图 | Issues 或 Projects |

## 学谁

卡在某个位置时，打开对应的仓库看一眼。以下是 2026-12-22 看到的样子。

| 想学 | 看谁 | 看哪一点 |
|---|---|---|
| 首屏一步到位 | [taste-skill](https://github.com/Leonxlnx/taste-skill) | 一句话、一行命令、四张成品，全在第一屏 |
| 前后对比 | [impeccable](https://github.com/pbakaus/impeccable) | 同一个模型、同一个需求，有和没有并排，图下写明条件 |
| 用文字做对比 | [humanizer](https://github.com/blader/humanizer) | 一张图放一组改写，下面的表格再给五组 |
| 教人怎么开口 | [blender-skills](https://github.com/EL4CTEO/blender-skills) | 三列表：从什么开始，怎么跟 agent 说，会看到什么 |
| 数字让人信 | [caveman](https://github.com/JuliusBrussee/caveman) | 每个数字下面都跟着任务数、模型和误差 |
| 性能图 | [uv](https://github.com/astral-sh/uv) | 四根柱子，图注一句话说明测的是什么 |
| 首图合成 | [excalidraw](https://github.com/excalidraw/excalidraw) | 名字、四个特点、安装命令和真实画布在一张图里 |
| 图形出自项目 | [lazygit](https://github.com/jesseduffield/lazygit) | 标志就是 git 分支图，换个项目用不了 |
