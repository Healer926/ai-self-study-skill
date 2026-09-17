---
name: git-push-repo
description: 把本地目录（项目文件夹、作业、代码）完整推送（上传）到 git 远程仓库的技能，覆盖从体检、初始化、关联远程、抓取远程历史、暂存、提交到推送建立跟踪关系的全流程。当用户说「推送本地仓库」「把这个项目传到 GitHub」「推到远程」「git 提交并推送」「上传到我的仓库」「本地文件夹推到已有仓库」「init 之后推不上去」「push 被拒绝 non-fast-forward」「远程已有内容怎么才能推上去」时使用。自动判断该用首次推送还是覆盖式合并，默认只试运行、不实际改动，提交前自动拦截密钥与不该提交的文件。
agent_created: true
---

# 推送本地仓库（git 全流程）

## 这个技能解决什么

把「本地有一个文件夹，想让它出现在 git 远程仓库里」这件事一次做完，并且**不破坏远程已有的历史**。

现实中最容易出事的两种情形都覆盖到了：

- **远程是空的** → 直接初始化 + 提交 + 推上去（`init` 策略）。
- **远程已经有提交**（README、License、别人推过东西）→ 直接 `git init` 再 `push` 会被 `non-fast-forward` 拒绝；用 `--force` 强推会把远程历史抹掉。正确做法是**先取回远程的历史，把自己的新提交接在它后面**（`overlay` 策略），这样推送就是快进，远程已有内容不会被毁。

## 安全底线（不可协商）

写操作前必须先读这一节。

1. **默认只试运行。** `git_flow.py` 不加 `--yes` 时只打印将要执行的命令和判定结果，**不碰任何文件**。必须让人看过试运行输出，再加 `--yes`。
2. **永远不用 `git push --force` / `--force-with-lease`。** 本技能不存在「强推」这条路径。远程历史比一次推送重要。
3. **永远不用 `git reset --hard`、`git clean`、`git checkout -- .`。** `overlay` 策略刻意选用 `reset --mixed`，它只移动 HEAD 指针，**不会修改任何一个工作区文件**。
4. **拦截到疑似密钥就停。** 体检发现「不应提交」或「疑似密钥」项时，流程以退出码 `2` 中止，要求先清理或写进 `.gitignore`。只有显式加 `--allow-risky` 才继续（不推荐）。
5. **不做批量删除。** 本技能只做 `git init / remote / fetch / reset --mixed / add / restore --staged / commit / push`，不需要、也不应该对用户目录做任何递归删除。

## 工作流

三步，前两步只读，第三步才动手。

### 第 1 步：体检（只读）

```bash
python scripts/git_doctor.py --path . --net
```

输出 5 个部分：环境与身份 / 仓库状态 / 工作区与拟提交清单 / 安全检查 / 远程连通性。
- 没有 `--net` 时跳过联网检测（离线环境用）。
- 加 `--strict` 时，只要发现问题就以退出码 1 退出，适合放进流水线。

体检结论里会直接告诉该走哪种策略：「远程已有提交历史 → 应选 overlay」「远程是空仓库 → 可以 init + push」。

### 第 2 步：试运行（只读）

```bash
python scripts/git_flow.py --dry-run --remote https://github.com/<用户名>/<仓库>.git
```

打印：本地是否已有 `.git`、提交身份、远程是否可达、远程是否已有历史、**自动选中的策略**、以及接下来要逐条执行的命令（含每一步的说明）。确认无误再进第 3 步。

### 第 3 步：实际执行

```bash
python scripts/git_flow.py --yes --remote https://github.com/<用户名>/<仓库>.git
```

执行完会打印 `git status -sb`、最近 3 条提交，以及 `✓ 远程 HEAD 现在是：<sha>`，可直接拿这个 sha 去网页上核对。

## 策略是怎么选的

`--strategy auto`（默认）的判定逻辑：

| 本地已有 `.git` 且有提交 | 远程已有历史 | 选中策略 | 含义 |
|---|---|---|---|
| 否 | 否 | `init` | 首次推送：`init -b <分支>` → 关联远程 → `add` → `commit` → `push -u` |
| 否 | **是** | **`overlay`** | 覆盖式合并：先取回远程历史，再把本地内容作为新提交接上去 |
| 是 | — | `commit` | 增量：已有仓库，只 `add` → `commit` → `push` |

分支名也自动推断：没写 `--branch` 时，用 `git ls-remote --symref <remote> HEAD` 读出远程默认分支（`main` 或 `master`），读不到才退回 `main`。**不要凭习惯硬写 `main`** —— 远程默认分支是 `master` 时会直接推失败。

也可以 `--strategy init|overlay|commit` 手动指定强制走某条路。

**远程不可达时不要盲信自动策略。** 网络或认证有问题时（`ls-remote` 失败），脚本无法判定远程是否已有历史，此时会把 `init` 当作保守猜测，并在输出里**显式标注**：

```
选用策略：init（⚠ 远程状态未知，这是保守猜测）
  ⚠ 如果这个远程其实已有提交（例如建仓时勾了 Add a README），
    init 策略会在推送那一步被 non-fast-forward 拒绝。
    确认远程已有历史时请改用：--strategy overlay
```

看到这条标注就**先别加 `--yes`**：要么把网络弄通让脚本重新判定，要么直接 `--strategy overlay`（overlay 在远程为空时同样可用，是更安全的默认选择）。

## overlay 到底做了什么

```
git init -b <branch>
git remote add <name> <url>          # 已存在则失败，属正常
git remote set-url <name> <url>      # 把地址校正为本次目标，防止推错仓库
git fetch <name> <branch>            # 只取目标分支，结果落在 FETCH_HEAD
git reset --mixed FETCH_HEAD         # HEAD 对齐到远程最新提交，工作区文件不动
git add -A
#   ↑ 这一步会把「远程有、本地没有」的文件记成删除
#     --keep-remote-only  → restore --staged 撤回这些删除，远程独有文件保留
#     不加该参数          → 只报告哪些远程文件将被删除（以本地为准）
git commit -m "..."                  # 父提交 = 远程最新提交 → 推送是快进
git push -u <name> <branch>
```

**为什么用 `FETCH_HEAD` 而不是 `origin/<branch>`**：`git fetch <remote> <branch>` 只写 `FETCH_HEAD`，**不会**创建 `refs/remotes/origin/<branch>`。而且部分环境（含本机沙箱）会静默丢弃对 `refs/remotes/**` 的写入 —— `git update-ref refs/remotes/origin/main <sha>` 返回退出码 0 但磁盘上什么都没有。用 `FETCH_HEAD` 就绕开了对远程跟踪引用的全部依赖。细节见 `references/git-flow.md`。

**关于「以谁为准」**：默认语义是**本地内容为准**（远程独有的文件会被删除）。想保留它们就加 `--keep-remote-only`，此时远程独有文件继续留在仓库里。加参数前先看试运行报告里列出的删除清单。

## 参数速查

`git_flow.py`

| 参数 | 说明 |
|---|---|
| `--path <目录>` | 目标目录，默认当前目录 |
| `--yes` | **真正执行**。不加即为试运行 |
| `--dry-run` | 显式试运行（与不加 `--yes` 等价，可读性更好） |
| `--remote <URL>` | 远程地址；省略时读本地已配置的 `origin` |
| `--remote-name <名>` | 远程名，默认 `origin` |
| `--branch <名>` | 目标分支；省略则自动探测远程默认分支 |
| `--message <文本>` | 提交信息，默认 `chore: 同步本地项目文件` |
| `--strategy auto\|init\|overlay\|commit` | 强制指定策略，默认 `auto` |
| `--keep-remote-only` | overlay 时保留远程独有文件（撤回删除） |
| `--no-push` | 只提交不推送 |
| `--allow-risky` | 带着硬性风险项继续（不推荐） |

`git_doctor.py`：`--path <目录>`、`--net`（联网检测）、`--strict`（有问题则退出码 1）。全部只读。

**退出码**：`0` 成功 ｜ `1` 前置条件不满足（缺 git / 缺 user.name / 缺远程地址）｜ `2` 安全检查拦截 ｜ `3` 执行中某步失败。

## 失败怎么处理

流程**遇到第一个失败就停下**，跳过后续所有写操作，并以第一个失败为根因报告（不会拿最后那个连带的报错来误导人），同时提示仓库可能停在「已 init 未提交」或「已提交未推送」的半成品状态 —— 这种状态修好后**直接重跑本流程即可**，`overlay`/`commit` 都是可重入的。

常见报错的现象、原因、处置见 **`references/troubleshooting.md`**，其中包含：`non-fast-forward`、`src refspec does not match any`、`could not read Username`、`remote: Support for password authentication was removed`、`dubious ownership`、`nothing to commit`、`pathspec did not match`、中文文件名乱码等。

## 注意：Windows / Git Bash 路径

在 Git Bash 下把 `/c/Users/...` 这类 POSIX 路径当参数传给 Windows 原生 `git.exe`，路径**不会**被自动转换，git 会把它解释成 `C:\c\Users\...`，**真的在那里建出一个仓库**，而屏幕上打印的「成功」信息看起来完全正常。

两个脚本内部的 `normalize_path()` 已经把 `^/[A-Za-z](/|$)` 形式的入参转成 `C:/...`，所以用 `--path /c/...` 是安全的。手工敲 git 命令时请统一用 `C:/Users/...` 形式，或用 `cygpath -m` 转换后再传。同理，bash 的 `/tmp` 与 `git.exe` 理解的 `/tmp` 不是同一个目录。

## 自检

```bash
bash scripts/selftest.sh
```

在本机临时目录里造两个用途不同的裸仓库（空仓库 / 已有历史的仓库），分别跑通 `init`、`overlay`、`--keep-remote-only` 三条路径，并断言：
- `init` 后远程有 1 条提交、内容等于本地文件；
- `overlay` 后远程原有提交**仍是新提交的祖先**（历史没被抹）、且同名文件以**本地内容**为准；
- 加 `--keep-remote-only` 后远程独有文件**存活**。

默认**保留**测试产物便于事后检查；设 `CLEAN=1` 才会自动清理。可用 `WORK_DIR=<目录>` 指定测试位置。

## Resources

- `scripts/git_doctor.py` —— 只读体检：环境/身份、仓库状态、拟提交清单、安全检查（不应提交项 / 疑似密钥 / 大文件 / 重复文件）、远程连通性与历史探测。
- `scripts/git_flow.py` —— 全流程执行器，默认试运行，`--yes` 才动手。内嵌 `git_doctor` 的安全规则，遇错即停并跳过后续写操作。
- `scripts/selftest.sh` —— 在本地裸仓库上验证三条策略路径的端到端自检。
- `references/git-flow.md` —— 三种策略的完整命令序列与设计取舍（为什么 `overlay` 用 `FETCH_HEAD`、为什么永不 `--force`、`reset --mixed` 与 `--hard` 的区别）。
- `references/troubleshooting.md` —— 按报错原文索引的排查手册。

## 与其他技能配合

推送前若需要从零搭建项目结构或用模板生成内容，先完成生成再运行本技能 —— 本技能只负责「把已有文件安全地送上去」，不负责内容创作。若体检报出「不应提交」的文件是运行产物（`__pycache__`、`*.log`、`*_err.txt`、预测结果 CSV 等），正确处置是写进 `.gitignore`，而不是逐个删除。
