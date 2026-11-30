#!/usr/bin/env python3
"""find-skill 安装器（无 git 依赖，Windows / 跨平台）

用法:
    python install.py owner/repo
    python install.py https://github.com/user/skill-repo
    python install.py owner/monorepo --name sub-skill
    python install.py owner/repo --dest <技能根目录>   # 测试用

做的事：
    1. 下载仓库 zip（依次尝试 main / master 分支）
    2. 在最多 4 层深度内查找 SKILL.md（支持 monorepo 子技能）
    3. 复制到技能根目录下的 <技能名>/，并把 frontmatter 规范成 name + description
"""
import argparse
import io
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DEST = os.path.dirname(os.path.dirname(HERE))  # .user_skills


def parse_source(src):
    src = src.strip().rstrip("/")
    m = re.search(r"github\.com/([^/]+)/([^/#?]+)", src)
    if m:
        return m.group(1), re.sub(r"\.git$", "", m.group(2))
    if re.match(r"^[\w.-]+/[\w.-]+$", src):
        owner, repo = src.split("/")
        return owner, repo
    raise SystemExit(f"无法解析来源: {src}（期望 owner/repo 或 GitHub URL）")


def download_zip(owner, repo):
    last_exc = None
    for branch in ("main", "master"):
        url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "find-skill"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return zipfile.ZipFile(io.BytesIO(resp.read()))
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
    raise SystemExit(f"下载失败 {owner}/{repo}: {last_exc}")


def find_skill_dirs(zf, name_filter=None):
    names = [
        n
        for n in zf.namelist()
        if os.path.basename(n).lower() == "skill.md" and not n.endswith("/")
    ]
    found = []
    for n in names:
        depth = n.count("/")
        if depth > 4:
            continue
        found.append(n)
    if name_filter:
        exact = [n for n in found if name_filter.lower() in n.lower()]
        if exact:
            found = exact
    return found


def normalize_frontmatter(path, fallback_name):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    if not text.lstrip().startswith("---"):
        header = f"---\nname: {fallback_name}\ndescription: 由 find-skill 安装，暂无描述。\n---\n\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(header + text)
        return
    parts = text.split("---", 2)
    if len(parts) < 3:
        return
    body = parts[1]
    if not re.search(r"^name:", body, re.M):
        body = f"name: {fallback_name}\n" + body
    if not re.search(r"^description:", body, re.M):
        body = body.rstrip() + "\ndescription: 由 find-skill 安装，暂无描述。\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write("---" + body + "---" + parts[2])


def main():
    ap = argparse.ArgumentParser(description="从 GitHub 安装一个 skill")
    ap.add_argument("source", help="owner/repo 或 GitHub URL")
    ap.add_argument("--name", help="monorepo 中指定子技能名（路径包含该字符串）")
    ap.add_argument("--dest", default=DEFAULT_DEST, help="技能根目录")
    ap.add_argument("--force", action="store_true", help="已存在时覆盖")
    args = ap.parse_args()

    owner, repo = parse_source(args.source)
    zf = download_zip(owner, repo)
    candidates = find_skill_dirs(zf, args.name)

    if not candidates:
        raise SystemExit(f"{owner}/{repo} 里没找到 SKILL.md（深度 ≤4）")
    if len(candidates) > 1 and args.name is None:
        print("该仓库包含多个 SKILL.md，请用 --name 指定其一：")
        for c in candidates:
            print("  " + c)
        raise SystemExit(1)

    target_md = candidates[0]
    parts = target_md.split("/")
    # zip 内路径形如 <repo>-main/skills/<name>/skill.md，首段是仓库根，需剥掉
    top = parts[0] if len(parts) > 1 else ""
    rel_parts = parts[1:-1] if top else parts[:-1]
    inner_dir = "/".join(rel_parts)
    slug = args.name.split("/")[-1] if args.name else (rel_parts[-1] if rel_parts else repo)
    slug = re.sub(r"[^A-Za-z0-9._-]", "-", slug).strip("-").lower()
    if not slug:
        slug = re.sub(r"[^A-Za-z0-9._-]", "-", repo).strip("-").lower()

    dest = os.path.join(args.dest, slug)
    if os.path.exists(dest) and not args.force:
        raise SystemExit(f"目标已存在: {dest}（加 --force 覆盖）")

    with tempfile.TemporaryDirectory() as tmp:
        zf.extractall(tmp)
        roots = os.listdir(tmp)
        base = os.path.join(tmp, roots[0]) if len(roots) == 1 else tmp
        src = os.path.join(base, inner_dir) if inner_dir else base
        if not os.path.isdir(src):
            raise SystemExit(f"解压后路径不存在: {src}")
        if os.path.exists(dest):
            shutil.rmtree(dest)
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    normalize_frontmatter(os.path.join(dest, _md_name(dest)), slug)
    print(f"已安装: {slug}")
    print(f"路径: {dest}")
    print("重开一轮对话后该技能即可被识别。")


def _md_name(dest):
    """找到 dest 下的 skill.md（大小写不敏感）并统一成 SKILL.md。"""
    for name in os.listdir(dest):
        if name.lower() == "skill.md":
            if name != "SKILL.md":
                os.replace(os.path.join(dest, name), os.path.join(dest, "SKILL.md"))
            return "SKILL.md"
    raise SystemExit(f"复制后未找到 SKILL.md: {dest}")


if __name__ == "__main__":
    main()
