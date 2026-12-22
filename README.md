<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/banner-dark.webp" />
    <img src="assets/readme/banner-light.webp" width="100%" alt="README Bones 横幅" />
  </picture>
</p>

<p align="center">
  <a href="#安装"><b>安装</b></a> ·
  <a href="#核心能力">能力</a> ·
  <a href="#命令行工具">命令行</a> ·
  <a href="#实证依据">依据</a> ·
  <a href="#数据与边界">边界</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-b8331f" alt="许可：MIT" /></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-1f1f1d" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Dependencies-Zero-1f1f1d" alt="零 Python 依赖" />
</p>

<p align="center"><b>给 Claude Code、Codex 与 Antigravity 用的 GitHub README 写作、配图与线上验收技能。</b></p>

<p align="center">
  从代码、清单和运行结果出发重写文档，避免编造卖点或照抄旧文；附带零依赖 Python 脚本，按 GitHub 真实管线切片预览并拦截线上翻车。<br />
  不适用于 API 参考手册、独立文档站或更新日志。
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/showcase-dark.webp" />
    <img src="assets/readme/showcase-light.webp" width="100%" alt="左侧列出 6 类 GitHub 线上渲染翻车，右侧展示 check.py 报错与三视口预览结构" />
  </picture>
</p>

## 安装

### 作为 Agent Skill 安装

推荐使用 `skills` CLI 一键安装：

```bash
npx skills add Jafekin/readme-bones
```

也可以手动克隆后将 `skills/readme-bones` 复制或软链接到对应客户端的技能目录：

```bash
git clone https://github.com/Jafekin/readme-bones.git
ln -s "$PWD/readme-bones/skills/readme-bones" ~/.claude/skills/readme-bones
# Codex / Antigravity 同样可链接到 ~/.codex/skills/readme-bones 或 ~/.gemini/config/skills/readme-bones
```

安装后，在需要撰写、精简或重做仓库首页时会自动触发，也可显式输入 `$readme-bones` 或 `/readme-bones`，例如：

> 使用 `$readme-bones` 重做这个仓库的 README，生成编辑风双主题横幅并用预览切片检查浅色、深色和手机效果，暂不提交。

## 核心能力

- **编辑风双主题横幅模板**：内置 [`assets/banner.html`](skills/readme-bones/assets/banner.html)（`1280×320`），采用网格底纹、淡点阵、圆角图标、硬阴影微缩卡片与独立浅/深色 `:root` 变量，可直接按项目配色导出 `2560×640` WebP，并默认用 `<p align="center"><picture>` 规避 GitHub 在 `<h1>` 下绘制底线。
- **三视口像素级渲染预览**：`render.py preview` 调用 GitHub 的 `markdown` 接口并用本机 Chrome / Chromium / Edge 通过 DevTools 协议截图，输出桌面浅色（`838px`）、桌面深色（`838px`）与手机（`324px`）切片，自动统计首屏元素顺序、透明图对比度告警与窄列表格挤压。
- **零依赖裁剪、纯色遮盖与字号核算**：`render.py crop` 与 `render.py html` 无需 Playwright、Pillow 或 ImageMagick；支持不透明纯色块遮盖敏感信息（拒绝可被还原的模糊或马赛克），并按目标槽位（整行 `838px` / 两列 `391px`）检查缩放后文字是否小于 `10px`。
- **零误报锚点与线上陷阱检查**：`check.py` 校验本地断链、大小写敏感路径、被 `.gitignore` 忽略的图片、GitHub 会剥离的 `<video>` / `<iframe>` / `<style>`、`<details>` 内退化的提示框、`<p align>` 空行断居中、裸链接吞掉中文标点、SVG 外链与字体风险，以及疑似密钥和本机路径。

## 命令行工具

脚本仅依赖 Python 3.9+ 标准库；`render.py` 另外需要本机已安装 Chrome、Chromium 或 Edge（可通过环境变量 `CHROME` 指定路径）。

```bash
# 静态检查（加 --online 额外探测外链 404/410 与徽章失败状态）
python3 skills/readme-bones/scripts/check.py README.md --online

# 生成桌面浅色、桌面深色与手机 1:1 渲染切片
python3 skills/readme-bones/scripts/render.py preview README.md --full --out /tmp/readme-preview

# 将 HTML 横幅导出为 2x 双主题 WebP（banner-light.webp / banner-dark.webp）
python3 skills/readme-bones/scripts/render.py html \
  assets/readme/src/banner.html assets/readme/banner.webp \
  --size 1280x320 --themes light,dark

# 从 2x 截图中裁剪局部、纯色遮盖并统一加框
python3 skills/readme-bones/scripts/render.py crop raw.png assets/readme/editor.webp \
  --rect 240,80,540,360 --slot 391 --frame '#efeee8' --redact 300,96,120,20
```

## 实证依据

骨架源于 [Jafekin/mykb](https://github.com/Jafekin/mykb) 的实践，并对照 2026-12-22 通过 GitHub API 采集的 790 个去重仓库 README（去掉清单、书与教程后：爆火 254、历史高星 297、普通 302）校正规则。逐项数据见 [`research/data.csv`](research/data.csv)，完整分析见 [`references/evidence.md`](skills/readme-bones/references/evidence.md) 与 [`references/github.md`](skills/readme-bones/references/github.md)。

| 指标 | 爆火 | 高星 | 普通 |
| --- | ---: | ---: | ---: |
| 图片提供深浅两版 | **44%** | 31% | 11% |
| 首个章节前有一行导航 | **39%** | 26% | 21% |
| 正文含大图展示 | **81%** | 79% | 61% |
| 首个命令块仅一行 | **48%** | 55% | 35% |
| 首个命令块超过三行 | **23%** | 19% | 36% |
| 定位句词数中位数 | **16** | 17 | 23 |

`check.py` 的标题锚点算法在 23,978 个真实 GitHub 标题上核验，识别率 **99.8%**，失效锚点 **0 误报**；`render.py preview` 排版高度与线上实测误差约 **0.4%**（差异主要来自 Mermaid 占位框）。数据反映相关性而非因果，仅用于否掉缺少依据的教条。

## 数据与边界

| 路径 | 说明 |
| --- | --- |
| [`SKILL.md`](skills/readme-bones/SKILL.md) | 技能主入口：13 格骨架、事实核对流程与交付规范 |
| [`banner.html`](skills/readme-bones/assets/banner.html) | 编辑风双主题横幅 HTML 模板 |
| [`references/`](skills/readme-bones/references) | 骨架写法、配图规范、GitHub 实测行为与统计依据 |
| [`scripts/`](skills/readme-bones/scripts) | `check.py` 静态检查器与 `render.py` 渲染 / 制图工具 |
| [`data.csv`](research/data.csv) | 790 个仓库 README 的原始统计表 |
| [`test_scripts.py`](tests/test_scripts.py) | 检查器与渲染脚本的单元测试 |

- **联网行为**：`check.py` 默认完全离线，仅在传入 `--online` 时访问外部链接与徽章地址；`render.py preview` 会把 README 的 Markdown 文本发送给 `api.github.com/markdown` 渲染，本地图片在内存中转为 Data URI 拼入预览页，**不会上传到 GitHub**。如仓库尚未准备公开到 GitHub，请在运行 `preview` 前先确认。
- **未覆盖范围**：不负责生成 API 文档站、更新日志或代为提交推送；`render.py` 的 `preview` 暂不执行真实的 Mermaid 渲染，仅以等高占位框提示。

## 开发与许可

运行全部回归测试（`render.py` 用例在缺少浏览器时会自动跳过）：

```bash
python3 -m unittest discover -s tests -v
```

采用 [MIT](LICENSE) 许可。
