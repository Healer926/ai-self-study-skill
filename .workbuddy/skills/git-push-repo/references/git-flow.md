# git 全流程：三种策略的命令序列与设计取舍

本文档解释 `scripts/git_flow.py` 每一步「为什么这么做」。排查问题时对照本文比对照脚本更快。

---

## 一、`init` —— 首次推送（远程为空仓库）

```bash
git init -b <branch>                  # 直接定好默认分支名，避免事后 rename
git remote add origin <url>           # 已存在同名远程时会失败 → allow_fail
git remote set-url origin <url>       # 校正地址，确保推的是本次目标
git add -A
git commit -m "<message>"
git push -u origin <branch>           # -u 建立跟踪关系，之后可直接 git push
```

**要点**

- 用 `git init -b` 而不是 `git init` 再 `git branch -M`：少一步，也不会在 `master` 上留下痕迹。
- `remote add` 特意设成可失败。目录里若残留过 `.git` 配置，`add` 会报 `remote origin already exists`，这时 `set-url` 负责把地址纠成正确的。**真正保证地址正确的是 `set-url`，不是 `add`。**
- `push -u` 用的是**显式 refspec**（`push -u origin main`），不是裸 `git push`。裸 `git push` 依赖本地已有的 `push.default` / 跟踪配置，在刚 init 的仓库里行为不确定。

依据此序列，远程从 0 条提交变成 1 条，`remote HEAD` 指向该提交。

---

## 二、`overlay` —— 覆盖式合并（远程已有历史）

这是本技能的核心。场景：远程仓库里已经有 `README.md`（GitHub 建仓时勾了「Add a README」）、License，或者有别人先推过东西；本地是一个独立演化的文件夹，**没有** `.git`。

### 错误做法与后果

| 做法 | 后果 |
|---|---|
| `git init` + `git push --force` | 远程已有提交被抹掉，历史丢失，协作者的分支全部悬空 |
| `git init` + `git push` | `! [rejected] main -> main (non-fast-forward)`，推不上去 |
| `git pull --allow-unrelated-histories` + merge | 能成，但会产生一个多余的合并提交，且要求本地先有提交、处理起来更绕 |

根因：`git init` 造出的根提交与远程的根提交**没有任何共同祖先**，两条历史互不相干，git 不允许快进式推送。

### 正确做法

```bash
git init -b <branch>
git remote add origin <url>           # allow_fail
git remote set-url origin <url>
git fetch origin <branch>             # 只取目标分支 → 结果落进 FETCH_HEAD
git reset --mixed FETCH_HEAD          # HEAD 对齐远程最新提交；工作区文件一个都不动
git add -A                            # 此时 diff 的基线是「远程最新提交」
git commit -m "<message>"             # 父提交 = 远程最新提交
git push -u origin <branch>           # 快进，成功
```

关键在于 `git reset --mixed`：它**只移动 HEAD 指针，不去碰工作区**。所以在对齐之后，本地文件夹里那些还没被 git 管理的文件全部原样存在（它们相对于新的 HEAD 变成了「未跟踪 / 已修改」），而下一步 `add -A` 正好把它们收进来。最终那条新提交的父提交就是远程的最新提交，推上去即为快进 —— 远程历史完整保留，本地内容全部成为一条新提交。

### 为什么用 `FETCH_HEAD` 而不是 `origin/<branch>`

这是本技能踩过的一个真实坑，值得单独说明。

`git fetch origin main` **不会**创建 `refs/remotes/origin/main`，它只把结果写进 `.git/FETCH_HEAD`。所以 `git reset --mixed origin/main` 会直接报 `unknown revision`。

即使改用 `git fetch origin`（取全部分支）或显式 refspec，输出也会打印 `* [new branch] main -> origin/main`，看起来远程跟踪引用已建立 —— 但在某些环境（**包括本机沙箱**）中，对 `refs/remotes/**` 的写入会被**静默丢弃**：

```bash
git update-ref refs/remotes/origin/main <sha>
# 退出码 0，没有任何报错
ls .git/refs/remotes/origin/main
# 文件不存在
```

直接 `echo <sha> > .git/refs/remotes/origin/main` 写文件反而有效。这属于环境缺陷，不是 git 的正常行为，靠它不稳妥。

结论：**流程不能依赖远程跟踪引用。** `git fetch <remote> <branch>` + `git reset --mixed FETCH_HEAD` 这套组合完全绕开该依赖，在任何环境下都成立。脚本里的 `_verify_fetch()` 用 `git rev-parse --verify FETCH_HEAD` 校验抓取是否真的成功，失败时给出「远程可能没有这个分支名，用 `--branch` 指定」的明确指引 —— 而不是让错误延后到 `reset` 那一步才以 `unknown revision` 的面目出现。

### 删除语义：`--keep-remote-only`

`git add -A` 会把「远程有、本地没有」的文件记成**删除**。也就是说默认语义是**本地为准**：远程的 `README.md` 如果本地没有同名文件，就会被这次提交删掉。

两种处置：

- **默认**：只**报告**将被删除的文件清单（在试运行阶段就能看到），不改暂存区。想改成保留，重跑时加参数。
- **`--keep-remote-only`**：对每个已暂存的删除执行 `git restore --staged -- <path>`，把这些删除从暂存区撤回，远程独有文件继续留在仓库里。

```bash
git -c core.quotePath=false diff --cached --name-only --diff-filter=D
```

用 `core.quotePath=false` 是为了让中文文件名以原样输出而不是 `"\344\270\255"` 形式的八进制转义 —— 否则拿这些转义串去 `git restore --staged` 会匹配不到路径。

注意「只报告、不改动」是有意为之：这是一个**破坏性可选项**，让对方先看到将被删除什么，再决定加不加参数，比默默删掉或默默保留都更诚实。

---

## 三、`commit` —— 增量（已有仓库）

```bash
git status -sb
git add -A
git commit -m "<message>"             # 无变更时报 nothing to commit → allow_fail
git push -u origin <branch>
git log --oneline -3
```

适用于目录里已经有 `.git` 且有提交。`commit` 设成可失败是因为「没有变更」是正常情况，不应算流程失败。`push -u` 同样用显式 refspec，不依赖本地已有的跟踪配置。

---

## 四、贯穿全流程的约束

**遇错即停。** `Planner.step()` 记录**第一个**失败，之后所有非 `allow_fail` 的写操作一律跳过，并打印 `⤼ 已中止：前一步失败，跳过这一写操作`，最后把第一个失败作为根因报告。

这么设计是因为：串行写操作里，后续报错几乎都是第一个失败的**连带后果**。例如 `fetch` 失败 → `reset` 报 `unknown revision` → `commit` 报 `nothing to commit` → `push` 报 `non-fast-forward`，如果只报最后一个，人会去查网络或推送权限，而真正的原因在 `fetch`。

**半成品状态是可恢复的。** 中止后仓库可能停在「已 init 未提交」或「已提交未推送」。这两种状态都不需要回滚：`overlay` 与 `commit` 都可重入，把根因修好后**直接重跑本流程**即可。

**永不使用的东西**：`push --force` / `--force-with-lease`、`reset --hard`、`clean`、`checkout -- .`。前两者会毁掉远程或本地历史，后两者会删掉未跟踪文件。`overlay` 需要「对齐到远程」这个动作，而 `reset --mixed` 已经够了 —— 它移动指针，不动文件。
