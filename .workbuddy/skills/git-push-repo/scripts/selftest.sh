#!/usr/bin/env bash
# git-push-repo 技能自检
# =====================
# 用本地 bare 仓库冒充「远程」，把三条路径各真跑一遍：
#   A. init             远程是空仓库
#   B. overlay          远程已有提交历史（初学者最容易翻车的那条）
#   C. keep-remote-only 远程有、本地没有的文件是否被保住
# 全程不联网，不碰任何真实仓库。
#
# 用法：
#   bash scripts/selftest.sh
#   PYTHON=/path/to/python bash scripts/selftest.sh
#   WORK_DIR=/some/existing/junk bash scripts/selftest.sh   # 指定临时目录
#   CLEAN=1 bash scripts/selftest.sh                        # 跑完自动删掉临时目录
#
# 默认**不**自动删除临时目录，只把路径打印出来，避免误删；需要自动清理时显式给 CLEAN=1。
# 全部通过时退出码 0。
#
# 为什么到处都要过一遍 winp()：
# 在 Windows 的 Git Bash 里，把 /c/Users/xxx 这种 POSIX 绝对路径当参数交给原生 exe
# （git.exe、python.exe）时它不会被自动转换 —— git 会把仓库真的建到
# C:\c\Users\xxx 去，python 会说找不到脚本。所有交给原生程序的路径都必须先
# 用 `cygpath -m` 转成 C:/Users/xxx 这种形式。

set -u

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ROOT="$(cd "$SKILL_DIR/../../.." && pwd)"
WORK="${WORK_DIR:-$ROOT/.workbuddy/_gitflow_selftest}"
DOCTOR="$SKILL_DIR/scripts/git_doctor.py"
FLOW="$SKILL_DIR/scripts/git_flow.py"
PY="${PYTHON:-python}"

pass=0
fail=0

ok()   { echo "  ✓ $1"; pass=$((pass + 1)); }
bad()  { echo "  ✗ $1"; fail=$((fail + 1)); }
step() { echo; echo "--- $1 ---"; }

winp() {  # POSIX 路径 → 原生程序能正确理解的路径
    if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi
}

make_fixture() {   # $1 = 目录：造一份「本地」内容
    mkdir -p "$1"
    printf '本地版本的 README\n' > "$1/README.md"
    printf 'print("hello")\n'    > "$1/main.py"
}

seed_remote() {    # $1 = bare 远程路径：造出「远程已有历史」的状态
    local bare="$1" seed="$WORK/_seed"
    rm -rf "$seed"
    git clone -q "$(winp "$bare")" "$(winp "$seed")"
    (
        cd "$seed" || exit 1
        git config user.name  selftest
        git config user.email selftest@local
        printf '远程原有的说明文件\n' > remote-only.md
        printf '远程版本的 README\n'  > README.md
        git add -A
        git commit -q -m "seed: 远程历史"
        git push -q origin HEAD
    )
}

count_remote() {   # $1 = bare 远程路径 → 输出 main 分支的提交数
    ( cd "$1" && git rev-list --count main 2>/dev/null ) || echo 0
}

remote_has() {     # $1 = bare 远程路径, $2 = 文件名
    (cd "$1" && git ls-tree -r --name-only main) 2>/dev/null | grep -q "^$2$"
}

command -v git >/dev/null 2>&1 || { echo "未找到 git，无法自检"; exit 1; }

echo "技能目录  ：$SKILL_DIR"
echo "项目根目录：$ROOT"
echo "临时目录  ：$WORK"
echo "Python    ：$($PY --version 2>&1)"

mkdir -p "$WORK"

# ============================================================ A. init 路径
step "A. 远程为空仓库 —— 应判定 init 策略"
A_REMOTE="$WORK/a/remote.git"
A_LOCAL="$WORK/a/local"
mkdir -p "$WORK/a"
git init --bare -q -b main "$(winp "$A_REMOTE")"
make_fixture "$A_LOCAL"

if $PY "$(winp "$FLOW")" --path "$A_LOCAL" --yes --remote "$A_REMOTE" --branch main \
        --message "test: init 路径" > "$WORK/a.log" 2>&1; then
    ok "流程执行成功"
else
    bad "流程执行失败（见 $WORK/a.log）"
fi

n=$(count_remote "$A_REMOTE")
[ "$n" = "1" ] && ok "远程得到 1 个提交" || bad "远程提交数异常：$n（期望 1）"

if remote_has "$A_REMOTE" "README.md"; then
    ok "远程包含本地文件 README.md"
else
    bad "远程缺少 README.md"
fi

# ============================================================ B. overlay 路径
step "B. 远程已有历史 —— 应判定 overlay 策略，且不覆盖远程历史"
B_REMOTE="$WORK/b/remote.git"
B_LOCAL="$WORK/b/local"
mkdir -p "$WORK/b"
git init --bare -q -b main "$(winp "$B_REMOTE")"
seed_remote "$B_REMOTE"
SEED_SHA=$( (cd "$B_REMOTE" && git rev-parse main) )

make_fixture "$B_LOCAL"
printf '本地改写过的 README\n' > "$B_LOCAL/README.md"

if $PY "$(winp "$FLOW")" --path "$B_LOCAL" --dry-run --remote "$B_REMOTE" 2>&1 \
        | grep -q '选用策略：overlay'; then
    ok "试运行自动判定为 overlay"
else
    bad "试运行未判定为 overlay"
fi

if $PY "$(winp "$FLOW")" --path "$B_LOCAL" --yes --remote "$B_REMOTE" \
        --message "test: overlay 路径" > "$WORK/b.log" 2>&1; then
    ok "流程执行成功"
else
    bad "流程执行失败（见 $WORK/b.log）"
fi

n=$(count_remote "$B_REMOTE")
[ "$n" = "2" ] && ok "远程共 2 个提交（原 1 + 新 1）" || bad "远程提交数异常：$n（期望 2）"

if (cd "$B_REMOTE" && git merge-base --is-ancestor "$SEED_SHA" main) 2>/dev/null; then
    ok "远程原有提交仍是祖先 —— 历史没有被覆盖"
else
    bad "远程原有提交丢失！"
fi

content=$( (cd "$B_REMOTE" && git show main:README.md) 2>/dev/null )
[ "$content" = "本地改写过的 README" ] && ok "本地的修改覆盖了远程版本" \
    || bad "README 内容不符合预期：$content"

if remote_has "$B_REMOTE" "remote-only.md"; then
    bad "远程独有文件竟然还在（默认「以本地为准」应当把它删掉）"
else
    ok "默认策略下远程独有文件被删除（以本地为准，符合预期）"
fi

# ============================================================ C. keep-remote-only
step "C. --keep-remote-only —— 远程独有的文件应当被保住"
C_REMOTE="$WORK/c/remote.git"
C_LOCAL="$WORK/c/local"
mkdir -p "$WORK/c"
git init --bare -q -b main "$(winp "$C_REMOTE")"
seed_remote "$C_REMOTE"
make_fixture "$C_LOCAL"
printf '本地又改了一版 README\n' > "$C_LOCAL/README.md"

if $PY "$(winp "$FLOW")" --path "$C_LOCAL" --yes --remote "$C_REMOTE" --keep-remote-only \
        --message "test: keep-remote-only" > "$WORK/c.log" 2>&1; then
    ok "流程执行成功"
else
    bad "流程执行失败（见 $WORK/c.log）"
fi

if remote_has "$C_REMOTE" "remote-only.md"; then
    ok "远程独有的 remote-only.md 被保留下来了"
else
    bad "remote-only.md 丢失"
fi

n=$(count_remote "$C_REMOTE")
[ "$n" = "2" ] && ok "远程共 2 个提交，历史未被重写" || bad "远程提交数异常：$n（期望 2）"

# ============================================================ D. 体检脚本
step "D. 体检脚本的基本行为"
EMPTY_DIR="$WORK/d/empty"
mkdir -p "$EMPTY_DIR"
$PY "$(winp "$DOCTOR")" --path "$EMPTY_DIR" > "$WORK/d.log" 2>&1
if grep -q '尚未初始化' "$WORK/d.log"; then ok "识别出「尚未初始化」"; else bad "未识别未初始化状态"; fi
if grep -q 'git 版本' "$WORK/d.log";  then ok "输出了环境信息";       else bad "体检输出不完整"; fi
if grep -q '安全检查' "$WORK/d.log";  then ok "输出了安全检查段";     else bad "缺少安全检查段"; fi

# ============================================================ 收尾
step "结果"
echo "  通过 $pass 项，失败 $fail 项"

if [ "${CLEAN:-0}" = "1" ] && [ -z "${WORK_DIR:-}" ]; then
    if rm -rf "$WORK" 2>/dev/null && [ ! -e "$WORK" ]; then
        echo "  临时目录已清理：$WORK"
    else
        echo "  ! 临时目录未能自动清理，请手动删除：$WORK"
    fi
else
    echo "  临时目录保留在：$WORK"
    echo "  （确认不再需要后自行删除；或下次加 CLEAN=1 让脚本自动清理）"
fi

if [ "$fail" -eq 0 ]; then
    echo "  自检全部通过。"
    exit 0
fi
echo "  存在失败项，请检查上面标 ✗ 的行。"
exit 1
