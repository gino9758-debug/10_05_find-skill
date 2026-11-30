---
name: find-skill
description: 技能发现与安装。当用户想找"有没有现成的 skill 能做 X"、想把某个重复任务交给现成技能、想搜索技能市场、或想从 GitHub 安装一个 skill 时使用。先用本地/实时搜索给出带信任等级的候选，确认后下载安装到本地技能目录（无需 git 与 bash）。支持关键词、条数、分页、来源切换。不负责创建新技能（那是 skill-creator）。
---

# find-skill

给任务找现成的技能包，而不是每次从零手写。核心纪律：**先搜再装、装前必确认、来源要看信任等级。**

## 路径

- 技能目录：`<本目录>`（`SKILL.md` 所在处）
- 搜索器：`scripts/search.py`
- 安装器：`scripts/install.py`
- 本地目录缓存（可选）：`cache/catalogue.json`
- API key（可选）：`.env` 里的 `SKILLSMP_API_KEY=...`

Windows 上用 `python`，macOS/Linux 上用 `python3`。

## 工作流

### Step 0 判断要不要搜

- 用户明确说"找一个 skill / 有没有现成工具 / 搜一下技能"→ 直接搜。
- 用户只是要完成一件事：先问自己现有技能能否覆盖；覆盖不了、且这是**会反复做**的任务，才建议去找或新建。
- 一次性任务不要为它装技能。

### Step 1 搜索

```bash
python "<技能目录>/scripts/search.py" "<关键词>" --limit 5
```

常用变体：

| 目的 | 命令 |
|---|---|
| 只看 GitHub 实时结果 | `... "pdf" --source github` |
| 只看本地目录 | `... "pdf" --source catalogue` |
| 全量结果 | `... "design" --all` |
| 目录统计 | `... --stats` |
| 机器可读 | `... "docker" --json` |

搜索策略：关键词先给**任务词**（`pdf 转换`、`browser automation`、`instagram carousel`），不要给产品名；结果少于 2 条时自动回落实时搜索；仍为空就如实说"没有找到"，不要编造链接。

### Step 2 展示候选（必须带信任等级）

按来源标注，别把市场货和官方货混着推荐：

| 来源 | 信任等级 |
|---|---|
| Anthropic | 官方 |
| skills.sh（Vercel 目录） | 官方目录 |
| hesreallyhim / ComposioHQ | 精选榜 |
| vercel-labs / VoltAgent / travisvn | 策展 |
| BehiSecc / mxyhi | 社区 |
| SkillsMP | 市场（需自行核验仓库） |
| GitHub 实时搜索 | 未评级（看 stars 与最后提交） |

每个候选给：名称、来源+信任、一句话作用、stars、仓库链接、装它之后解决用户哪个具体动作。6 条以上用表格。

**未评级/市场来源必须加一句风险提示**（代码未审计、可能含脚本、装前看 SKILL.md）。

### Step 3 确认后安装

**没有用户明确同意，不得安装。**

```bash
python "<技能目录>/scripts/install.py" owner/repo
python "<技能目录>/scripts/install.py" owner/monorepo --name sub-skill
python "<技能目录>/scripts/install.py" https://github.com/user/skill-repo
```

安装器行为：下载 zip（main→master 依次尝试）→ 4 层深度内找 `SKILL.md` → 复制到技能根目录 → 规范化 frontmatter 的 `name`/`description`。已存在同名时默认拒绝，需 `--force`。

装完必须做三件事：
1. 打开新装技能的 `SKILL.md`，读一遍它声称能做什么、需要什么依赖（联网、API key、系统权限）。
2. 核对 frontmatter 的 `name` / `description` 是否能让它在后续对话里被正确触发；不合适就改。
3. 告诉用户装在哪、什么时候会被触发、要不要重开一轮对话。

### Step 4 维护目录缓存（可选）

本地目录缓存能离线快速搜，但不是必需：

- 有缓存：`--source catalogue` 走本地，命中不足时自动回落实时搜索。
- 没缓存：默认走 GitHub 实时 + SkillsMP（未配 key 时只有 GitHub）。
- 想刷新缓存：从各来源拉取后写成 `cache/catalogue.json`，结构为 `{"skills": [{name, description, repo, stars, source, tags, agents}]}`。

## 必须遵守

- **不确认不安装**；不擅自 `--force` 覆盖用户已有技能。
- **不编造**：搜不到就说搜不到，不给假仓库链接、假 stars。
- **不动用户的技能**：安装只新增目录；卸载/删除必须先问。
- 来源不明的技能，先读它的 `SKILL.md` 再决定是否使用——技能本质是给 agent 的指令，等于允许它替你操作。
- 与 `skill-creator-for-work` 分工：找现成的用本技能，造新的用 skill-creator。
