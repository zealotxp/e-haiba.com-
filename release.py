#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
官网发布脚本：自动 写 CHANGELOG + 递增版本号 + git commit + tag + push。
用法（在仓库目录执行）：
    python release.py "本次改动的一句话描述"
说明：
    - 版本号从 CHANGELOG.md 顶部读取，每次递增修订号（x.y.Z+1）。
    - 需要环境变量 GH_TOKEN（GitHub PAT）用于推送，未设置则走无 token 的 remote。
    - 推送时通过 `git -c url...insteadOf` 注入 token，不写入 .git/config。
"""
import sys, re, os, subprocess, datetime

REPO = os.path.dirname(os.path.abspath(__file__))
CHANGELOG = os.path.join(REPO, "CHANGELOG.md")
TOKEN = os.environ.get("GH_TOKEN", "")


def get_version():
    if os.path.exists(CHANGELOG):
        m = re.search(r'^## v(\d+)\.(\d+)\.(\d+)', open(CHANGELOG, encoding="utf-8").read(), re.M)
        if m:
            return int(m.group(1)), int(m.group(2)), int(m.group(3))
    return 1, 0, 0


def bump(ver):
    return (ver[0], ver[1], ver[2] + 1)


def update_changelog(ver, desc):
    date = datetime.date.today().isoformat()
    block = f"## v{ver[0]}.{ver[1]}.{ver[2]} - {date}\n\n- {desc}\n\n"
    content = open(CHANGELOG, encoding="utf-8").read()
    # 把新版本块插入到第一个版本标题之前，保持顶部说明文字在最上面
    idx = content.find("\n## v")
    if idx == -1:
        if content.startswith("# "):
            head, rest = content.split("\n", 1)
            new = head + "\n\n" + block + rest
        else:
            new = "# 更新记录 Changelog\n\n" + block + content
    else:
        new = content[:idx + 1] + block + content[idx + 1:]
    open(CHANGELOG, "w", encoding="utf-8").write(new)


def git(args, use_token=False):
    cmd = ["git", "-C", REPO]
    if use_token and TOKEN:
        cmd += ["-c", f"url.https://{TOKEN}@github.com/.insteadOf=https://github.com/"]
    cmd += args
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        if args[0] == "push":
            print(f"[release] 推送失败：{e}", file=sys.stderr)
            print("[release] 提示：请检查 GH_TOKEN 是否有效，或直接在 GitHub 重新生成 Personal Access Token 后重试。", file=sys.stderr)
            print("[release] 本地 commit 与 tag 已保留，拿到新 token 后可单独执行：git push origin main <tag>", file=sys.stderr)
        raise


def main():
    desc = sys.argv[1] if len(sys.argv) > 1 else "更新"
    ver = bump(get_version())
    tag = f"v{ver[0]}.{ver[1]}.{ver[2]}"
    update_changelog(ver, desc)

    git(["add", "-A"])
    git(["commit", "-q", "-m", f"release: {tag} - {desc}"])
    git(["tag", tag])
    # push main + tags
    git(["push", "origin", "main"], use_token=True)
    git(["push", "origin", tag], use_token=True)
    print(f"[release] {tag} 已发布并推送：{desc}")


if __name__ == "__main__":
    main()
