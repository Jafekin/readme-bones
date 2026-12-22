<!-- ccf-lint: off -->
<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/readme/hero-phone.webp">
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/hero-dark.webp">
    <img src="assets/readme/hero-light.webp" width="100%" alt="CCF Academic Writing：把黑话改回行话。三句印刷体原文被红笔改过，四卡旗舰实验改成主实验，硬负例改成难负样本，砸穿到改成降至。">
  </picture>
</p>
<!-- ccf-lint: on -->

<p align="center">
  <a href="#安装"><b>安装</b></a> ·
  <a href="#效果">效果</a> ·
  <a href="#规则">规则</a> ·
  <a href="#命令行">命令行</a> ·
  <a href="#误报和例外">误报和例外</a>
</p>

<h3 align="center">一个 agent skill，把计算机方向中文文稿里的 AI 腔和机翻黑话，改成通行的学术用语。</h3>

<p align="center">
  论文、开题、实验报告和组会 PPT 都能改。改没改干净由一个 Python 脚本逐行判定，不靠模型自己说。<br>
  规则按 CV、NLP、机器学习和多模态方向整理，系统、数据库方向的稿子误报会多一些。
</p>

## 安装

```bash
npx skills add Jafekin/ccf-academic-writing
```

Claude Code、Codex 和 Antigravity 都能用。装好后对 agent 说：

```text
把 实验报告.md 里的 AI 腔和黑话改掉，
数字和引文不要动，改完列出换了哪些术语。
```

它会先判断文体，对照词典改写，再运行校验脚本，直到必须改的项目清零。

<details>
<summary>不用 npx，手动克隆</summary>

<br>

```bash
# Claude Code
git clone https://github.com/Jafekin/ccf-academic-writing.git .claude/skills/ccf-academic-writing

# Codex、Antigravity
git clone https://github.com/Jafekin/ccf-academic-writing.git .agents/skills/ccf-academic-writing
```

这样只对当前项目生效。要对所有项目生效，在目标路径前加 `~/`。

</details>

## 效果

<!-- ccf-lint: off -->
| 改写前 | 改写后 |
|---|---|
| 三个**封存面板**仅在末轮测试。 | 三个**独立留出测试集**仅用于末轮评估。 |
| 训练后**转对** 7 题。 | 训练后，7 道题的预测**由错误变为正确**。 |
| 相比基线**净胜** 3 题。 | 相比基线，**净增益**为 3 题。 |
| 设置 **Go-No-Go 门**控制风险。 | 设置**阶段准入判据**以控制风险。 |
| 它是基于经过复核**的**局部图像**的**裁剪区域**的**读数**的**方法。 | 该方法先复核局部图像，再从裁剪区域提取读数。 |
<!-- ccf-lint: on -->

左列是校验脚本自检里的反例，右列由 Claude Code（Opus 5.6）按这个 skill 的流程改写，没有人工修改。按论文标准检查，左列有 4 条 `HARD`、1 条 `WARN`，右列一条都没有。

## 规则

77 条术语规则，每条都带推荐写法，用语参考 CCF-A 会议和《计算机学报》《软件学报》。其中 51 条是 `HARD`，必须改；26 条是 `WARN`，看语境决定。

<!-- ccf-lint: off -->
| 类别 | 例如 |
|---|---|
| 实验组织，23 条 | 试航 → 先导实验 |
| 数据与评测，17 条 | 盲测 → 零接触留出集测试 |
| 监督信号，12 条 | 喂给模型 → 输入至模型 |
| 结果陈述，10 条 | 误杀、漏放 → 误拒、误纳 |
| 训练动态，7 条 | 串味 → 输出格式干扰 |
| 临床、金融和运维借词，4 条 | 主要终点 → 核心评测指标 |
| 互联网黑话和口语，3 条 | 赋能、抓手、底层逻辑 → 写出具体机制或实测数值 |
| 英文套话，1 条 | delve、pivotal → 平实的描述 |
<!-- ccf-lint: on -->

线性探针、TRPO 信赖域、多臂老虎机、蓄水池采样这类合法专名会放行，完整的规则和例外见[术语词典](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/references/terminology-glossary.md)。

脚本另有 12 项结构检查，包括感叹号、第二人称、问句标题，以及一个分句里出现四个「的」。正则抓不全的 12 类机翻句式，由 agent 在脚本通过后对照[句式手册](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/references/style-patterns.md)通读处理。

### 四种文体

严格程度按文件名推断，也可以用 `--profile` 指定。Markdown 写的论文要手动加 `--profile paper`，否则会按开题报告检查。

| 文体 | 默认用于 | 结构检查有多严 |
|---|---|---|
| `paper` | `.tex` | 感叹号、第二人称、问句标题、表情符号都算 `HARD` |
| `report` | 文件名带「报告」「复盘」 | 只有第二人称算 `HARD` |
| `proposal` | 其他文件 | 最高只到 `WARN` |
| `slides` | `.pptx`，文件名带「组会」 | 最高 `WARN`，不查箭头、破折号、加粗和问句标题 |

## 命令行

校验脚本只用 Python 3.9+ 标准库，可以脱离 agent 单独运行，能读 `.md`、`.tex`、`.txt` 和 `.pptx`：

```bash
git clone https://github.com/Jafekin/ccf-academic-writing.git && cd ccf-academic-writing
python3 -I scripts/lint_ccf_prose.py 组会.pptx
```

把 `组会.pptx` 换成自己的文件，会看到这样的结果：

```text
组会.pptx#slide2:2:11: HARD RES-HYPE-VERB 「暴跌」夸张情绪动词
    建议：下降至 / 提升至 / 降低 X 个百分点（直接给出实测数值）
    原文：…败样本归因 多跳推理子集的准确率暴跌
组会.pptx#notes2:1:5: HARD RES-NET 「净胜」借用体育比分术语「净胜」
    建议：净增益题数 / 净提升幅度（Net Gain）
    原文：相比基线净胜 3 题
—— 共 2 HARD、0 WARN，涉及 1 个文件
```

PPT 的正文和讲者备注都会查。带 `#notes` 的是备注，编号按备注的先后顺序，不一定等于页码。

| 想做什么 | 加上 |
|---|---|
| 按论文标准检查，有 `WARN` 也算不通过 | `--profile paper --strict` |
| 提交前只查改过的行 | `--changed-only` |
| 在 CI 里只查这个分支改过的行 | `--changed-only --changed-rev origin/main` |
| 输出 JSON | `--format json` |
| 列出全部术语规则 | `--list-rules` |

路径可以是文件、目录，或者用 `-` 从标准输入读取。退出码 `0` 是通过，`1` 是有违规，`2` 是参数或文件读取出错。其余参数见 `--help`。

## 误报和例外

规则是正则，看不懂句子。遇到本领域的正当用法，按影响范围选一种：

| 范围 | 写法 |
|---|---|
| 一行，只对 `WARN` 有效 | 在上一行写 `<!-- ccf-lint: allow ORG-TRUST -- 理由 -->` |
| 一段 | 用 `<!-- ccf-lint: off -->` 和 `<!-- ccf-lint: on -->` 包起来 |
| 整次检查 | 加 `--disable ORG-RECEIPT,ORG-LEDGER`，做票据识别的论文就需要关掉这两条 |

LaTeX 里把注释换成 `% ccf-lint: allow ORG-TRUST -- 理由`。

要检查自己项目的内部代号，写一个 TSV 文件，用 `--extra-rules` 加载。每行四列，依次是正则、等级（`hard` 或 `warn`）、推荐写法、同句豁免正则，可以照着[示例](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/examples/extra-rules.example.tsv)改。

## 边界

- 脚本只读文件，不改稿，也不联网。改稿的是 agent，动手前先提交一次，方便对比。
- 通过检查只说明没有已知的黑话，不代表论证和行文没有问题。
- 纯英文稿、源代码和提交信息不在范围内。
- 扫描目录时会跳过隐藏目录和 `data/`、`runs/`、`assets/`、`venv/`、`node_modules/`，要查里面的文件就直接写出路径。
- 卸载用 `npx skills remove ccf-academic-writing`，手动克隆的删掉对应文件夹即可。

## 参与开发

改过规则后先跑自检，22 句该报的和 29 句不该报的都要通过：

```bash
python3 -I scripts/lint_ccf_prose.py --selftest
```

## 许可

[MIT](https://github.com/Jafekin/ccf-academic-writing/blob/c7dae008ab7c86b13cc6dd368d0eb1d0576ddc7c/LICENSE)。
