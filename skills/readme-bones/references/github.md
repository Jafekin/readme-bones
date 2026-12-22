# GitHub 上的实际行为

2026-12-22 核实。来源标注：**页**，在 github.com 真实页面上测的；**文**，对比 1015 份 README 的源文件和 GitHub 渲染结果；**接**，GitHub Markdown 接口；**档**，GitHub 官方文档。

GitHub 会改版。结果和这里对不上时，以 `render.py preview` 和线上页面为准。

## 版面

| 事实 | 来源 |
|---|---|
| 浏览器 1280px 宽时正文宽 838px；手机 390px 宽时正文宽 324px | 页 |
| 正文 16px，`<sub>` 12px | 页 |
| 两列图片表格里，每张图桌面 391px，手机约 135px，不会自动变成单列 | 页 |
| 仓库页上正文起点 ≈ 460 + 41 × 根目录条目数（px）。16 个条目时 1116px，40 个时 2100px，105 个时 4765px | 页 |
| 多个 README 时，优先级是 `.github/`、根目录、`docs/` | 档 |
| 超过 500 KiB 的部分不显示 | 档 |

社区文件（CONTRIBUTING、CODE_OF_CONDUCT、SECURITY）可以放进 `.github/`，根目录每少一个条目，README 就往上提 41px。

## 深浅主题和手机图

| 写法 | 结果 | 来源 |
|---|---|---|
| `<picture>` 加 `prefers-color-scheme` | 跟随用户在 GitHub 里选的主题，正确 | 页 |
| SVG 文件内部写 `prefers-color-scheme` | 跟随操作系统。系统浅色、GitHub 深色时会显示反 | 页 |
| 不写颜色的 Mermaid | 自动适配两种主题 | 页 |
| 写了 `style` 颜色的 Mermaid | 颜色写死，深色下连线标签变得难读 | 页 |
| 透明底的深色 logo，没有 `<picture>` | 深色主题下看不见 | 页 |
| `<source media="(max-width: 600px)">` | 生效，手机上换成另一张图。NVIDIA/NemoClaw 在用 | 页 |

手机图和深浅两版一起用时，写法不同，结果不同。在真实页面上按「站内主题 自动/浅/深 × 系统 浅/深 × 宽 1280/390px」测了 12 种情况：

| 写法 | 显示正确 | 错在哪 |
|---|---|---|
| 手机图只做一版，`(max-width: 600px)` 放在第一个 `<source>` | **12 / 12** | |
| 手机图也分深浅，写成 `(max-width: 600px) and (prefers-color-scheme: dark)` | 10 / 12 | 用户在站内选了深色后，GitHub 会把整条 `media` 替换掉，宽度条件丢失，桌面也显示手机图 |
| 手机图只做一版，放在深色图后面 | 9 / 12 | 手机处于深色时先匹配到桌面的深色图 |

`check.py` 会指出后两种写法。

## HTML

| 写法 | 结果 | 来源 |
|---|---|---|
| `style`、`class`、`bgcolor`、`loading` 属性 | 被去掉 | 接 |
| `align`、`valign`、`width`、`height`、`title` 属性 | 保留 | 接 |
| `<font>`、`<center>`、`<u>`、`<button>` | 标签去掉，只剩文字 | 接 |
| `<iframe>` | 变成一段可见的源码 | 接 |
| `<h1>`、`<h2>` 里放图片 | 图片下面多一条贯穿整行的横线 | 页 |
| `<p align="center">` 里空一行再写 Markdown | 空行之后不再居中 | 接、文 |
| `<div align="center">` 里空一行再写 Markdown | 正常居中 | 接 |
| 紧跟在 HTML 标签下一行的 Markdown，中间没空行 | 不解析，`**` 原样显示 | 接 |
| `<details>` 里的 Markdown | `</summary>` 后面空一行才会解析 | 接 |
| 表格单元格里的代码含有竖线 | 竖线仍会切断单元格，前面要加反斜杠 | 接、文 |

## 提示框

`> [!NOTE]`、`[!TIP]`、`[!IMPORTANT]`、`[!WARNING]`、`[!CAUTION]` 只在最外层生效。语料里最外层的 395 个全部正常；写在 `<details>` 里的 7 个全部退化成普通引用，显示出 `[!NOTE]` 原文（文）。官方建议每篇一到两个，不要连着放（档）。

## 图片和视频

| 写法 | 结果 | 来源 |
|---|---|---|
| SVG 里的 CSS 动画、SMIL 动画 | 会播放 | 页 |
| SVG 里的 `<text>` | 用访客机器上的字体。在一台只有基础字体的 Linux 上，40 个知名仓库里有好几个横幅和徽章的文字被截断 | 页 |
| SVG 引用外部字体、图片、脚本 | 不加载。响应头是 `default-src 'none'; style-src 'unsafe-inline'; sandbox` | 页 |
| 动态 WebP | 会播放 | 页 |
| `<video src="docs/demo.mp4">` 这类仓库内路径 | 整个标签被删掉，页面上什么都没有 | 接、文 |
| `user-attachments` 视频链接，单独占一行或写进 `<video src>` | 变成播放器，语料里 144 个全部正常。免费账号上限 10 MB，付费 100 MB，推荐 H.264 | 文、档 |

## 标题锚点

转小写；空格换成 `-`；保留文字、数字、下划线和连字符，其余字符删掉，两边的空格照样各变成一个 `-`；重复的标题依次加 `-1`、`-2`。

| 标题 | 锚点 |
|---|---|
| `## Q & A` | `#q--a` |
| `## 🚀 快速开始` | `#-快速开始` |
| `## 常见问题（FAQ）` | `#常见问题faq` |
| `## A_B 测试` | `#a_b-测试` |
| `## :rocket: 开始` | `#rocket-开始` |

站内跳转不区分大小写（页）。`check.py` 用的是同一套规则，在 23,978 个真实标题上识别率 99.8%，没有误报失效锚点。

## 在别处显示

- **PyPI**：相对路径的图片不显示，要写完整的 `https://raw.githubusercontent.com/…` 地址；发布前用 `twine check` 检查（见 [PyPA 指南](https://packaging.python.org/en/latest/guides/making-a-pypi-friendly-readme/)）。
- 不支持 `<picture>` 的地方会显示 `<img>`，所以 `<img>` 里放浅色版。
- 同一份 README 要发到 npm、PyPI 或扩展商店时，发布后到那边实际看一眼。
