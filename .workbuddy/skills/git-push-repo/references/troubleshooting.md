# 排查手册：按报错原文索引

先定位下列报错原文，再看对应的「原因 / 处置」。若报错不在此列，优先相信脚本输出的「这是第一个失败，也是根因」那一行 —— 它标出的是真正的问题点，后面的报错大多是它的连带后果。

---

## 推送类

### `! [rejected] main -> main (non-fast-forward)`

**原因**：本地历史的根提交与远程的根提交没有任何共同祖先（典型是「远程建仓时勾了 Add a README，本地又独立 `git init`」），git 拒绝非快进推送。

**处置**：不要加 `--force`。改用 `overlay` 策略 —— 先 `fetch` 回远程历史，`reset --mixed` 对齐，再提交，这样新提交的父提交就是远程最新提交，推送即快进。直接重跑：

```bash
python scripts/git_flow.py --dry-run --remote <URL>   # 确认策略显示为 overlay
python scripts/git_flow.py --yes --remote <URL>
```

### `! [rejected] ... (fetch first)` / `(remote contains work that you do not have locally)`

**原因**：远程有本地没有的提交。

**处置**：同上，走 `overlay`。若本地已有 `.git` 且有提交（会被判定为 `commit` 策略），需要手动并入远程：`git fetch <remote> <branch>` 之后 `git merge FETCH_HEAD`（`--allow-unrelated-histories` 视情况），确认无误再推。**无论哪种情况都不要 `--force`。**

### `error: src refspec main does not match any`

**原因**：本地根本没有 `main` 分支 —— 通常是 `commit` 还没成功（没有任何提交），或者本地默认分支实际叫 `master`。

**处置**：先确认有没有提交：`git log --oneline -1`。若为空说明提交没成（看上一节的 `nothing to commit`）。若分支名不对，用 `git branch --show-current` 看实际名字，再 `--branch <实际名>` 重跑。**不要凭习惯假设一定叫 `main`** —— 脚本默认会从 `git ls-remote --symref <remote> HEAD` 自动探测远程默认分支，就是为了避免这个。

### `remote: Support for password authentication was removed on August 13, 2021.`

**原因**：GitHub 已不允许用账号密码推 HTTPS。

**处置**：改用 Personal Access Token（GitHub → Settings → Developer settings → Personal access tokens，勾 `repo`），密码处粘贴 token；或改用 SSH 远端（`git@github.com:<用户>/<仓库>.git` + 配好 SSH key）。本机 `credential.helper=manager`，首次输入后由凭据管理器记住，不必每次重输。

### `fatal: could not read Username for 'https://github.com': terminal prompts disabled`

**原因**：需要认证但没有交互终端可以输入（自动化/非交互场景）。

**处置**：先在有终端的窗口里手工跑一次 `git push` 完成登录（凭据会被 `credential.helper` 缓存），之后脚本再跑就无需交互。注意脚本输出里已提示「如仓库需要认证，可能需要在终端完成一次登录」。

---

## 网络与代理类

### `Failed to connect to github.com port 443` / 长时间无响应 / `Operation timed out`

**原因**：网络不通或需要代理。

**处置**：本机已在用本地代理（形如 `http_proxy=http://127.0.0.1:50345`）。先验证：

```bash
git ls-remote --exit-code <URL> HEAD
```

这条能通，就说明 git 的认证与网络没问题（注意：这与浏览器/网页抓取能力是两回事，某些站点浏览器抓不到但 git 能通，反之亦然）。若不通用代理显式指定：

```bash
git -c http.proxy=http://127.0.0.1:<端口> ls-remote <URL>
```

### `error: RPC failed; HTTP 413` / `remote: fatal: pack exceeds maximum allowed size`

**原因**：单次推送体积过大（大文件或历史里混进了大文件）。

**处置**：先看体检报告的「大文件」项。把不该提交的大文件加入 `.gitignore` 并从暂存区移除（`git rm --cached <文件>`，注意这不是删除本地文件），再提交推送。仓库体积问题严重时按需考虑 Git LFS，但不要为此改动或重写远程已有历史。

---

## 暂存与提交类

### `nothing to commit, working tree clean`

**原因**：没有变更。这是**正常情况**，`commit` 策略下该步骤设为可失败，不应被当作流程出错。

**处置**：无需处理。若你确信有改动却没被识别，检查 `.gitignore` 是否把目标文件排除了。

### `error: pathspec 'xxx' did not match any file(s) known to git`

**原因**：`git restore --staged -- <path>` 里的路径与实际差异不符，中文文件名出现八进制转义（`"\344\270\255"`）是典型诱因。

**处置**：脚本已在调用前加 `-c core.quotePath=false` 让中文名以原样输出。若手工复现，同样加上该参数：

```bash
git -c core.quotePath=false diff --cached --name-only --diff-filter=D
```

### `fatal: unknown revision or path not in the working tree` / `ambiguous argument 'origin/main'`

**原因**：远程跟踪引用不存在。`git fetch <remote> <branch>` **只写 `FETCH_HEAD`**，不会创建 `refs/remotes/origin/<branch>`。

**处置**：不要依赖 `origin/<branch>`。改用 `FETCH_HEAD`：

```bash
git fetch <remote> <branch>
git rev-parse --verify FETCH_HEAD     # 确认取到了
git reset --mixed FETCH_HEAD
```

⚠️ 本机环境还有一个更棘手的情况：`git update-ref refs/remotes/origin/main <sha>` **返回退出码 0 却什么都没写**，`ls` 也看不到该文件 —— 即对 `refs/remotes/**` 的写入被静默丢弃。（同一个 sha 直接写进 `.git/refs/remotes/origin/main` 文件倒是有效，但这条路径不该作为流程依赖。）这不是 git 的正常行为，是环境缺陷，因此流程刻意完全绕开远程跟踪引用。详见 `git-flow.md` 第二节。

---

## 环境与权限类

### `detected dubious ownership in repository at '...'`

**原因**：仓库目录的属主与当前用户不一致（常见于挂载盘、以管理员身份建过的目录、或跨用户共享的目录），git 出于安全考虑拒绝操作。

**处置**：确认该目录确实属于你之后，加白名单：

```bash
git config --global --add safe.directory '<目录的绝对路径>'
```

**不要**用 `git config --global --global safe.directory '*'` 这类通配做法 —— 那等于关闭这项保护。

### `fatal: not a git repository (or any of the parent directories)`

**原因**：当前目录（及其上级）没有 `.git`。

**处置**：这属于「还没有仓库」的正常起点，走 `init` 或 `overlay` 策略即可，不是错误。用 `--path` 指到正确目录：

```bash
python scripts/git_doctor.py --path <项目目录>
```

### ⚠️ 命令报成功，但仓库建到了意料之外的路径（Windows / Git Bash 专属）

**现象**：在 Git Bash 下把 `/c/Users/xxx/project` 这样的 POSIX 路径传给 Windows 原生 `git.exe`（例如 `git -C /c/Users/... init`），命令**报成功**，打印的信息看起来也完全正常，但目标位置根本没有仓库。实际上 git 把它理解成了相对当前盘的路径 `C:\c\Users\xxx\project`，**真的在那里建出了一个仓库**。

**原因**：Git Bash 会自动转换传给原生 exe 的参数，但这个转换对某些调用形式不生效，路径被原样透传。

**处置**：

- 两个脚本内部的 `normalize_path()` 已把 `^/[A-Za-z](/|$)` 形式的入参转成 `C:/...`，所以 `--path /c/...` 是安全的，可以放心用。
- 手工敲命令时统一用带盘符的形式：`C:/Users/...`，不要用 `/c/Users/...`；`git -C` 尤其容易踩。必要时先 `cygpath -m '<路径>'` 转换。
- 另一个独立坑：bash 的 `/tmp` 与 `git.exe` 理解的 `/tmp` **不是同一个目录**（bash 下 `/tmp` 通常在 `C:\Users\<用户>\AppData\Local\Temp`，而 `git.exe` 会把 `/tmp` 解析为 `C:\tmp`）。跨工具传临时路径时统一成 `C:/...`。

**排查线索**：如果某个仓库「找不到」但又确实建成了，去 `C:\c\` 下面看看。

### `fatal: unable to write new index file` / 权限被拒

**原因**：目录只读、被其他程序占用（IDE、编辑器、杀毒软件正在扫描），或磁盘满。

**处置**：关闭占用该目录的程序后重试；确认磁盘剩余空间；必要时以合适的权限运行。

---

## 流程中止之后怎么办

脚本遇错会停下并跳过后续写操作，此时仓库可能停在两种半成品状态：

| 状态 | 表现 | 处置 |
|---|---|---|
| 已 init 未提交 | `git status` 显示一堆未跟踪文件，`git log` 报没有提交 | 修好根因后**直接重跑** `git_flow.py --yes` |
| 已提交未推送 | `git log` 有提交，远程没有 | 同上；`overlay` / `commit` 策略都是可重入的 |

**不需要回滚**。不要用 `git reset --hard` 或删 `.git` 重来 —— 前者会丢掉工作区改动，后者没必要。这两个策略的设计目标之一就是「失败后重跑即可」。

如果连续两次都在同一步失败，先把该步拆出来手工执行，看清 git 自己的完整报错：

```bash
git fetch origin <branch>          # 手工跑，观察完整错误信息
```
