#!/usr/bin/env python3
"""find-skill 搜索器（Windows / 跨平台，无 git、无 bash 依赖）

用法:
    python search.py "docker" --limit 5
    python search.py "pdf" --source github
    python search.py --stats

数据来源（按优先级）:
    1. 本地目录 cache/catalogue.json（若存在，离线、快、可排序）
    2. GitHub 实时搜索（api.github.com，免认证，有速率限制）
    3. SkillsMP API（需要 .env 里的 SKILLSMP_API_KEY）
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CACHE = os.path.join(ROOT, "cache", "catalogue.json")

SOURCE_TRUST = {
    "Anthropic": "官方",
    "skills.sh": "官方目录",
    "hesreallyhim": "精选榜",
    "ComposioHQ": "精选榜",
    "vercel-labs": "策展",
    "VoltAgent": "策展",
    "travisvn": "策展",
    "BehiSecc": "社区",
    "mxyhi": "社区",
    "SkillsMP": "市场（需自行核验）",
    "github": "GitHub 实时",
}


def load_catalogue():
    if not os.path.exists(CACHE):
        return []
    try:
        with open(CACHE, "r", encoding="utf-8") as f:
            return json.load(f).get("skills", [])
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] 读取 catalogue 失败: {exc}", file=sys.stderr)
        return []


def score(skill, query):
    name = (skill.get("name") or "").lower()
    desc = (skill.get("description") or "").lower()
    tags = [str(t).lower() for t in skill.get("tags", [])]
    if query == name:
        base = 100
    elif query in name:
        base = 50
    elif query in desc:
        base = 20
    elif any(query in t for t in tags):
        base = 10
    else:
        return None
    try:
        stars = int(str(skill.get("stars") or 0).replace(",", "").replace("+", ""))
    except ValueError:
        stars = 0
    source = skill.get("source", "")
    trust_bonus = 40 if SOURCE_TRUST.get(source) in ("官方", "官方目录") else 10
    return base + trust_bonus + min(stars / 1000.0, 20)


def search_local(query, limit):
    hits = []
    for skill in load_catalogue():
        s = score(skill, query)
        if s is None:
            continue
        item = dict(skill)
        item["_score"] = s
        hits.append(item)
    hits.sort(key=lambda x: -x["_score"])
    return hits[:limit]


def http_json(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "find-skill"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_github(query, limit):
    q = f"{query} skill in:name,description,topics"
    url = (
        "https://api.github.com/search/repositories?q="
        + urllib.parse.quote(q)
        + f"&sort=stars&order=desc&per_page={limit}"
    )
    try:
        data = http_json(url)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] GitHub 搜索失败（可能触发限流，稍后再试）: {exc}", file=sys.stderr)
        return []
    out = []
    for repo in data.get("items", []):
        out.append(
            {
                "name": repo["name"],
                "description": (repo.get("description") or "").strip(),
                "repo": repo["html_url"],
                "owner": repo["owner"]["login"],
                "stars": repo.get("stargazers_count", 0),
                "source": "github",
            }
        )
    return out


def search_skillsmp(query, limit):
    env_path = os.path.join(ROOT, ".env")
    key = ""
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            m = re.match(r'\s*SKILLSMP_API_KEY\s*=\s*"?([^"\s]+)"?', line)
            if m:
                key = m.group(1)
    if not key:
        return []
    url = (
        "https://skillsmp.com/api/v1/skills/search?q="
        + urllib.parse.quote(query)
        + f"&limit={limit}"
    )
    try:
        data = http_json(url, {"Authorization": f"Bearer {key}", "User-Agent": "find-skill"})
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] SkillsMP 搜索失败: {exc}", file=sys.stderr)
        return []
    items = data.get("skills") or data.get("results") or []
    out = []
    for it in items:
        out.append(
            {
                "name": it.get("name") or it.get("slug"),
                "description": (it.get("description") or "").strip(),
                "repo": it.get("repo") or it.get("url") or "",
                "stars": it.get("stars") or 0,
                "source": "SkillsMP",
            }
        )
    return out


def trust_of(skill):
    return SOURCE_TRUST.get(skill.get("source", ""), "未知来源")


def render(query, results, limit):
    if not results:
        print(f'没有找到匹配 "{query}" 的技能。')
        print("可以换关键词（更通用一点的词），或加 --source github 走实时搜索。")
        return
    print(f'找到 {len(results)} 个与 "{query}" 相关的技能：\n')
    for i, s in enumerate(results, 1):
        stars = s.get("stars") or 0
        print(f"{i}. {s.get('name')}  ·  {s.get('source')} / {trust_of(s)}  ·  ★{stars}")
        if s.get("description"):
            print(f"   {s['description'][:160]}")
        if s.get("repo"):
            print(f"   {s['repo']}")
        print()


def show_stats():
    cat = load_catalogue()
    if not cat:
        print("本地目录未初始化（cache/catalogue.json 不存在）。")
        print("当前可用：GitHub 实时搜索（--source github / all）。")
        return
    by_source, by_agent = {}, {}
    for s in cat:
        by_source[s.get("source", "?")] = by_source.get(s.get("source", "?"), 0) + 1
        for a in s.get("agents", ["claude"]):
            by_agent[a] = by_agent.get(a, 0) + 1
    print(f"本地目录共 {len(cat)} 个技能")
    print("\n按来源：")
    for k, v in sorted(by_source.items(), key=lambda x: -x[1]):
        print(f"  {k:<22}{v}")
    print("\n按适配 agent：")
    for k, v in sorted(by_agent.items(), key=lambda x: -x[1]):
        print(f"  {k:<22}{v}")


def main():
    ap = argparse.ArgumentParser(description="搜索可安装的 agent skill")
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--source", choices=["catalogue", "github", "skillsmp", "all"], default="all")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.stats:
        show_stats()
        return
    if not args.query:
        ap.error("需要搜索关键词，例如: search.py \"docker\"")

    limit = 1000 if args.all else args.limit
    query = args.query.lower().strip()

    results = []
    if args.source in ("catalogue", "all"):
        results += search_local(query, limit)
    if (args.source in ("github", "all")) and len(results) < 2:
        results += search_github(args.query, limit)
    if (args.source in ("skillsmp", "all")) and len(results) < 2:
        results += search_skillsmp(args.query, limit)
    if not args.all:
        results = results[:limit]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        render(args.query, results, limit)

    if results:
        first = results[0]
        repo = first.get("repo") or ""
        hint = repo.split("github.com/")[-1] if "github.com/" in repo else (first.get("name") or "")
        if hint:
            print(f"安装示例: python install.py {hint}")


if __name__ == "__main__":
    main()
