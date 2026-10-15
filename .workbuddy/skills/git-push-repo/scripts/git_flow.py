# -*- coding: utf-8 -*-
"""
git 全流程执行器（默认只演示，不真正执行）
==========================================

把「本地目录 → 远程仓库」的完整流程一次性走完，并在动手前把要执行的命令全部打印出来。
默认是 --dry-run（只打印），必须显式加 --yes 才会真正执行。

支持的两种情况
--------------
init    ：远程是空仓库、本地也没有 .git → git init → 提交 → 关联远程 → 推送
overlay ：远程**已有提交历史**、本地没有 .git（或还没有提交）→ 先把 HEAD 对齐到远程最新提交，
          再以本地文件为准提交、推送。这样既保留远程历史，又不会产生不相干的两条历史线。

为什么不能对已有历史的远程直接 init + push
------------------------------------------
那会产生两条互不相关的根提交，推送被拒（non-fast-forward / unrelated histories），
强行 --force 会覆盖掉远程原有的提交。overlay 用 `git reset --mixed <remote>` 绕开这个问题：
它只移动 HEAD、不碰工作区，所以本地文件一个都不会丢。

用法
----
    python scripts/git_flow.py --dry-run                 # 只看要跑哪些命令（默认就是它）
    python scripts/git_flow.py --yes                      # 真正执行
    python scripts/git_flow.py --yes --message "feat: 更新资料"
    python scripts/git_flow.py --yes --remote https://github.com/用户/仓库.git
    python scripts/git_flow.py --yes --keep-remote-only   # 保留远程独有的文件，不提交它们的删除
    python scripts/git_flow.py --yes --no-push            # 只在本地提交，先不推送

安全策略
--------
执行前会自动跑一遍安全扫描（复用 git_doctor 的规则）。命中硬性告警（密钥、缓存、日志等）
会直接中止；确有必要时可加 --allow-risky 强行继续，但请注意后果。
本脚本永远不会执行 git push --force，也永远不会执行 git reset --hard / git clean。
"""

import io
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import git_doctor as doc
except Exception:
    doc = None


def normalize_path(p):
    """把 Git Bash 风格路径（/c/Users/...）转成 Windows 形式（C:/Users/...）。

    不转换的话，git.exe 会把 `/c/Users/...` 理解成「当前盘根下的 c\\Users\\...」，
    于是仓库被建到 `C:\\c\\Users\\...` 去了 —— 本机最容易踩的一个坑。
    """
    if doc is not None:
        return doc.normalize_path(p)
    if os.name == "nt" and p and re.match(r"^/[A-Za-z](/|$)", p):
        return p[1].upper() + ":" + p[2:]
    return p


def run(args, cwd=None, timeout=300):
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        dec = lambda b: (b or b"").decode("utf-8", errors="replace").strip()
        return p.returncode, dec(p.stdout), dec(p.stderr)
    except FileNotFoundError:
        return 127, "", "找不到命令：%s" % args[0]
    except subprocess.TimeoutExpired:
        return 124, "", "命令超时（%s 秒）" % timeout


def git(root, *args, **kw):
    return run(["git", "-C", root] + list(args), timeout=kw.get("timeout", 300))


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def flag(name):
    return name in sys.argv


def remote_default_branch(remote, timeout=60):
    """问远程：你的默认分支叫什么（可能是 main，也可能是 master）。

    用 `git ls-remote --symref <url> HEAD`，它会回一行 `ref: refs/heads/xxx HEAD`。
    拿不到就返回 None，由调用方回退到默认值。
    """
    code, out, _ = run(["git", "ls-remote", "--symref", remote, "HEAD"], timeout=timeout)
    if code != 0:
        return None
    for line in out.splitlines():
        m = re.match(r"^ref:\s+refs/heads/(\S+)\s+HEAD\s*$", line.strip())
        if m:
            return m.group(1)
    return None


def ref_exists(root, ref):
    return git(root, "rev-parse", "--verify", "--quiet", ref)[0] == 0


def staged_deletions(root):
    """返回「已暂存为删除」的文件列表（即远程有、本地没有的那些）。

    带 -c core.quotePath=false：否则含中文的文件名会被 git 输出成 "\\346\\226\\207"
    这种转义形式，后续拿它去 restore 就找不到文件了。
    """
    code, out, _ = git(root, "-c", "core.quotePath=false",
                       "diff", "--cached", "--name-only", "--diff-filter=D")
    return [p for p in out.splitlines() if p.strip()] if code == 0 else []


class Planner(object):
    """收集要执行的命令；--dry-run 时只打印，--yes 时按序执行。

    一旦某一步失败，后面的写操作全部跳过——宁可少做，不可带着错误状态继续改仓库。
    """

    def __init__(self, root, execute):
        self.root = root
        self.execute = execute
        self.steps = []
        self.failed = None          # 只记录第一个失败（它才是根因）
        self.skipped = 0

    def step_call(self, title, fn, note="reports"):
        """执行自定义动作：需要「先看上一步结果、再决定跑什么命令」时用。"""
        num = len(self.steps) + 1
        print("\n[%d] %s" % (num, title))
        if note:
            print("     说明：%s" % note)
        if not self.execute or self.failed is not None:
            print("     （试运行或已中止，跳过）")
            return
        ok, msg = fn()
        print("     %s %s" % ("✓" if ok else "✗", msg))
        if not ok and self.failed is None:
            self.failed = (title, 1, msg)

    def step(self, title, args, allow_fail=False, note="", verify=None):
        num = len(self.steps) + 1
        printable = " ".join('"%s"' % a if " " in a else a for a in args)
        print("\n[%d] %s" % (num, title))
        if note:
            print("     说明：%s" % note)
        print("     $ %s" % printable)
        self.steps.append(args)

        if not self.execute:
            return 0, "", ""

        if self.failed is not None and not allow_fail:
            self.skipped += 1
            print("     ⤼ 已中止：前一步失败，跳过这一写操作")
            return None, "", ""

        code, out, err = run(args, cwd=self.root)
        if out:
            print("     " + out.replace("\n", "\n     "))
        if code != 0:
            print("     ✗ 退出码 %d" % code)
            if err:
                print("     " + err.replace("\n", "\n     "))
            if allow_fail:
                print("     （按设计忽略此步失败，继续）")
            elif self.failed is None:
                self.failed = (title, code, err or out or "退出码 %d" % code)
            return code, out, err

        print("     ✓ 完成")

        if verify is not None:
            okv, msg = verify()
            if not okv:
                print("     ✗ 校验未通过：%s" % msg)
                if self.failed is None:
                    self.failed = (title + "（校验）", 1, msg)
                return code, out, msg
            print("     ✓ 校验通过：%s" % msg)

        return code, out, err


def main():
    root = os.path.abspath(normalize_path(arg("--path", ".")))
    execute = flag("--yes")
    remote = normalize_path(arg("--remote")) if arg("--remote") else None
    remote_name = arg("--remote-name", "origin")
    branch = arg("--branch")
    message = arg("--message", "chore: 同步本地项目文件")
    strategy = arg("--strategy", "auto")
    keep_remote_only = flag("--keep-remote-only")
    do_push = not flag("--no-push")
    allow_risky = flag("--allow-risky")

    print("=" * 66)
    print("git 全流程执行器  ——  %s" % ("实际执行" if execute else "试运行（只打印，不改动任何东西）"))
    print("=" * 66)
    print("目标目录：%s" % root)

    # ---------------------------------------------------------- 1. 前置检查
    print("\n--- 阶段 1：前置检查 ---")
    if run(["git", "--version"])[0] != 0:
        print("✗ 未检测到 git，请先安装。")
        return 1

    has_git = git(root, "rev-parse", "--is-inside-work-tree")[0] == 0
    name = git(root, "config", "user.name")[1]
    mail = git(root, "config", "user.email")[1]
    print("本地 .git：%s" % ("已存在" if has_git else "不存在（将执行 git init）"))
    print("提交身份：%s <%s>" % (name or "（未设置）", mail or "（未设置）"))
    if not (name and mail):
        print("✗ 缺少 user.name / user.email，无法提交。请先执行：")
        print('    git config --global user.name "你的名字"')
        print('    git config --global user.email "你的邮箱"')
        return 1

    if not remote:
        remote = git(root, "remote", "get-url", remote_name)[1] or None
    if do_push and not remote:
        print("✗ 没有可用的远程地址。请用 --remote <URL> 指定，或先 git remote add origin <URL>。")
        return 1
    print("远程地址：%s" % (remote or "（不推送，跳过）"))

    # 远程是否已有历史
    remote_has_history = False
    remote_known = False
    detected_branch = None
    if remote:
        code, out, _ = run(["git", "ls-remote", "--exit-code", remote, "HEAD"], timeout=60)
        if code == 0:
            remote_known = True
            remote_has_history = bool(out.strip())
            print("远程可达：是；远程已有提交：%s" % ("是" if remote_has_history else "否（空仓库）"))
        else:
            print("远程可达：否（可能是网络或认证问题，详见 references/troubleshooting.md）")
            if strategy == "auto":
                print("→ 无法确认远程是否已有提交，下面选出的策略只是保守猜测。")
        if remote_has_history:
            detected_branch = remote_default_branch(remote)
            if detected_branch:
                print("远程默认分支：%s" % detected_branch)

    if not branch:
        branch = detected_branch or "main"
    print("目标分支：%s%s" % (branch, "" if arg("--branch") else "（未显式指定，取远程默认分支）"))

    local_has_commit = has_git and git(root, "rev-list", "--count", "HEAD")[0] == 0 and \
        git(root, "rev-list", "--count", "HEAD")[1] not in ("", "0")

    if strategy == "auto":
        if remote_has_history and not local_has_commit:
            strategy = "overlay"
        else:
            strategy = "init" if not has_git else "commit"
        if remote and not remote_known:
            print("选用策略：%s（⚠ 远程状态未知，这是保守猜测）" % strategy)
            if strategy == "init":
                print("  ⚠ 如果这个远程其实已有提交（例如建仓时勾了 Add a README），")
                print("    init 策略会在推送那一步被 non-fast-forward 拒绝。")
                print("    确认远程已有历史时请改用：--strategy overlay")
        else:
            print("选用策略：%s" % strategy)
    else:
        print("选用策略：%s（手动指定）" % strategy)

    # ---------------------------------------------------------- 2. 安全检查
    print("\n--- 阶段 2：安全检查（复用 git_doctor 规则）---")
    if doc is None:
        print("! 无法载入 git_doctor.py，跳过自动安全扫描。建议先单独运行它。")
    else:
        files = doc.walk_files(root, doc.load_ignore(root))
        n_hard, n_secret, n_big = doc.check_safety(root, files)
        if n_hard or n_secret:
            print("\n✗ 存在硬性风险项（%d 项不应提交 + %d 项疑似密钥）。"
                  % (n_hard, n_secret))
            if not allow_risky:
                print("  已中止。请先清理或加入 .gitignore，再重跑本流程。")
                print("  确实要带着这些文件提交时，加 --allow-risky（不推荐）。")
                return 2
            print("  --allow-risky 已指定，继续执行。请自行确认后果。")
        elif n_big:
            print("\n! 有 %d 个超过 5 MB 的文件（见上表）。确认无误再继续。" % n_big)
        else:
            print("\n✓ 未发现阻断性问题。")

    # ---------------------------------------------------------- 3. 规划命令
    print("\n--- 阶段 3：执行计划 ---")
    pl = Planner(root, execute)

    if strategy in ("init", "overlay"):
        pl.step("初始化本地仓库（默认分支 %s）" % branch, ["git", "init", "-b", branch])
        pl.step("关联远程仓库", ["git", "remote", "add", remote_name, remote],
                allow_fail=True, note="若已存在同名远程，这一步会失败，属正常")
        pl.step("把远程地址校正为本次目标",
                ["git", "remote", "set-url", remote_name, remote],
                note="上一步若因「已存在」而失败，这一句会把地址纠正过来，"
                     "避免推到一个不是本次目标的仓库")
        if strategy == "overlay":
            def _verify_fetch():
                code, sha, _ = git(root, "rev-parse", "--verify", "FETCH_HEAD")
                if code == 0 and sha:
                    return True, "已取到远程 %s 的最新提交 %s" % (branch, sha[:8])
                return False, ("没取到 %s 分支：远程可能没有这个分支名。"
                               "用 --branch 指定正确分支后重试。" % branch)

            pl.step("抓取远程分支 %s" % branch,
                    ["git", "fetch", remote_name, branch],
                    note="只取目标分支，结果放在 FETCH_HEAD 里",
                    verify=_verify_fetch)
            pl.step("把 HEAD 对齐到远程最新提交（只动指针，不动工作区文件）",
                    ["git", "reset", "--mixed", "FETCH_HEAD"],
                    note="reset --mixed 不修改任何工作区文件，本地文件一个都不会丢。"
                         "对齐之后新提交的父提交就是远程最新提交，推送即为快进，"
                         "不会产生两条互不相干的历史。这里刻意用 FETCH_HEAD 而不是 "
                         "origin/%s：后者需要 git 成功写入远程跟踪引用，某些环境（含本机沙箱）"
                         "会丢弃这类写入，用 FETCH_HEAD 则没有这个依赖" % branch)
        pl.step("暂存全部变更", ["git", "add", "-A"])
        if strategy == "overlay":
            if keep_remote_only:
                def _unstage_deletions():
                    paths = staged_deletions(root)
                    if not paths:
                        return True, "没有需要保留的删除项（本地与远程的文件集合一致）"
                    for p in paths:
                        git(root, "restore", "--staged", "--", p)
                    return True, ("已保留远程独有的 %d 个文件（不提交它们的删除）：%s"
                                  % (len(paths), "、".join(paths[:8])
                                     + ("…" if len(paths) > 8 else "")))

                pl.step_call(
                    "保留远程独有的文件（取消暂存这些删除）", _unstage_deletions,
                    note="`git add -A` 会把「远程有、本地没有」的文件记成删除。"
                         "加了 --keep-remote-only 就把这些删除撤回，远程的独有文件继续留在仓库里")
            else:
                def _report_deletions():
                    paths = staged_deletions(root)
                    if not paths:
                        return True, "没有会被删除的文件"
                    return True, ("注意：以下 %d 个远程独有的文件将被删除：%s"
                                  % (len(paths), "、".join(paths[:8])
                                     + ("…" if len(paths) > 8 else "")))

                pl.step_call(
                    "报告：本次以本地为准，哪些远程文件会被删除", _report_deletions,
                    note="这里只报告、不改动暂存区。若要保留它们，重跑时加 --keep-remote-only")
        pl.step("提交", ["git", "commit", "-m", message])
        if do_push:
            pl.step("推送并建立跟踪关系",
                    ["git", "push", "-u", remote_name, branch],
                    note="首次推送；如仓库需要认证，可能需要在终端完成一次登录")
    else:  # commit：已有仓库且已有提交，只做增量
        pl.step("查看当前状态", ["git", "status", "-sb"])
        pl.step("暂存全部变更", ["git", "add", "-A"])
        pl.step("提交", ["git", "commit", "-m", message], allow_fail=True,
                note="若没有变更，这一步会报 nothing to commit，属正常")
        if do_push:
            pl.step("推送并建立跟踪关系",
                    ["git", "push", "-u", remote_name, branch],
                    note="显式指定远程与分支，不依赖本地已有的跟踪配置")
        pl.step("推送后核对", ["git", "log", "--oneline", "-3"])

    if not execute:
        print("\n" + "=" * 66)
        print("以上为试运行结果，未改动任何文件。")
        print("确认无误后，加 --yes 真正执行：")
        print("    python scripts/git_flow.py --yes" + (" --remote %s" % remote if remote else ""))
        print("=" * 66)
        return 0

    # ---------------------------------------------------------- 4. 结果
    print("\n--- 阶段 4：结果 ---")
    if pl.failed:
        title, code, err = pl.failed
        print("✗ 步骤「%s」失败（退出码 %s）—— 这是第一个失败，也是根因" % (title, code))
        if err:
            print(err)
        if pl.skipped:
            print("\n为安全起见，后续 %d 个写操作已跳过。仓库里可能留下了「已 init 但没提交」"
                  "或「已提交但没推送」的半成品状态，按上面报错修好后可重跑本流程。" % pl.skipped)
        print("\n常见原因与处置见 references/troubleshooting.md。")
        return 3

    code, out, _ = git(root, "status", "-sb")
    print(out or "（状态未知）")
    code, out, _ = git(root, "log", "--oneline", "-3")
    print("\n最近提交：\n%s" % (out or "（无）"))
    if do_push and remote:
        code, out, _ = run(["git", "ls-remote", "--exit-code", remote, "HEAD"], timeout=60)
        if code == 0:
            print("\n✓ 远程 HEAD 现在是：%s" % out.split()[0])
    print("\n全部完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
