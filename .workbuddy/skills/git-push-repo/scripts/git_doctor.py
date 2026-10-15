# -*- coding: utf-8 -*-
"""
git 仓库体检（只读，不修改任何文件）
=====================================

用途：在执行任何 git 写操作之前，先把仓库状态、拟提交内容、安全隐患一次看清。
本脚本**只读**——不 init、不 add、不 commit，随时可以跑。

用法
----
    python scripts/git_doctor.py                    # 体检当前目录
    python scripts/git_doctor.py --path <目录>       # 体检指定目录
    python scripts/git_doctor.py --net              # 额外测远程连通性（会联网）
    python scripts/git_doctor.py --strict           # 有硬性告警时退出码 1（便于脚本串联）

退出码：正常 0；--strict 且存在硬性告警时为 1。
"""

import fnmatch
import io
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ----------------------------------------------------------------- 判定规则

# 硬性：不应提交（命中即需处理）
HARD_NAME = [
    (r"(^|/)\.env($|\.)", "环境变量文件"),
    (r"\.(key|pem|p12|pfx|jks|keystore)$", "私钥或证书文件"),
    (r"(^|/)id_(rsa|dsa|ecdsa|ed25519)$", "SSH 私钥"),
    (r"(^|/)\.(npmrc|netrc|pypirc|git-credentials)$", "凭据配置文件"),
    (r"(^|/)secrets?\.(json|ya?ml|toml|ini)$", "密钥文件"),
    (r"(^|/)credentials?\.(json|ya?ml|toml|ini)$", "凭据文件"),
    (r"__pycache__/", "Python 编译缓存"),
    (r"\.(pyc|pyo)$", "Python 编译产物"),
    (r"\.(log|tmp|bak|swp)$", "日志或临时文件"),
    (r"(^|/)_(err|out)\.txt$", "临时输出重定向文件"),
    (r"~$", "编辑器备份文件"),
]

# 软性：需人工确认（可能是正常的，也可能不该提交）
SOFT_NAME = [
    (r"(credential|secret|password|passwd|token|api[_-]?key)", "名称含凭据关键词"),
    (r"\.(sqlite3?|db|mdb|dump)$", "数据库文件"),
    (r"(^|/)urls?\d*\.txt$", "疑似临时清单文件"),
    (r"(^|/)result\.txt$", "疑似脚本运行输出"),
    (r"_predictions?\.csv$|_pred\.csv$", "疑似模型预测输出（可复现）"),
    (r"\.png$|\.jpg$|\.jpeg$", "图片文件（确认是否为运行产物）"),
]

# 文本内容里的疑似密钥
SECRET_CONTENT = [
    (r"AKIA[0-9A-Z]{16}", "AWS Access Key ID"),
    (r"gh[pousr]_[A-Za-z0-9]{30,}", "GitHub 令牌"),
    (r"sk-[A-Za-z0-9]{24,}", "OpenAI 风格密钥"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "私钥内容"),
    (r"(?i)(api[_-]?key|secret|passwd|password|token)\s*[:=]\s*[\"'][^\"']{16,}[\"']",
     "硬编码的密钥或口令"),
]

SIZE_WARN = 5 * 1024 * 1024        # 超过 5 MB 提醒
SIZE_BLOCK = 45 * 1024 * 1024      # 超过 45 MB 基本会被 GitHub 拒绝
TEXT_EXT = {".py", ".js", ".ts", ".json", ".md", ".txt", ".yml", ".yaml", ".ini",
            ".cfg", ".env", ".html", ".css", ".sh", ".bat", ".ps1", ".csv", ".toml"}

DEFAULT_IGNORE = ["node_modules/", ".git/", "__pycache__/", "dist/", "build/",
                  ".venv/", "venv/", "*.pyc", ".tmp/", ".cache/"]


# ------------------------------------------------------------------- 基础工具

def normalize_path(p):
    """把 Git Bash 风格路径转成 Windows 形式。

    Windows 上把 `/c/Users/x` 这样的 POSIX 路径原样交给原生 exe（python.exe / git.exe）
    时，它不会被自动转换：Python 会解析成 `C:\\c\\Users\\x`，git 则会把它当成
    「当前盘根目录下的 c\\Users\\x」并在那里真的建出仓库来。所以所有从命令行
    收进来的路径都必须先过这一道。
    """
    if os.name == "nt" and p and re.match(r"^/[A-Za-z](/|$)", p):
        return p[1].upper() + ":" + p[2:]
    return p


def run(args, cwd=None, timeout=60):
    """执行命令，返回 (退出码, 标准输出, 标准错误)。"""
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        dec = lambda b: (b or b"").decode("utf-8", errors="replace").strip()
        return p.returncode, dec(p.stdout), dec(p.stderr)
    except FileNotFoundError:
        return 127, "", "找不到命令：%s" % args[0]
    except subprocess.TimeoutExpired:
        return 124, "", "命令超时（%s 秒）" % timeout


def git(root, *args, **kw):
    return run(["git", "-C", root] + list(args), timeout=kw.get("timeout", 60))


def head(title):
    print("\n" + "=" * 66)
    print(title)
    print("=" * 66)


def load_ignore(root):
    pats = list(DEFAULT_IGNORE)
    p = os.path.join(root, ".gitignore")
    if os.path.exists(p):
        for line in io.open(p, encoding="utf-8", errors="replace"):
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("!"):
                continue
            pats.append(s)
    return pats


def is_ignored(rel, pats):
    rel = rel.replace("\\", "/")
    parts = rel.split("/")
    for p in pats:
        dirp = p.endswith("/")
        p2 = p.rstrip("/")
        if "/" in p2:
            if fnmatch.fnmatch(rel, p2) or fnmatch.fnmatch(rel, p2 + "/*"):
                return True
        else:
            rng = parts[:-1] if dirp else parts
            if any(fnmatch.fnmatch(seg, p2) for seg in rng):
                return True
            if not dirp and fnmatch.fnmatch(parts[-1], p2):
                return True
    return False


def walk_files(root, pats):
    """返回 (相对路径, 字节数) 列表，跳过 .git 与忽略规则命中的文件。"""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
        rel_dir = "" if rel_dir == "." else rel_dir
        dirnames[:] = [d for d in dirnames
                       if not is_ignored((rel_dir + "/" + d).lstrip("/"), pats)]
        for f in filenames:
            rel = (rel_dir + "/" + f).lstrip("/")
            if is_ignored(rel, pats):
                continue
            try:
                out.append((rel, os.path.getsize(os.path.join(dirpath, f))))
            except OSError:
                pass
    return out


# ------------------------------------------------------------------- 各段检查

def check_git_basic(root):
    print("    git 版本：", end="")
    code, out, _ = run(["git", "--version"])
    if code != 0:
        print("不可用！请先安装 Git。")
        return False
    print(out)
    return True


def check_repo(root):
    code, _, err = git(root, "rev-parse", "--is-inside-work-tree")
    if code != 0:
        print("    仓库状态：尚未初始化（没有 .git 目录）")
        print("    → 需要走「首次推送」流程：git init → 提交 → 关联远程 → 推送")
        return False

    print("    仓库状态：已初始化")
    for label, args in (("当前分支", ["branch", "--show-current"]),
                        ("提交数量", ["rev-list", "--count", "HEAD"]),
                        ("最近提交", ["log", "-1", "--pretty=format:%h %ad %s",
                                     "--date=short"])):
        c, o, _ = git(root, *args)
        print("    %s：%s" % (label, o if c == 0 and o else "（无）"))

    c, o, _ = git(root, "remote", "-v")
    print("    远程仓库：%s" % (o.replace("\n", " | ") if o else "（未配置）"))

    name = git(root, "config", "user.name")[1]
    mail = git(root, "config", "user.email")[1]
    ok_id = bool(name and mail)
    print("    提交身份：%s <%s>%s" % (name or "（未设置）", mail or "（未设置）",
                                    "" if ok_id else "   ← 需先配置，否则无法提交"))
    return True


def check_worktree(root, has_git):
    pats = load_ignore(root)
    if has_git:
        c, o, _ = git(root, "status", "--porcelain=v1", "--untracked-files=all")
        staged = modified = untracked = deleted = 0
        pending = []
        for line in o.splitlines():
            if len(line) < 3:
                continue
            x, y, path = line[0], line[1], line[3:]
            if x != " " and x != "?":
                staged += 1
            if y == "M":
                modified += 1
            if y == "D" or x == "D":
                deleted += 1
            if line.startswith("??"):
                untracked += 1
            pending.append(path)
        print("    已暂存 %d 个 / 已修改未暂存 %d 个 / 已删除 %d 个 / 未跟踪 %d 个"
              % (staged, modified, deleted, untracked))
        files = []
        for rel in pending:
            fp = os.path.join(root, rel.replace("/", os.sep))
            files.append((rel, os.path.getsize(fp) if os.path.isfile(fp) else 0))
    else:
        files = walk_files(root, pats)
        print("    工作区文件：%d 个（仓库未初始化，按内置规则 + .gitignore 估算）" % len(files))

    total = sum(s for _, s in files)
    print("    潜在提交总量：%d 个文件 / %.2f MB" % (len(files), total / 1048576.0))
    return files


def check_safety(root, files):
    hard, soft, big, secrets = [], [], [], []

    for rel, size in files:
        low = rel.lower()
        for pat, why in HARD_NAME:
            if re.search(pat, low):
                hard.append((rel, why))
                break
        else:
            for pat, why in SOFT_NAME:
                if re.search(pat, low):
                    soft.append((rel, why))
                    break
        if size > SIZE_WARN:
            big.append((rel, size))

    # 内容扫描（只查小体积文本文件，避免读爆内存）
    for rel, size in files:
        if size > 512 * 1024 or os.path.splitext(rel)[1].lower() not in TEXT_EXT:
            continue
        if any(rel == h[0] for h in hard):
            continue
        try:
            with io.open(os.path.join(root, rel.replace("/", os.sep)),
                         encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        for pat, why in SECRET_CONTENT:
            if re.search(pat, text, re.M):
                secrets.append((rel, why))
                break

    # 重复文件：同名又同大小，出现在不止一个目录
    seen = {}
    for rel, size in files:
        seen.setdefault((os.path.basename(rel), size), []).append(rel)
    dup = [(k[0], k[1], v) for k, v in seen.items() if len(v) > 1]

    # ---- 输出
    print("    [硬性告警] 不应提交：%d 项" % len(hard))
    for rel, why in hard[:20]:
        print("      ✗ %s（%s）" % (rel, why))
    print("    [软性提示] 需人工确认：%d 项" % len(soft))
    for rel, why in soft[:20]:
        print("      ? %s（%s）" % (rel, why))
    print("    [疑似密钥] 文件内容命中：%d 项" % len(secrets))
    for rel, why in secrets[:20]:
        print("      ! %s（%s）" % (rel, why))
    print("    [大文件] 超过 %.0f MB：%d 项" % (SIZE_WARN / 1048576.0, len(big)))
    for rel, size in sorted(big, key=lambda x: -x[1])[:10]:
        flag = "  ← 超过 45 MB，GitHub 会直接拒收" if size > SIZE_BLOCK else ""
        print("      ▲ %s（%.2f MB）%s" % (rel, size / 1048576.0, flag))
    print("    [重复文件] 同名同大小出现在多处：%d 组" % len(dup))
    for name, size, where in dup[:10]:
        print("      = %s（%.2f MB）× %d：%s"
              % (name, size / 1048576.0, len(where), "、".join(where)))

    if not (hard or soft or secrets or big or dup):
        print("    ✓ 未发现需要处理的项目")

    return len(hard), len(secrets), len(big)


def check_net(root):
    c, o, _ = git(root, "remote", "get-url", "origin")
    if c != 0 or not o:
        print("    未配置 origin，跳过连通性检查")
        return 0
    print("    正在测试 %s ..." % o)
    code, out, err = git(root, "ls-remote", "--exit-code", o, "HEAD", timeout=45)
    if code == 0:
        print("    ✓ 可访问；远程 HEAD：%s" % (out.split()[0] if out else "（空仓库）"))
        return 1
    print("    ✗ 不可访问或需要认证：%s" % (err or out or "未知原因"))
    print("      → 若为认证失败，需在本机终端完成一次登录；详见 references/troubleshooting.md")
    return 0


def check_remote_history(root):
    """远程已有历史时，直接 init + push 会失败，需要走 overlay 策略。"""
    c, url, _ = git(root, "remote", "get-url", "origin")
    if c != 0 or not url:
        return None
    code, out, _ = git(root, "ls-remote", "--exit-code", url, "HEAD", timeout=45)
    if code != 0:
        return None
    return bool(out.strip())


# ---------------------------------------------------------------------- main

def main():
    root = "."
    if "--path" in sys.argv and sys.argv.index("--path") + 1 < len(sys.argv):
        root = sys.argv[sys.argv.index("--path") + 1]
    root = os.path.abspath(normalize_path(root))

    print("git 仓库体检报告")
    print("目标目录：%s" % root)
    print("（本脚本只读，不会修改任何文件）")

    head("[1/5] 环境与身份")
    if not check_git_basic(root):
        return 1

    head("[2/5] 仓库状态")
    has_git = check_repo(root)

    head("[3/5] 工作区与拟提交清单")
    files = check_worktree(root, has_git)

    head("[4/5] 安全检查")
    n_hard, n_secret, n_big = check_safety(root, files)

    head("[5/5] 远程连通性")
    if "--net" in sys.argv:
        reachable = check_net(root)
        hist = check_remote_history(root) if reachable else None
        if hist is True:
            print("    远程已有提交历史 → 推送策略应选 overlay（不要直接 init + push）")
        elif hist is False:
            print("    远程是空仓库 → 可以走 init + push（首次推送）")
    else:
        print("    已跳过（加 --net 可在联网环境下检测）")

    head("结论")
    problems = n_hard + n_secret + n_big
    if problems:
        print("    发现 %d 项需要先处理的问题（见 [4/5]）。处理完再执行写操作。" % problems)
    else:
        print("    未发现阻断性问题，可以进入写操作流程（git_flow.py）。")
    if not has_git:
        print("    仓库尚未初始化：下一步应走「首次推送」流程。")
    print("    下一步：python scripts/git_flow.py --dry-run   （先看要执行哪些命令）")

    if "--strict" in sys.argv and problems:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
