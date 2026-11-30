# find-skill

技能发现与安装 - 10_05_find-skill（搜现成 agent skill 并装进本地技能目录，免 git、免 bash）

## 这个技能做什么

技能发现与安装。当用户想找"有没有现成的 skill 能做 X"、想把某个重复任务交给现成技能、想搜索技能市场、或想从 GitHub 安装一个 skill 时使用。先用本地/实时搜索给出带信任等级的候选，确认后下载安装到本地技能目录（无需 git 与 bash）。支持关键词、条数、分页、来源切换。不负责创建新技能（那是 skill-creator）。

## 安装

把本仓库整个目录放进你的 agent 技能目录（agent 读取 `SKILL.md` 的目录）：

```
<你的技能目录>/
└── find-skill/
    ├── SKILL.md
    └── ...
```

常见位置：Claude Code 的 `~/.claude/skills/`，豆包 Agent 模式的 `.user_skills/`。放好后重开一轮对话即可被识别。

## 目录结构

```
find-skill/
  ├── scripts/
  │   ├── install.py
  │   └── search.py
  ├── .gitignore
  ├── LICENSE
  ├── README.md
  ├── SKILL.md
  └── repo-name.txt
```

## 说明

- `scripts/`：可直接运行的脚本，依赖见脚本头部注释。

## 使用

不需要记命令：在对话里描述任务，agent 命中 `SKILL.md` 里的触发条件后会自动按其中流程执行。
也可以直接点名使用本技能。

## 许可

MIT
